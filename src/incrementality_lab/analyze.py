"""Read a geo experiment: lift, interval and p-value from a synthetic control."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .synth import canonical_date, clean_panel, fit_weights, validate_panel

MIN_TRAIN = 14


@dataclass(frozen=True)
class Result:
    lift: float
    ci_low: float
    ci_high: float
    p_value: float
    did_lift: float
    weights: dict[str, float]
    pre_fit_error: float
    alpha: float = 0.05
    df: int = 1


def _counterfactual(wide: pd.DataFrame, treated: list[str], test_start: str):
    """Return (treated mean series, counterfactual series, pre mask, weights by region)."""
    controls = [c for c in wide.columns if c not in set(treated)]
    y = wide[treated].mean(axis=1).to_numpy(dtype=float)
    x = wide[controls].to_numpy(dtype=float)
    pre = np.asarray(wide.index < test_start)

    y_mean = float(y[pre].mean())
    x_mean = x[pre].mean(axis=0)
    y_mean = y_mean if y_mean != 0.0 else 1.0
    x_mean = np.where(x_mean == 0.0, 1.0, x_mean)

    weights = fit_weights(y[pre] / y_mean, x[pre] / x_mean)
    cf = y_mean * ((x / x_mean) @ weights)
    return y, cf, pre, dict(zip(controls, weights.tolist(), strict=True)), x


def _placebo_lifts(
    y: np.ndarray, x: np.ndarray, pre: np.ndarray, length: int
) -> tuple[np.ndarray, int]:
    """Lifts measured on pre-period windows of the test's length, as ``(lifts, df)``.

    Each window is predicted with weights fit only on the days before it, so it repeats
    what the real test does: fit on the past, predict ``length`` days ahead. The windows
    slide by a quarter of their length, so they overlap; ``df`` counts how many of them
    would not overlap, which is how many independent looks the history really gives.
    """
    idx = np.flatnonzero(pre)
    n = len(idx)
    min_train = max(MIN_TRAIN, min(28, n // 2))
    if length < 1 or n - min_train < length:
        raise ValueError("not enough pre-period history for a placebo as long as the test")
    stride = max(length // 4, 1)
    lifts = []
    for first in range(n - length, min_train - 1, -stride):
        train, window = idx[:first], idx[first:first + length]
        yt, xt = y[train], x[train]
        y_mean = float(yt.mean()) or 1.0
        x_mean = np.where(xt.mean(axis=0) == 0.0, 1.0, xt.mean(axis=0))
        w = fit_weights(yt / y_mean, xt / x_mean)
        cf = y_mean * ((x[window] / x_mean) @ w)
        if not np.isfinite(cf).all() or cf.sum() <= 0:
            raise ValueError("placebo counterfactual must be finite and positive")
        lifts.append(y[window].sum() / cf.sum() - 1.0)
    return np.asarray(lifts), max((n - min_train) // length, 1)


def analyze_test(
    panel: pd.DataFrame,
    treated: list[str],
    test_start: str,
    alpha: float = 0.05,
) -> Result:
    """Estimate the relative lift of the treated regions after ``test_start``.

    Lift is the treated total over the synthetic counterfactual total, minus one, across
    the test window. The spread of that number comes from an in-time placebo: the same
    quantity measured on pre-period windows of the test's length, each predicted with
    weights fit only on earlier days. The p-value and interval use that spread with a t
    distribution.
    """
    if not np.isfinite(alpha) or not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be finite and between 0 and 1")
    panel = clean_panel(panel)
    test_start = canonical_date(test_start, "test_start")
    validate_panel(panel, treated, test_start)
    wide = panel.pivot(index="date", columns="region", values="outcome").sort_index()
    y, cf, pre, weights, x = _counterfactual(wide, list(treated), test_start)
    post = ~pre
    if not np.isfinite(cf).all() or (cf[pre] <= 0).any() or cf[post].sum() <= 0:
        raise ValueError("counterfactual must be finite and positive before and during the test")

    gap = y[pre] / cf[pre] - 1.0
    lift = float(y[post].sum() / cf[post].sum() - 1.0)
    pre_fit_error = float(np.sqrt(np.mean(gap ** 2)))

    length = int(post.sum())
    placebo, df = _placebo_lifts(y, x, pre, length)
    # Gaps persist for weeks, so a pre-period holds only a few independent windows of the
    # test's length. The t distribution with that many degrees of freedom pays for it.
    sigma = max(float(np.sqrt(np.mean(placebo**2))), 1e-12)
    p_value = float(2.0 * stats.t.sf(abs(lift) / sigma, df))
    half = float(stats.t.ppf(1.0 - alpha / 2.0, df) * sigma)
    ci_low, ci_high = lift - half, lift + half

    ctrl_avg = x.mean(axis=1)
    did = float(
        (y[post].mean() / y[pre].mean()) / (ctrl_avg[post].mean() / ctrl_avg[pre].mean()) - 1.0
    )
    if not np.isfinite([lift, ci_low, ci_high, p_value, did, pre_fit_error]).all():
        raise ValueError("analysis produced non-finite values; check outcome scale and controls")

    return Result(
        lift=lift,
        ci_low=float(ci_low),
        ci_high=float(ci_high),
        p_value=p_value,
        did_lift=did,
        weights=weights,
        pre_fit_error=pre_fit_error,
        alpha=float(alpha),
        df=df,
    )
