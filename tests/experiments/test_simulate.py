import numpy as np
import pandas as pd

from growth_analytics.experiments.simulate import simulate_panel


def test_shape_and_columns():
    df = simulate_panel(n_regions=6, n_days=50, start="2026-01-01", seed=1)
    assert list(df.columns) == ["date", "region", "outcome"]
    assert len(df) == 6 * 50
    assert df["region"].nunique() == 6
    assert (df["outcome"] > 0).all()


def test_deterministic_for_seed():
    a = simulate_panel(n_regions=4, n_days=30, start="2026-01-01", seed=7)
    b = simulate_panel(n_regions=4, n_days=30, start="2026-01-01", seed=7)
    pd.testing.assert_frame_equal(a, b)


def test_lift_applied_only_to_treated_after_start():
    kwargs = {"n_regions": 6, "n_days": 60, "start": "2026-01-01", "seed": 3}
    base = simulate_panel(**kwargs)
    lifted = simulate_panel(**kwargs, treated=["r00", "r01"], lift=0.2, test_start="2026-02-15")
    merged = base.merge(lifted, on=["date", "region"], suffixes=("_b", "_l"))
    merged["ratio"] = merged["outcome_l"] / merged["outcome_b"]
    after = merged["date"] >= "2026-02-15"
    treated = merged["region"].isin(["r00", "r01"])
    assert np.allclose(merged.loc[after & treated, "ratio"], 1.2)
    assert np.allclose(merged.loc[~(after & treated), "ratio"], 1.0)


def test_zero_lift_means_no_shift():
    kwargs = {"n_regions": 5, "n_days": 40, "start": "2026-01-01", "seed": 4}
    base = simulate_panel(**kwargs)
    zero = simulate_panel(**kwargs, treated=["r00"], lift=0.0, test_start="2026-01-20")
    pd.testing.assert_frame_equal(base, zero)
