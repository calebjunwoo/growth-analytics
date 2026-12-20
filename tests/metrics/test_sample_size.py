import random

import pytest

from growth_analytics.metrics import ab_power, ab_sample_size


def test_matches_a_hand_worked_example():
    # 10% -> 12%, alpha 0.05 two-sided, power 0.8.
    # ((1.95996*sqrt(2*.11*.89) + 0.84162*sqrt(.1*.9+.12*.88))^2) / .02^2 = 3840.85
    assert ab_sample_size(baseline_rate=0.10, mde=0.02) == 3841


def test_relative_and_absolute_mde_agree():
    assert ab_sample_size(baseline_rate=0.10, mde=0.20, relative=True) == ab_sample_size(baseline_rate=0.10, mde=0.02)


def test_smaller_effects_need_more_users():
    assert ab_sample_size(baseline_rate=0.10, mde=0.01) > ab_sample_size(baseline_rate=0.10, mde=0.02)


def test_higher_power_needs_more_users():
    assert ab_sample_size(baseline_rate=0.10, mde=0.02, power=0.9) > ab_sample_size(
        baseline_rate=0.10, mde=0.02, power=0.8
    )


def test_one_sided_test_needs_fewer_users():
    assert ab_sample_size(baseline_rate=0.10, mde=0.02, two_sided=False) < ab_sample_size(baseline_rate=0.10, mde=0.02)


def test_power_round_trips_with_sample_size():
    n = ab_sample_size(baseline_rate=0.10, mde=0.02)
    assert ab_power(n, baseline_rate=0.10, mde=0.02) >= 0.80
    assert ab_power(n - 1, baseline_rate=0.10, mde=0.02) < 0.80


@pytest.mark.skipif(not hasattr(random, "binomialvariate"), reason="needs Python 3.12+")
def test_simulated_experiments_reach_the_requested_power():
    """Independent check: run many fake A/B tests and count how often a z-test finds the real lift."""
    rng = random.Random(20261205)
    p1, p2 = 0.10, 0.12
    n = ab_sample_size(baseline_rate=p1, mde=p2 - p1)
    runs, hits = 1500, 0
    for _ in range(runs):
        a = rng.binomialvariate(n, p1)
        b = rng.binomialvariate(n, p2)
        pooled = (a + b) / (2 * n)
        se = (2 * pooled * (1 - pooled) / n) ** 0.5
        z = (b / n - a / n) / se
        hits += z > 1.959964
    assert 0.77 <= hits / runs <= 0.83


@pytest.mark.parametrize(
    "kwargs",
    [
        {"baseline_rate": 0, "mde": 0.02},
        {"baseline_rate": 1, "mde": 0.02},
        {"baseline_rate": 0.10, "mde": 0},
        {"baseline_rate": 0.10, "mde": 0.95},
        {"baseline_rate": 0.10, "mde": 0.02, "power": 1},
        {"baseline_rate": 0.10, "mde": 0.02, "alpha": 0},
    ],
)
def test_rejects_inputs_that_make_no_sense(kwargs):
    with pytest.raises(ValueError):
        ab_sample_size(**kwargs)
