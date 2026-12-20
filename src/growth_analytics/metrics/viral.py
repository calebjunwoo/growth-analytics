from __future__ import annotations

import math

from ._validate import fraction, non_negative


def k_factor(*, invites_per_user: float, invite_conversion: float) -> float:
    """Viral coefficient: invites each user sends times the share of invites that convert."""
    non_negative("invites_per_user", invites_per_user)
    fraction("invite_conversion", invite_conversion, allow_zero=True)
    return invites_per_user * invite_conversion


def viral_total_users(*, initial_users: float, k: float, cycles: int) -> float:
    """Total users after a number of invite cycles, counting the seed users."""
    non_negative("initial_users", initial_users)
    non_negative("k", k)
    if cycles < 0:
        raise ValueError(f"cycles must be zero or more, got {cycles!r}")
    if k == 1:
        return initial_users * (cycles + 1)
    return initial_users * (1 - k ** (cycles + 1)) / (1 - k)


def viral_limit(*, initial_users: float, k: float) -> float:
    """Total users if cycles continued forever. Infinite when k is 1 or more."""
    non_negative("initial_users", initial_users)
    non_negative("k", k)
    return math.inf if k >= 1 else initial_users / (1 - k)
