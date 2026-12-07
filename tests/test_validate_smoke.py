import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_validate_script_prints_table():
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate.py"), "--runs", "4", "--seed", "1"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert "| scenario |" in out
    assert "coverage" in out
    assert out.count("\n| ") >= 6
