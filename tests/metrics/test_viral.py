import math

import pytest

from growth_analytics.metrics import k_factor, viral_limit, viral_total_users


def test_k_factor_is_invites_times_conversion():
    assert k_factor(invites_per_user=5, invite_conversion=0.2) == pytest.approx(1.0)


def test_total_users_follow_a_geometric_series():
    # 1000 * (1 + 0.5 + 0.25 + 0.125)
    assert viral_total_users(initial_users=1000, k=0.5, cycles=3) == pytest.approx(1875)


def test_zero_cycles_returns_the_seed_users():
    assert viral_total_users(initial_users=1000, k=0.5, cycles=0) == 1000


def test_k_of_one_adds_the_seed_every_cycle():
    assert viral_total_users(initial_users=1000, k=1.0, cycles=4) == pytest.approx(5000)


def test_limit_for_k_below_one():
    assert viral_limit(initial_users=1000, k=0.5) == pytest.approx(2000)


def test_limit_is_infinite_when_k_is_one_or_more():
    assert viral_limit(initial_users=1000, k=1.0) == math.inf
    assert viral_limit(initial_users=1000, k=1.3) == math.inf


@pytest.mark.parametrize(
    "kwargs",
    [
        {"invites_per_user": -1, "invite_conversion": 0.2},
        {"invites_per_user": 5, "invite_conversion": 1.5},
        {"invites_per_user": 5, "invite_conversion": -0.1},
    ],
)
def test_k_factor_rejects_impossible_inputs(kwargs):
    with pytest.raises(ValueError):
        k_factor(**kwargs)


def test_total_users_rejects_negative_cycles():
    with pytest.raises(ValueError):
        viral_total_users(initial_users=1000, k=0.5, cycles=-1)
