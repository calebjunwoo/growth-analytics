"""Read a geo experiment: lift, interval and p-value from a synthetic control."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .synth import fit_weights, validate_panel

N_FOLDS = 4
INIT_SHARE = 0.4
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


def _out_of_sample_cf(y: np.ndarray, x: np.ndarray, pre: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rolling-origin pre-period counterfactuals, as ``(actual, predicted)``.

    Each later block of days is predicted with weights fit only on earlier days, which
    mirrors the real test: weights are fit on the past and used on the future. Gaps from
    the fitted window itself, or from blocks predicted with data on both sides, are too
    small and make the test over-confident.
    """
    idx = np.flatnonzero(pre)
    n = len(idx)
    start = min(max(MIN_TRAIN, int(INIT_SHARE * n)), n - 1)
    cf_parts = []
    for fold in np.array_split(np.arange(start, n), N_FOLDS):
        if len(fold) == 0:
            continue
        train = np.arange(0, fold[0])
        yt, xt = y[idx[train]], x[idx[train]]
        y_mean = float(yt.mean()) or 1.0
        x_mean = np.where(xt.mean(axis=0) == 0.0, 1.0, xt.mean(axis=0))
        w = fit_weights(yt / y_mean, xt / x_mean)
        cf_parts.append(y_mean * ((x[idx[fold]] / x_mean) @ w))
    return y[idx[start:]], np.concatenate(cf_parts)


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
    validate_panel(panel, treated, test_start)
    wide = panel.pivot(index="date", columns="region", values="outcome").sort_index()
    y, cf, pre, weights, x = _counterfactual(wide, list(treated), test_start)
    post = ~pre

    gap = y / cf - 1.0
    lift = float(y[post].sum() / cf[post].sum() - 1.0)
    pre_fit_error = float(np.sqrt(np.mean(gap[pre] ** 2)))

    length = int(post.sum())
    y_pre, cf_pre = _out_of_sample_cf(y, x, pre)
    n_windows = len(y_pre) - length + 1
    if n_windows >= 1:
        sums_y = np.convolve(y_pre, np.ones(length), mode="valid")
        sums_cf = np.convolve(cf_pre, np.ones(length), mode="valid")
        sigma = float(np.sqrt(np.mean((sums_y / sums_cf - 1.0) ** 2)))
    else:
        sigma = float(np.sqrt(np.mean((y_pre / cf_pre - 1.0) ** 2)))
    # Gaps persist for weeks, so a pre-period holds only a few independent windows of the
    # test's length. The t distribution with that many degrees of freedom pays for it.
    df = max(len(y_pre) // length, 1)
    sigma = max(sigma, 1e-12)
    p_value = float(2.0 * stats.t.sf(abs(lift) / sigma, df))
    half = float(stats.t.ppf(1.0 - alpha / 2.0, df) * sigma)
    ci_low, ci_high = lift - half, lift + half

    ctrl_avg = x.mean(axis=1)
    did = float(
        (y[post].mean() / y[pre].mean()) / (ctrl_avg[post].mean() / ctrl_avg[pre].mean()) - 1.0
    )

    return Result(
        lift=lift,
        ci_low=float(ci_low),
        ci_high=float(ci_high),
        p_value=p_value,
        did_lift=did,
        weights=weights,
        pre_fit_error=pre_fit_error,
    )
