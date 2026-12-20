"""Plan a geo test: pick regions that are easy to match and estimate power by simulation."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .analyze import analyze_test
from .synth import MIN_CONTROLS, clean_panel, fit_weights, validate_panel

MIN_HISTORY_BEFORE_WINDOW = 56


def _wide(history: pd.DataFrame) -> pd.DataFrame:
    return history.pivot(index="date", columns="region", values="outcome").sort_index()


def suggest_treated(history: pd.DataFrame, n_treated: int) -> list[str]:
    """Regions the other regions track best, so a synthetic control has the least to fix."""
    history = clean_panel(history)
    wide = _wide(history)
    regions = list(wide.columns)
    if not isinstance(n_treated, (int, np.integer)) or isinstance(n_treated, bool) or n_treated < 1:
        raise ValueError("n_treated must be at least 1")
    if len(regions) - n_treated < MIN_CONTROLS:
        raise ValueError(
            f"need at least {MIN_CONTROLS} control regions; "
            f"{n_treated} treated of {len(regions)} leaves {len(regions) - n_treated}"
        )
    if (wide.mean() <= 0).any():
        raise ValueError("each region must have positive outcome history for matching")
    indexed = wide / wide.mean()
    errors = {}
    for region in regions:
        others = indexed.drop(columns=region)
        w = fit_weights(indexed[region].to_numpy(), others.to_numpy())
        errors[region] = float(np.sqrt(np.mean((indexed[region] - others @ w) ** 2)))
    return sorted(sorted(regions, key=lambda r: (errors[r], r))[:n_treated])


def power_curve(
    history: pd.DataFrame,
    treated: list[str],
    test_days: int,
    lifts: list[float],
    n_sims: int = 100,
    alpha: float = 0.05,
    seed: int = 0,
) -> pd.DataFrame:
    """Share of pretend tests that detect each lift.

    A pretend test slides a window of ``test_days`` along the history, multiplies the
    treated regions inside it by ``1 + lift`` and runs :func:`analyze_test` on the days up
    to the end of the window. The variation comes from where the window sits, so power
    cannot be estimated from more windows than the history holds.
    """
    for name, value in (("test_days", test_days), ("n_sims", n_sims)):
        if not isinstance(value, (int, np.integer)) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if not np.isfinite(alpha) or not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be finite and between 0 and 1")
    if not lifts or not np.isfinite(lifts).all() or any(lift < -1.0 for lift in lifts):
        raise ValueError("lifts must be finite and at least -1")
    history = clean_panel(history)
    wide = _wide(history)
    dates = list(wide.index)
    validate_panel(history, treated, dates[-1])
    last_start = len(dates) - test_days
    first_start = max(MIN_HISTORY_BEFORE_WINDOW, 28 + test_days)
    if last_start < first_start:
        raise ValueError(
            f"history of {len(dates)} days is too short for a {test_days}-day test; "
            f"need at least {first_start + test_days}"
        )
    rng = np.random.default_rng(seed)
    n_pos = min(n_sims, last_start - first_start + 1)
    starts = np.unique(
        np.linspace(first_start, last_start, n_pos).round().astype(int)
    )
    rng.shuffle(starts)

    rows = []
    for lift in lifts:
        hits = 0
        for start in starts:
            end = start + test_days
            window = wide.iloc[:end].copy()
            window.loc[window.index[start:end], treated] *= 1.0 + lift
            long = window.reset_index().melt(
                id_vars="date", var_name="region", value_name="outcome"
            )
            result = analyze_test(long, treated, dates[start], alpha=alpha)
            hits += result.p_value < alpha
        rows.append({"lift": lift, "power": hits / len(starts)})
    return pd.DataFrame(rows)
