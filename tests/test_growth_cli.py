import json

import pytest

from growth_analytics.cli import main


def test_routes_each_area_to_its_commands(capsys, tmp_path):
    assert main(["metrics", "payback", "--cac", "200", "--revenue", "50", "--margin", "0.8", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["payback_months"] == pytest.approx(5.0)
    panel = tmp_path / "geo.csv"
    assert main(["experiment", "simulate", "--out", str(panel), "--regions", "12", "--days", "150"]) == 0
    assert panel.exists()
    weekly = tmp_path / "weekly.csv"
    truth = tmp_path / "truth.json"
    assert main(["budget", "simulate", "--out", str(weekly), "--truth-out", str(truth), "--weeks", "60"]) == 0
    assert weekly.exists()


def test_help_lists_the_three_areas(capsys):
    assert main([]) == 0
    out = capsys.readouterr().out
    for area in ("metrics", "experiment", "budget"):
        assert area in out


def test_unknown_area_is_an_error(capsys):
    assert main(["forecast"]) == 2
    assert "unknown command: forecast" in capsys.readouterr().err


def test_sub_commands_name_themselves_after_the_growth_command(capsys):
    with pytest.raises(SystemExit):
        main(["budget", "--help"])
    assert "usage: growth budget" in capsys.readouterr().out
