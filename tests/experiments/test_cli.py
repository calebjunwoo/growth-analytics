import pandas as pd

from growth_analytics.experiments.cli import main


def make_csv(tmp_path, lift="0.15"):
    path = tmp_path / "panel.csv"
    code = main(
        [
            "simulate",
            "--out",
            str(path),
            "--regions",
            "16",
            "--days",
            "148",
            "--start",
            "2026-01-01",
            "--treated",
            "r00,r01,r02",
            "--lift",
            lift,
            "--test-start",
            "2026-05-01",
            "--seed",
            "5",
        ]
    )
    assert code == 0
    return path


def test_simulate_writes_csv(tmp_path):
    path = make_csv(tmp_path)
    df = pd.read_csv(path)
    assert list(df.columns) == ["date", "region", "outcome"]
    assert len(df) == 16 * 148


def test_analyze_prints_lift_and_p_value(tmp_path, capsys):
    path = make_csv(tmp_path)
    capsys.readouterr()
    code = main(["analyze", "--csv", str(path), "--treated", "r00,r01,r02", "--start", "2026-05-01"])
    out = capsys.readouterr().out
    assert code == 0
    assert "lift" in out
    assert "p-value" in out


def test_design_prints_power_table(tmp_path, capsys):
    path = tmp_path / "hist.csv"
    main(["simulate", "--out", str(path), "--regions", "14", "--days", "200", "--start", "2026-01-01"])
    capsys.readouterr()
    code = main(
        ["design", "--csv", str(path), "--n-treated", "3", "--test-days", "28", "--lifts", "0.05,0.15", "--sims", "6"]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "power" in out
    assert "treated:" in out


def test_bad_input_exits_2_without_traceback(tmp_path, capsys):
    path = make_csv(tmp_path)
    capsys.readouterr()
    code = main(["analyze", "--csv", str(path), "--treated", "r99", "--start", "2026-05-01"])
    err = capsys.readouterr().err
    assert code == 2
    assert "r99" in err
    assert "Traceback" not in err


def test_missing_file_exits_2(capsys):
    code = main(["analyze", "--csv", "/nonexistent.csv", "--treated", "r00", "--start", "2026-05-01"])
    assert code == 2
    assert "Traceback" not in capsys.readouterr().err


def test_analyze_json_is_machine_readable(tmp_path, capsys):
    import json

    path = make_csv(tmp_path)
    capsys.readouterr()
    code = main(["analyze", "--csv", str(path), "--treated", "r00,r01,r02", "--start", "2026-05-01", "--json"])
    out = capsys.readouterr().out
    assert code == 0
    data = json.loads(out)
    assert {"lift", "ci_low", "ci_high", "p_value", "did_lift", "pre_fit_error"} <= set(data)
    assert data["ci_low"] <= data["lift"] <= data["ci_high"]
