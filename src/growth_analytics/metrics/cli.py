from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from .. import __version__
from . import (
    ab_sample_size,
    cac_payback_months,
    k_factor,
    ltv,
    ltv_to_cac,
    viral_limit,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="growth metrics", description="Growth calculators from the command line.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    pay = sub.add_parser("payback", help="CAC payback in months, plus LTV and LTV:CAC when churn is given")
    pay.add_argument("--cac", type=float, required=True, help="cost to acquire one customer")
    pay.add_argument("--revenue", type=float, required=True, help="monthly revenue per customer")
    pay.add_argument("--margin", type=float, required=True, help="gross margin, 0 to 1")
    pay.add_argument("--churn", type=float, help="monthly churn, 0 to 1 (adds LTV and LTV:CAC)")

    kf = sub.add_parser("k-factor", help="viral coefficient and the user ceiling it implies")
    kf.add_argument("--invites", type=float, required=True, help="invites sent per user")
    kf.add_argument("--conversion", type=float, required=True, help="share of invites that convert, 0 to 1")
    kf.add_argument("--users", type=float, default=1000, help="seed users for the ceiling (default 1000)")

    ss = sub.add_parser("sample-size", help="users needed per variant in an A/B test")
    ss.add_argument("--baseline", type=float, required=True, help="current conversion rate, for example 0.10")
    ss.add_argument("--mde", type=float, required=True, help="smallest change worth detecting")
    ss.add_argument("--relative", action="store_true", help="treat --mde as a relative lift (0.2 = +20%%)")
    ss.add_argument("--alpha", type=float, default=0.05)
    ss.add_argument("--power", type=float, default=0.80)
    ss.add_argument("--one-sided", action="store_true")

    for p in (pay, kf, ss):
        p.add_argument("--json", action="store_true", help="print JSON instead of plain text")
    return parser


def _run(args: argparse.Namespace) -> dict[str, float | int]:
    if args.command == "payback":
        result: dict[str, float | int] = {
            "payback_months": cac_payback_months(
                cac=args.cac, monthly_revenue_per_customer=args.revenue, gross_margin=args.margin
            )
        }
        if args.churn is not None:
            value = ltv(monthly_revenue_per_customer=args.revenue, gross_margin=args.margin, monthly_churn=args.churn)
            result["ltv"] = value
            result["ltv_to_cac"] = ltv_to_cac(ltv=value, cac=args.cac)
        return result
    if args.command == "k-factor":
        k = k_factor(invites_per_user=args.invites, invite_conversion=args.conversion)
        return {"k_factor": k, "user_ceiling": viral_limit(initial_users=args.users, k=k)}
    return {
        "users_per_variant": ab_sample_size(
            baseline_rate=args.baseline,
            mde=args.mde,
            relative=args.relative,
            alpha=args.alpha,
            power=args.power,
            two_sided=not args.one_sided,
        )
    }


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        result = _run(args)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result))
    else:
        for key, value in result.items():
            print(f"{key}: {value:.4g}" if isinstance(value, float) else f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
