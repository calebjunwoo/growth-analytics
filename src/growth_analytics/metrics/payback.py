from __future__ import annotations

from ._validate import fraction, non_negative, positive


def cac(*, spend: float, new_customers: float) -> float:
    """Customer acquisition cost: spend divided by the customers it brought in."""
    non_negative("spend", spend)
    positive("new_customers", new_customers)
    return spend / new_customers


def cac_payback_months(*, cac: float, monthly_revenue_per_customer: float, gross_margin: float) -> float:
    """Months of gross profit needed to earn back the acquisition cost."""
    non_negative("cac", cac)
    positive("monthly_revenue_per_customer", monthly_revenue_per_customer)
    fraction("gross_margin", gross_margin)
    return cac / (monthly_revenue_per_customer * gross_margin)


def ltv(*, monthly_revenue_per_customer: float, gross_margin: float, monthly_churn: float) -> float:
    """Lifetime value with constant monthly churn: margin-adjusted revenue divided by churn."""
    positive("monthly_revenue_per_customer", monthly_revenue_per_customer)
    fraction("gross_margin", gross_margin)
    fraction("monthly_churn", monthly_churn)
    return monthly_revenue_per_customer * gross_margin / monthly_churn


def ltv_to_cac(*, ltv: float, cac: float) -> float:
    """How many times a customer's lifetime value covers what it cost to win them."""
    positive("ltv", ltv)
    positive("cac", cac)
    return ltv / cac
