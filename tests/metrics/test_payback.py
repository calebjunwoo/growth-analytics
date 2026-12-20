import math

import pytest

from growth_analytics.metrics import cac, cac_payback_months, ltv, ltv_to_cac


def test_cac_is_spend_divided_by_new_customers():
    assert cac(spend=10_000, new_customers=50) == 200


def test_payback_months_uses_gross_margin_not_revenue():
    # 200 / (50 * 0.8) = 5 months
    assert cac_payback_months(cac=200, monthly_revenue_per_customer=50, gross_margin=0.8) == pytest.approx(5.0)


def test_payback_gets_longer_when_margin_falls():
    high = cac_payback_months(cac=200, monthly_revenue_per_customer=50, gross_margin=0.8)
    low = cac_payback_months(cac=200, monthly_revenue_per_customer=50, gross_margin=0.4)
    assert low == pytest.approx(2 * high)


def test_ltv_is_margin_adjusted_revenue_over_churn():
    # 50 * 0.8 / 0.05 = 800
    assert ltv(monthly_revenue_per_customer=50, gross_margin=0.8, monthly_churn=0.05) == pytest.approx(800)


def test_ltv_to_cac_ratio():
    assert ltv_to_cac(ltv=800, cac=200) == pytest.approx(4.0)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cac": -1, "monthly_revenue_per_customer": 50, "gross_margin": 0.8},
        {"cac": 200, "monthly_revenue_per_customer": 0, "gross_margin": 0.8},
        {"cac": 200, "monthly_revenue_per_customer": 50, "gross_margin": 0},
        {"cac": 200, "monthly_revenue_per_customer": 50, "gross_margin": 1.2},
    ],
)
def test_payback_rejects_inputs_that_can_never_pay_back(kwargs):
    with pytest.raises(ValueError):
        cac_payback_months(**kwargs)


def test_cac_rejects_zero_customers():
    with pytest.raises(ValueError):
        cac(spend=1000, new_customers=0)


def test_ltv_rejects_zero_churn():
    with pytest.raises(ValueError):
        ltv(monthly_revenue_per_customer=50, gross_margin=0.8, monthly_churn=0)


def test_results_are_finite():
    assert math.isfinite(cac_payback_months(cac=1e9, monthly_revenue_per_customer=1, gross_margin=0.01))
