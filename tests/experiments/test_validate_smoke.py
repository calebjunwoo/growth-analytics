import subprocess
import sys
from pathlib import Path

import pytest

from growth_analytics.experiments.analyze import analyze_test
from growth_analytics.experiments.simulate import simulate_panel

ROOT = Path(__file__).resolve().parents[2]


def test_validate_script_prints_table():
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_experiments.py"), "--runs", "4", "--seed", "1"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "| scenario |" in out
    assert "coverage" in out
    assert out.count("\n| ") >= 6


def test_history_grid_checks_null_and_injected_lift_for_each_history():
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "validate_experiments.py"),
            "--runs",
            "1",
            "--history-days",
            "90",
            "180",
            "--test-days",
            "14",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    rows = [line for line in result.stdout.splitlines() if line.startswith("| ")][2:]
    assert len(rows) == 4
    for history, total_days, test_start in (
        (90, 104, "2026-04-01"),
        (180, 194, "2026-06-30"),
    ):
        selected = [line for line in rows if f"{history} days of history, 14-day test" in line]
        assert len(selected) == 2
        for row, lift in zip(selected, (0.0, 0.05), strict=True):
            # Check the numbers against experiments with explicit calendar dates, so
            # printing the requested labels while simulating a different length fails.
            panel = simulate_panel(
                20,
                total_days,
                "2026-01-01",
                ["r00", "r01", "r02"],
                lift,
                test_start,
                seed=100000,
            )
            measured = analyze_test(panel, ["r00", "r01", "r02"], test_start)
            cells = [cell.strip() for cell in row.split("|")]
            assert cells[2] == f"{lift:+.0%}"
            assert cells[3] == f"{measured.lift - lift:+.2%}"
            assert cells[5] == ("100%" if measured.ci_low <= lift <= measured.ci_high else "0%")
            assert cells[6] == ("100%" if measured.p_value < 0.05 else "0%")


@pytest.mark.parametrize(
    "args",
    [
        ["--runs", "0"],
        ["--history-days", "27"],
        ["--history-days", "90", "--test-days", "0"],
        ["--test-days", "14"],
    ],
)
def test_validation_rejects_invalid_experiment_sizes(args):
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_experiments.py"), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "error:" in result.stderr
    assert "Traceback" not in result.stderr
    assert "| scenario |" not in result.stdout
