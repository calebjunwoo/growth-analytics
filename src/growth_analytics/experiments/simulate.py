"""Synthetic geo panels with a known, injected lift."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .synth import canonical_date


def simulate_panel(
    n_regions: int,
    n_days: int,
    start: str,
    treated: list[str] | None = None,
    lift: float = 0.0,
    test_start: str | None = None,
    seed: int = 0,
    noise: float = 0.04,
) -> pd.DataFrame:
    """Return a long panel with columns ``date``, ``region`` and ``outcome``.

    Every region follows a shared trend, weekday and yearly pattern and a shared daily
    shock, each with its own loading, plus its own noise. All randomness is drawn
    before the lift is applied, so the same seed with and without a lift differ only
    by the lift itself.
    """
    for name, value in (("n_regions", n_regions), ("n_days", n_days)):
        if not isinstance(value, (int, np.integer)) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if not np.isfinite(lift) or lift < -1.0:
        raise ValueError("lift must be finite and at least -1")
    if not np.isfinite(noise) or noise < 0.0:
        raise ValueError("noise must be finite and nonnegative")
    if lift != 0.0 and not treated:
        raise ValueError("treated regions are required when a lift is applied")
    if treated is not None and len(set(treated)) != len(treated):
        raise ValueError("duplicate treated regions are not allowed")
    start = canonical_date(start, "start")
    if test_start is not None:
        test_start = canonical_date(test_start, "test_start")
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, periods=n_days, freq="D")
    if lift != 0.0:
        if test_start is None:
            raise ValueError("test_start is required when a lift is applied")
        if not dates[0] <= pd.Timestamp(test_start) <= dates[-1]:
            raise ValueError("test_start must be within the generated dates when a lift is applied")
    t = np.arange(n_days)
    regions = [f"r{i:02d}" for i in range(n_regions)]
    unknown = sorted(set(treated or []) - set(regions))
    if unknown:
        raise ValueError(f"unknown treated regions: {unknown}")

    level = rng.lognormal(mean=np.log(1000.0), sigma=0.6, size=n_regions)
    trend_load = rng.normal(1.0, 0.2, n_regions)
    week_load = rng.normal(1.0, 0.25, n_regions)
    year_load = rng.normal(1.0, 0.25, n_regions)

    trend = 0.0004 * t
    weekday = 0.12 * np.sin(2 * np.pi * (dates.day_of_week.to_numpy() - 1) / 7)
    yearly = 0.10 * np.sin(2 * np.pi * t / 365.25)
    shared_shock = np.cumsum(rng.normal(0, 0.006, n_days))
    shock_load = rng.normal(1.0, 0.2, n_regions)
    region_noise = rng.normal(0, noise, (n_days, n_regions))

    log_y = (
        np.log(level)[None, :]
        + trend[:, None] * trend_load[None, :]
        + weekday[:, None] * week_load[None, :]
        + yearly[:, None] * year_load[None, :]
        + shared_shock[:, None] * shock_load[None, :]
        + region_noise
    )
    outcome = np.exp(log_y)

    if treated and lift != 0.0:
        after = np.asarray(dates >= pd.Timestamp(test_start))
        cols = np.array([regions.index(r) for r in treated], dtype=int)
        outcome[np.ix_(after, cols)] *= 1.0 + lift

    frame = pd.DataFrame(outcome, index=dates, columns=regions)
    long = frame.rename_axis("date").reset_index().melt(id_vars="date", var_name="region", value_name="outcome")
    long["date"] = long["date"].dt.strftime("%Y-%m-%d")
    return long.sort_values(["date", "region"]).reset_index(drop=True)
