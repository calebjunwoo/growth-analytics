import json

import pytest

from growth_analytics.metrics.cli import main


def test_payback_command_prints_json(capsys):
    code = main(["payback", "--cac", "200", "--revenue", "50", "--margin", "0.8", "--json"])
    assert code == 0
    assert json.loads(capsys.readouterr().out)["payback_months"] == pytest.approx(5.0)


def test_sample_size_command_prints_plain_text(capsys):
    code = main(["sample-size", "--baseline", "0.10", "--mde", "0.02"])
    assert code == 0
    assert "3841" in capsys.readouterr().out


def test_kfactor_command(capsys):
    assert main(["k-factor", "--invites", "5", "--conversion", "0.2", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["k_factor"] == pytest.approx(1.0)


def test_bad_input_returns_exit_code_2_and_a_message(capsys):
    code = main(["payback", "--cac", "200", "--revenue", "50", "--margin", "0"])
    captured = capsys.readouterr()
    assert code == 2
    assert "gross_margin" in captured.err
