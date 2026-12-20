import numpy as np
import pytest

from growth_analytics.experiments.analyze import Result, analyze_test
from growth_analytics.experiments.simulate import simulate_panel

TREATED = ["r00", "r01", "r02"]
START = "2026-01-01"
TEST_START = "2026-05-01"  # 120 pre-days


def make(lift: float, seed: int):
    return simulate_panel(
        n_regions=20,
        n_days=148,
        start=START,
        treated=TREATED,
        lift=lift,
        test_start=TEST_START,
        seed=seed,
    )


def test_recovers_known_lift():
    res = analyze_test(make(0.10, seed=11), TREATED, TEST_START)
    assert isinstance(res, Result)
    assert res.lift == pytest.approx(0.10, abs=0.03)


def test_zero_lift_not_significant_on_fixed_seed():
    res = analyze_test(make(0.0, seed=12), TREATED, TEST_START)
    assert res.p_value > 0.05
    assert res.ci_low < 0.0 < res.ci_high


def test_ci_contains_truth_on_fixed_seed():
    res = analyze_test(make(0.10, seed=13), TREATED, TEST_START)
    assert res.ci_low <= 0.10 <= res.ci_high


def test_detects_large_lift():
    res = analyze_test(make(0.20, seed=14), TREATED, TEST_START)
    assert res.p_value < 0.05


def test_did_reported_and_weights_valid():
    res = analyze_test(make(0.10, seed=15), TREATED, TEST_START)
    assert np.isfinite(res.did_lift)
    assert sum(res.weights.values()) == pytest.approx(1.0)
    assert all(r not in res.weights for r in TREATED)


def test_pre_fit_error_small():
    res = analyze_test(make(0.10, seed=16), TREATED, TEST_START)
    assert res.pre_fit_error < 0.05


def test_deterministic():
    panel = make(0.10, seed=17)
    a = analyze_test(panel, TREATED, TEST_START)
    b = analyze_test(panel, TREATED, TEST_START)
    assert a == b


def test_placebo_windows_use_only_earlier_days_and_the_test_length():
    import numpy as np

    from growth_analytics.experiments.analyze import _placebo_lifts

    rng = np.random.default_rng(0)
    x = np.exp(rng.normal(0, 0.05, (120, 6))) * 100
    y = x @ np.full(6, 1 / 6)
    pre = np.ones(120, dtype=bool)
    lifts, df = _placebo_lifts(y, x, pre, 28)
    assert len(lifts) >= 5 and df >= 2
    assert np.abs(lifts).max() < 1e-3  # treated is an exact mixture of the controls

    shocked = y.copy()
    shocked[-28:] *= 1.5  # the last window is the only one that sees this
    lifts2, _ = _placebo_lifts(shocked, x, pre, 28)
    assert abs(lifts2[0] - 0.5) < 0.05 or abs(lifts2[-1] - 0.5) < 0.05


def test_false_positives_stay_near_nominal_with_longer_history():
    from growth_analytics.experiments.analyze import analyze_test
    from growth_analytics.experiments.simulate import simulate_panel

    flagged = 0
    for i in range(40):
        panel = simulate_panel(20, 208, "2026-01-01", ["r00", "r01", "r02"], 0.0, "2026-06-30", seed=4000 + i)
        flagged += analyze_test(panel, ["r00", "r01", "r02"], "2026-06-30").p_value < 0.05
    assert flagged <= 6
