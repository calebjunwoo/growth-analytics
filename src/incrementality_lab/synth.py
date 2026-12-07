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


def validate_panel(panel: pd.DataFrame, treated: list[str], test_start: str) -> None:
    """Raise ``ValueError`` for any input the analysis cannot handle honestly."""
    missing = {"date", "region", "outcome"} - set(panel.columns)
    if missing:
        raise ValueError(f"panel is missing columns: {sorted(missing)}")
    if panel["outcome"].isna().any():
        raise ValueError("panel has NaN outcomes")
    if panel.duplicated(["date", "region"]).any():
        raise ValueError("panel has duplicate (date, region) rows")

    regions = sorted(panel["region"].unique())
    dates = sorted(panel["date"].unique())
    counts = panel.groupby("region")["date"].nunique()
    short = [r for r in regions if counts[r] != len(dates)]
    if short:
        raise ValueError(f"region {short[0]} is missing dates (panel must be balanced)")

    if not treated:
        raise ValueError("no treated regions given")
    unknown = sorted(set(treated) - set(regions))
    if unknown:
        raise ValueError(f"treated regions not in panel: {unknown}")
    n_controls = len(regions) - len(set(treated))
    if n_controls < MIN_CONTROLS:
        raise ValueError(
            f"need at least {MIN_CONTROLS} control regions, got {n_controls} "
            f"({len(set(treated))} treated of {len(regions)})"
        )

    if (panel["outcome"] < 0).any():
        raise ValueError("panel has negative outcomes; relative lift needs counts or revenue")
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
