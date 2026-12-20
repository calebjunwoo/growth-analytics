from __future__ import annotations

import math
from statistics import NormalDist

from ._validate import fraction

_NORMAL = NormalDist()


def _target_rate(baseline_rate: float, mde: float, relative: bool) -> float:
    fraction("baseline_rate", baseline_rate, allow_one=False)
    if mde <= 0 or not math.isfinite(mde):
        raise ValueError(f"mde must be a positive number, got {mde!r}")
    p2 = baseline_rate * (1 + mde) if relative else baseline_rate + mde
    if p2 >= 1:
        raise ValueError("baseline_rate plus the minimum detectable effect must stay below 1")
    return p2


def _z_alpha(alpha: float, two_sided: bool) -> float:
    fraction("alpha", alpha, allow_one=False)
    return _NORMAL.inv_cdf(1 - alpha / 2 if two_sided else 1 - alpha)


def ab_sample_size(
    *,
    baseline_rate: float,
    mde: float,
    relative: bool = False,
    alpha: float = 0.05,
    power: float = 0.80,
    two_sided: bool = True,
) -> int:
    """Users needed in each variant to detect a change in a conversion rate.

    Uses the normal approximation for two independent proportions.
    `mde` is an absolute change (0.02 = 2 points) unless `relative` is true.
    """
    p1 = baseline_rate
    p2 = _target_rate(p1, mde, relative)
    fraction("power", power, allow_one=False)
    z_a = _z_alpha(alpha, two_sided)
    z_b = _NORMAL.inv_cdf(power)
    pooled = (p1 + p2) / 2
    spread = z_a * math.sqrt(2 * pooled * (1 - pooled)) + z_b * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    return math.ceil(spread**2 / (p2 - p1) ** 2)


def ab_power(
    n: int,
    *,
    baseline_rate: float,
    mde: float,
    relative: bool = False,
    alpha: float = 0.05,
    two_sided: bool = True,
) -> float:
    """Chance of detecting the effect with `n` users in each variant."""
    if n <= 0:
        raise ValueError(f"n must be a positive number, got {n!r}")
    p1 = baseline_rate
    p2 = _target_rate(p1, mde, relative)
    z_a = _z_alpha(alpha, two_sided)
    pooled = (p1 + p2) / 2
    se_null = math.sqrt(2 * pooled * (1 - pooled) / n)
    se_alt = math.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / n)
    return _NORMAL.cdf(((p2 - p1) - z_a * se_null) / se_alt)
