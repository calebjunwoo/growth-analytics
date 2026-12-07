import numpy as np
import pytest

from incrementality_lab.analyze import Result, analyze_test
from incrementality_lab.simulate import simulate_panel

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
