"""Command line interface: ``incrementality simulate | design | analyze``."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

import pandas as pd

from .analyze import analyze_test
from .design import power_curve, suggest_treated
from .simulate import simulate_panel


def _list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="growth experiment", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sim = sub.add_parser("simulate", help="write a synthetic panel with a known lift")
    sim.add_argument("--out", required=True)
    sim.add_argument("--regions", type=int, default=20)
    sim.add_argument("--days", type=int, default=148)
    sim.add_argument("--start", default="2026-01-01")
    sim.add_argument("--treated", type=_list, default=None)
    sim.add_argument("--lift", type=float, default=0.0)
    sim.add_argument("--test-start", default=None)
    sim.add_argument("--seed", type=int, default=0)

    des = sub.add_parser("design", help="pick treatment regions and estimate power")
    des.add_argument("--csv", required=True)
    des.add_argument("--n-treated", type=int, required=True)
    des.add_argument("--test-days", type=int, required=True)
    des.add_argument("--lifts", type=lambda v: [float(x) for x in _list(v)], default=[0.02, 0.05, 0.10, 0.15])
    des.add_argument("--sims", type=int, default=50)

    ana = sub.add_parser("analyze", help="estimate the lift of a finished test")
    ana.add_argument("--csv", required=True)
    ana.add_argument("--treated", type=_list, required=True)
    ana.add_argument("--start", required=True)
    ana.add_argument("--alpha", type=float, default=0.05)
    ana.add_argument("--json", action="store_true", help="print the result as JSON")
    return parser


def _run(args: argparse.Namespace) -> None:
    if args.command == "simulate":
        panel = simulate_panel(
            args.regions,
            args.days,
            args.start,
            args.treated,
            args.lift,
            args.test_start,
            args.seed,
        )
        panel.to_csv(args.out, index=False)
        print(f"wrote {len(panel)} rows to {args.out}")
    elif args.command == "design":
        history = pd.read_csv(args.csv)
        treated = suggest_treated(history, args.n_treated)
        print("treated:", ", ".join(treated))
        curve = power_curve(history, treated, args.test_days, args.lifts, n_sims=args.sims)
        print(curve.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    else:
        panel = pd.read_csv(args.csv)
        res = analyze_test(panel, args.treated, args.start, alpha=args.alpha)
        if args.json:
            print(json.dumps(asdict(res), indent=2))
            return
        print(f"lift      {res.lift:+.2%}")
        print(f"interval  {res.ci_low:+.2%} to {res.ci_high:+.2%}")
        print(f"p-value   {res.p_value:.3f}")
        print(f"diff-in-diff lift  {res.did_lift:+.2%}")
        print(f"pre-period fit error  {res.pre_fit_error:.2%}")


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        _run(args)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
