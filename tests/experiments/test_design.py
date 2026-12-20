import pytest

from growth_analytics.experiments.design import power_curve, suggest_treated
from growth_analytics.experiments.simulate import simulate_panel


@pytest.fixture(scope="module")
def history():
    return simulate_panel(n_regions=16, n_days=210, start="2026-01-01", seed=21)


def test_suggest_treated_returns_requested_count_and_valid_regions(history):
    chosen = suggest_treated(history, n_treated=3)
    assert len(chosen) == 3
    assert len(set(chosen)) == 3
    assert set(chosen) <= set(history["region"])


def test_suggest_treated_leaves_enough_controls(history):
    with pytest.raises(ValueError, match="control"):
        suggest_treated(history, n_treated=14)


def test_power_rises_with_lift(history):
    treated = suggest_treated(history, n_treated=3)
    curve = power_curve(history, treated, test_days=28, lifts=[0.02, 0.15], n_sims=12)
    assert list(curve.columns) == ["lift", "power"]
    low, high = curve["power"].tolist()
    assert high > low
    assert high >= 0.8


def test_zero_lift_power_near_alpha(history):
    treated = suggest_treated(history, n_treated=3)
    curve = power_curve(history, treated, test_days=28, lifts=[0.0], n_sims=12)
    assert curve["power"].iloc[0] <= 0.15


def test_short_history_raises():
    short = simulate_panel(n_regions=10, n_days=60, start="2026-01-01", seed=22)
    with pytest.raises(ValueError, match="history"):
        power_curve(short, ["r00"], test_days=28, lifts=[0.1], n_sims=5)
