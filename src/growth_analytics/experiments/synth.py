"""Synthetic control weights and input checks."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

MIN_PRE_DAYS = 28
MIN_CONTROLS = 3


def fit_weights(treated_pre: np.ndarray, controls_pre: np.ndarray) -> np.ndarray:
    """Nonnegative weights summing to 1 that make the controls track the treated series."""
    y = np.asarray(treated_pre, dtype=float)
    x = np.asarray(controls_pre, dtype=float)
    k = x.shape[1]
    uniform = np.full(k, 1.0 / k)
    scale = float(np.mean(np.abs(y)))
    if not np.isfinite(scale) or scale == 0.0:
        scale = 1.0
    ys, xs = y / scale, x / scale

    def loss(w: np.ndarray) -> float:
        return float(np.mean((ys - xs @ w) ** 2))

    def grad(w: np.ndarray) -> np.ndarray:
        return -2.0 * xs.T @ (ys - xs @ w) / len(ys)

    result = minimize(
        loss,
        uniform,
        jac=grad,
        method="SLSQP",
        bounds=[(0.0, 1.0)] * k,
        constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1.0}],
        options={"maxiter": 500, "ftol": 1e-12},
    )
    w = np.clip(result.x, 0.0, None)
    total = w.sum()
    if not result.success and not np.isfinite(result.fun):
        return uniform
    if not np.isfinite(total) or total <= 0.0:
        return uniform
    return w / total


def canonical_date(value, name: str = "date") -> str:
    """Read a calendar day without silently discarding times or time zones."""
    try:
        stamp = pd.Timestamp(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"{name} must contain valid calendar dates") from exc
    if (
        stamp is pd.NaT
        or stamp.tzinfo is not None
        or any((stamp.hour, stamp.minute, stamp.second, stamp.microsecond, stamp.nanosecond))
    ):
        raise ValueError(f"{name} must contain calendar dates without times or time zones")
    return stamp.strftime("%Y-%m-%d")


def clean_panel(panel: pd.DataFrame) -> pd.DataFrame:
    """Return a validated daily panel without mutating the caller's frame."""
    if not isinstance(panel, pd.DataFrame) or not panel.columns.is_unique:
        raise ValueError("panel must be a DataFrame with unique columns")
    missing = {"date", "region", "outcome"} - set(panel.columns)
    if missing:
        raise ValueError(f"panel is missing columns: {sorted(missing)}")
    if panel.empty:
        raise ValueError("panel is empty")
    panel = panel.copy()
    try:
        parsed_dates = {d: canonical_date(d) for d in panel["date"].unique()}
        panel["date"] = [parsed_dates[d] for d in panel["date"]]
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("date must contain valid calendar dates without times or time zones") from exc
    if panel["region"].isna().any():
        raise ValueError("panel has missing region identifiers")
    if not all(isinstance(r, str) and r.strip() for r in panel["region"]):
        raise ValueError("region identifiers must be nonempty strings")
    if panel["outcome"].isna().any():
        raise ValueError("panel has NaN outcomes")
    try:
        outcome = panel["outcome"].to_numpy(dtype=float)
    except (ValueError, TypeError) as exc:
        raise ValueError("outcome must be finite numeric values") from exc
    if not np.isfinite(outcome).all():
        raise ValueError("outcome must be finite numeric values")
    panel["outcome"] = outcome
    if (outcome < 0).any():
        raise ValueError("panel has negative outcomes; relative lift needs counts or revenue")
    if panel.duplicated(["date", "region"]).any():
        raise ValueError("panel has duplicate (date, region) rows")

    regions = sorted(panel["region"].unique())
    dates = sorted(panel["date"].unique())
    counts = panel.groupby("region")["date"].nunique()
    short = [r for r in regions if counts[r] != len(dates)]
    if short:
        raise ValueError(f"region {short[0]} is missing dates (panel must be balanced)")
    expected = pd.date_range(dates[0], dates[-1], freq="D").strftime("%Y-%m-%d").tolist()
    if dates != expected:
        raise ValueError("panel must have consecutive daily dates")
    return panel


def validate_panel(panel: pd.DataFrame, treated: list[str], test_start: str) -> None:
    """Raise ``ValueError`` for any input the analysis cannot handle honestly."""
    panel = clean_panel(panel)
    test_start = canonical_date(test_start, "test_start")
    regions = sorted(panel["region"].unique())
    dates = sorted(panel["date"].unique())
    if not treated:
        raise ValueError("no treated regions given")
    if len(set(treated)) != len(treated):
        raise ValueError("duplicate treated regions are not allowed")
    unknown = sorted(set(treated) - set(regions))
    if unknown:
        raise ValueError(f"treated regions not in panel: {unknown}")
    n_controls = len(regions) - len(set(treated))
    if n_controls < MIN_CONTROLS:
        raise ValueError(
            f"need at least {MIN_CONTROLS} control regions, got {n_controls} "
            f"({len(set(treated))} treated of {len(regions)})"
        )

    pre = panel[panel["date"] < test_start]
    if pre[pre["region"].isin(treated)]["outcome"].sum() <= 0:
        raise ValueError("treated regions have zero outcome before the test")
    if pre[~pre["region"].isin(treated)]["outcome"].sum() <= 0:
        raise ValueError("control regions have zero outcome before the test")

    pre_days = sum(d < test_start for d in dates)
    test_days = sum(d >= test_start for d in dates)
    if pre_days < MIN_PRE_DAYS:
        raise ValueError(f"need at least {MIN_PRE_DAYS} pre-period days, got {pre_days}")
    if test_days < 1:
        raise ValueError("no test-period days on or after test_start")
