import numpy as np
import pandas as pd
import pytest

from incrementality_lab.analyze import analyze_test
from incrementality_lab.cli import main
from incrementality_lab.design import power_curve, suggest_treated
from incrementality_lab.simulate import simulate_panel
from incrementality_lab.synth import validate_panel

TREATED = ["r00", "r01", "r02"]
CUTOFF = "2026-05-01"


@pytest.fixture
def panel():
    return simulate_panel(8, 148, "2026-01-01", seed=31)


@pytest.mark.parametrize("value", [np.inf, -np.inf, "bad"])
def test_rejects_nonfinite_or_nonnumeric_outcome(panel, value):
    panel["outcome"] = panel["outcome"].astype(object)
    panel.loc[0, "outcome"] = value
    with pytest.raises(ValueError, match="outcome"):
        validate_panel(panel, TREATED, CUTOFF)


@pytest.mark.parametrize("alpha", [0, 1, 1.5, np.nan, np.inf])
def test_rejects_invalid_alpha(panel, alpha):
    with pytest.raises(ValueError, match="alpha"):
        analyze_test(panel, TREATED, CUTOFF, alpha=alpha)


def test_date_inputs_are_compared_chronologically_without_mutating_input(panel):
    expected = analyze_test(panel, TREATED, CUTOFF)
    original = panel.copy()
    panel["date"] = pd.to_datetime(panel["date"])
    assert analyze_test(panel, TREATED, pd.Timestamp(CUTOFF)) == expected
    panel["date"] = panel["date"].dt.strftime("%Y-%-m-%-d")
    assert analyze_test(panel, TREATED, "2026-5-1") == expected
    assert original["date"].iloc[0] == "2026-01-01"
    assert panel["date"].iloc[0] == "2026-1-1"


def test_rejects_missing_calendar_day_even_when_all_regions_are_balanced(panel):
    panel = panel[panel["date"] != "2026-02-01"]
    with pytest.raises(ValueError, match="daily|consecutive|missing dates"):
        validate_panel(panel, TREATED, CUTOFF)


def test_rejects_repeated_treated_region(panel):
    with pytest.raises(ValueError, match="duplicate|repeated"):
        analyze_test(panel, ["r00", "r00", "r01"], CUTOFF)


def test_rejects_zero_counterfactual_instead_of_significant_infinite_lift(panel):
    panel.loc[(panel["date"] >= CUTOFF) & ~panel["region"].isin(TREATED), "outcome"] = 0
    with pytest.raises(ValueError, match="zero|counterfactual|positive"):
        analyze_test(panel, TREATED, CUTOFF)


def test_refuses_to_shorten_placebo_horizon():
    short = simulate_panel(8, 84, "2026-01-01", seed=31)
    with pytest.raises(ValueError, match="history|placebo|pre-period"):
        analyze_test(short, TREATED, "2026-01-29")


def test_minimum_history_still_supports_one_day_test():
    short = simulate_panel(8, 29, "2026-01-01", seed=31)
    assert np.isfinite(analyze_test(short, TREATED, "2026-01-29").p_value)


@pytest.mark.parametrize("kwargs", [{"n_sims": 0}, {"test_days": 0}, {"lifts": [np.nan]},
                                          {"lifts": [-1.1]}])
def test_power_rejects_invalid_experiments(panel, kwargs):
    options = {"test_days": 14, "lifts": [0.05], "n_sims": 2}
    options.update(kwargs)
    with pytest.raises(ValueError):
        power_curve(panel, TREATED, **options)


def test_design_validates_schema(panel):
    with pytest.raises(ValueError, match="outcome"):
        suggest_treated(panel.drop(columns="outcome"), 2)


def test_design_cli_bad_schema_returns_error_without_traceback(panel, tmp_path, capsys):
    path = tmp_path / "bad.csv"
    panel.drop(columns="outcome").to_csv(path, index=False)
    assert main(["design", "--csv", str(path), "--n-treated", "2", "--test-days", "14"]) == 2
    assert "error:" in capsys.readouterr().err


@pytest.mark.parametrize("kwargs", [{"n_regions": 0}, {"n_days": 0}, {"lift": -1.1},
                                     {"lift": np.inf}, {"treated": ["unknown"]},
                                     {"lift": 0.1, "treated": None}])
def test_simulator_rejects_invalid_settings(kwargs):
    options = {"n_regions": 8, "n_days": 148, "start": "2026-01-01"}
    options.update(kwargs)
    with pytest.raises(ValueError):
        simulate_panel(**options)


@pytest.mark.parametrize("test_start", ["2025-12-31", "2026-05-29"])
def test_simulator_rejects_lift_cutoff_outside_generated_dates(test_start):
    with pytest.raises(ValueError, match="test_start.*generated"):
        simulate_panel(8, 148, "2026-01-01", TREATED, 0.1, test_start)


def test_mixed_date_representations_are_normalized_without_mutation(panel):
    expected = analyze_test(panel, TREATED, CUTOFF)
    mixed = panel.copy()
    mixed["date"] = mixed["date"].astype(object)
    mixed.loc[::2, "date"] = [pd.Timestamp(d) for d in mixed.loc[::2, "date"]]
    original = mixed.copy(deep=True)
    assert analyze_test(mixed, TREATED, CUTOFF) == expected
    pd.testing.assert_frame_equal(mixed, original)
