import numpy as np
import pandas as pd
import pytest

from growth_analytics.experiments.simulate import simulate_panel
from growth_analytics.experiments.synth import fit_weights, validate_panel


def test_weights_nonnegative_and_sum_to_one():
    rng = np.random.default_rng(0)
    controls = rng.uniform(50, 150, (60, 6))
    treated = controls @ np.array([0.2, 0.2, 0.2, 0.2, 0.1, 0.1])
    w = fit_weights(treated, controls)
    assert w.shape == (6,)
    assert (w >= -1e-9).all()
    assert w.sum() == pytest.approx(1.0)


def test_recovers_exact_mixture():
    rng = np.random.default_rng(1)
    controls = np.cumsum(rng.normal(0, 1, (80, 5)), axis=0) + 200
    treated = 0.7 * controls[:, 0] + 0.3 * controls[:, 1]
    w = fit_weights(treated, controls)
    assert w[0] == pytest.approx(0.7, abs=0.02)
    assert w[1] == pytest.approx(0.3, abs=0.02)


def test_constant_controls_no_nan():
    controls = np.ones((40, 4)) * 100.0
    treated = np.ones(40) * 100.0
    w = fit_weights(treated, controls)
    assert np.isfinite(w).all()
    assert w.sum() == pytest.approx(1.0)


def test_all_zero_controls_no_nan():
    w = fit_weights(np.zeros(40), np.zeros((40, 3)))
    assert np.isfinite(w).all()
    assert w.sum() == pytest.approx(1.0)


@pytest.fixture
def panel():
    return simulate_panel(n_regions=8, n_days=100, start="2026-01-01", seed=2)


def test_valid_panel_passes(panel):
    validate_panel(panel, ["r00"], "2026-03-01")


def test_unbalanced_panel_names_region(panel):
    bad = panel.drop(panel.index[(panel["region"] == "r03") & (panel["date"] == "2026-02-01")])
    with pytest.raises(ValueError, match="r03"):
        validate_panel(bad, ["r00"], "2026-03-01")


def test_too_few_controls(panel):
    with pytest.raises(ValueError, match="control"):
        validate_panel(panel, ["r00", "r01", "r02", "r03", "r04", "r05"], "2026-03-01")


def test_no_treated(panel):
    with pytest.raises(ValueError, match="treated"):
        validate_panel(panel, [], "2026-03-01")


def test_all_treated(panel):
    with pytest.raises(ValueError, match="control"):
        validate_panel(panel, sorted(panel["region"].unique()), "2026-03-01")


def test_unknown_treated_region(panel):
    with pytest.raises(ValueError, match="r99"):
        validate_panel(panel, ["r99"], "2026-03-01")


def test_short_pre_period(panel):
    with pytest.raises(ValueError, match="28"):
        validate_panel(panel, ["r00"], "2026-01-20")


def test_no_test_days(panel):
    with pytest.raises(ValueError, match="test"):
        validate_panel(panel, ["r00"], "2026-06-01")


def test_duplicates(panel):
    bad = pd.concat([panel, panel.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate"):
        validate_panel(bad, ["r00"], "2026-03-01")


def test_nan_outcome(panel):
    bad = panel.copy()
    bad.loc[5, "outcome"] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        validate_panel(bad, ["r00"], "2026-03-01")


def _constant(value, treated_value=None):
    rows = []
    for d in pd.date_range("2026-01-01", periods=100).strftime("%Y-%m-%d"):
        for i in range(6):
            v = treated_value if (i == 0 and treated_value is not None) else value
            rows.append((d, f"r{i}", v))
    return pd.DataFrame(rows, columns=["date", "region", "outcome"])


def test_all_zero_panel_raises():
    with pytest.raises(ValueError, match="zero"):
        validate_panel(_constant(0.0), ["r0"], "2026-03-20")


def test_zero_treated_before_test_raises():
    with pytest.raises(ValueError, match="treated"):
        validate_panel(_constant(100.0, treated_value=0.0), ["r0"], "2026-03-20")


def test_negative_outcome_raises():
    with pytest.raises(ValueError, match="negative"):
        validate_panel(_constant(-5.0), ["r0"], "2026-03-20")
