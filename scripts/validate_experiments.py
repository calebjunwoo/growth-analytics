#!/usr/bin/env python3
"""Rerun many simulated experiments and print how often the analysis is right.

Every panel has a lift we injected ourselves, so each row compares the tool's answer with
the truth. The README quotes this script's output; rerun it with the same seed to get the
same numbers.

    python scripts/validate_experiments.py --runs 200 --seed 1
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from growth_analytics.experiments.analyze import analyze_test
from growth_analytics.experiments.simulate import simulate_panel
from growth_analytics.experiments.synth import MIN_PRE_DAYS

TREATED = ["r00", "r01", "r02"]
N_REGIONS = 20
START = "2026-01-01"

# name, lift, region noise, days of history, test days
SCENARIOS = [
    ("no effect", 0.00, 0.04, 120, 28),
    ("lift 2%", 0.02, 0.04, 120, 28),
    ("lift 5%", 0.05, 0.04, 120, 28),
    ("lift 10%", 0.10, 0.04, 120, 28),
    ("lift 20%", 0.20, 0.04, 120, 28),
    ("no effect, noisy regions (10%)", 0.00, 0.10, 120, 28),
    ("lift 10%, noisy regions (10%)", 0.10, 0.10, 120, 28),
    ("no effect, 90 days of history, 14-day test", 0.00, 0.04, 90, 14),
    ("no effect, 180 days of history", 0.00, 0.04, 180, 28),
    ("no effect, 300 days of history", 0.00, 0.04, 300, 28),
    ("lift 5%, 180 days of history", 0.05, 0.04, 180, 28),
]


def run_scenario(lift: float, noise: float, history: int, test: int, runs: int, seed: int) -> dict[str, float]:
    test_start = (pd.Timestamp(START) + pd.Timedelta(days=history)).strftime("%Y-%m-%d")
    errors, covered, detected = [], 0, 0
    for i in range(runs):
        panel = simulate_panel(
            N_REGIONS,
            history + test,
            START,
            TREATED,
            lift,
            test_start,
            seed=seed * 100_000 + i,
            noise=noise,
        )
        res = analyze_test(panel, TREATED, test_start)
        errors.append(res.lift - lift)
        covered += res.ci_low <= lift <= res.ci_high
        detected += res.p_value < 0.05
    return {
        "bias": float(np.mean(errors)),
        "spread": float(np.std(errors)),
        "coverage": covered / runs,
        "detected": detected / runs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument(
        "--history-days",
        type=int,
        nargs="+",
        metavar="DAYS",
        help="check no effect and a 5%% lift at each history length instead of the default rows",
    )
    parser.add_argument(
        "--test-days",
        type=int,
        help="test length for --history-days (default: 28)",
    )
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    if args.history_days is not None and any(h < MIN_PRE_DAYS for h in args.history_days):
        parser.error(f"--history-days must be at least {MIN_PRE_DAYS}")
    if args.test_days is not None:
        if args.test_days < 1:
            parser.error("--test-days must be at least 1")
        if args.history_days is None:
            parser.error("--test-days requires --history-days")

    scenarios = SCENARIOS
    if args.history_days is not None:
        test_days = args.test_days if args.test_days is not None else 28
        scenarios = [
            (f"{name}, {history} days of history, {test_days}-day test", lift, 0.04, history, test_days)
            for history in args.history_days
            for name, lift in (("no effect", 0.0), ("lift 5%", 0.05))
        ]

    print(
        f"{args.runs} simulated experiments per row, seed {args.seed}. "
        f"{N_REGIONS} regions, 3 treated; history and test length as named in each row "
        "(default 120 days and 28 days).\n",
        flush=True,
    )
    print("| scenario | true lift | bias | spread | interval coverage | share flagged (p < 0.05) |")
    print("| --- | --- | --- | --- | --- | --- |")
    for name, lift, noise, history, test in scenarios:
        r = run_scenario(lift, noise, history, test, args.runs, args.seed)
        print(
            f"| {name} | {lift:+.0%} | {r['bias']:+.2%} | {r['spread']:.2%} | "
            f"{r['coverage']:.0%} | {r['detected']:.0%} |",
            flush=True,
        )


if __name__ == "__main__":
    main()
