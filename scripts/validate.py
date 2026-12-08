#!/usr/bin/env python3
"""Rerun many simulated experiments and print how often the analysis is right.

Every panel has a lift we injected ourselves, so each row compares the tool's answer with
the truth. The README quotes this script's output; rerun it with the same seed to get the
same numbers.

    python scripts/validate.py --runs 200 --seed 1
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from incrementality_lab.analyze import analyze_test
from incrementality_lab.simulate import simulate_panel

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


def run_scenario(
    lift: float, noise: float, history: int, test: int, runs: int, seed: int
) -> dict[str, float]:
    test_start = (pd.Timestamp(START) + pd.Timedelta(days=history)).strftime("%Y-%m-%d")
    errors, covered, detected = [], 0, 0
    for i in range(runs):
        panel = simulate_panel(
            N_REGIONS, history + test, START, TREATED, lift, test_start,
            seed=seed * 100_000 + i, noise=noise,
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
    args = parser.parse_args()

    print(f"{args.runs} simulated experiments per row, seed {args.seed}. "
          f"{N_REGIONS} regions, 3 treated; history and test length as named in each row "
          "(default 120 days and 28 days).\n")
    print("| scenario | true lift | bias | spread | interval coverage | share flagged (p < 0.05) |")
    print("| --- | --- | --- | --- | --- | --- |")
    for name, lift, noise, history, test in SCENARIOS:
        r = run_scenario(lift, noise, history, test, args.runs, args.seed)
        print(
            f"| {name} | {lift:+.0%} | {r['bias']:+.2%} | {r['spread']:.2%} | "
            f"{r['coverage']:.0%} | {r['detected']:.0%} |"
        )


if __name__ == "__main__":
    main()
