# incrementality-lab

Design and read geo experiments in Python. Turn ads on in some regions, leave similar regions alone, and estimate how much of the difference the ads caused.

The point of the repo is the checking. Every number the tool produces can be compared with a simulated experiment where the true effect is known, and `scripts/validate.py` does that and prints the result.

Everything here runs on synthetic data. No ad account is contacted and no client data is used.

The interval and p-value are experimental. Calibration depends on the history length;
the 180-day case below exceeds the intended false-positive rate.

## What it does

| Command | What it does |
| --- | --- |
| `incrementality simulate` | Writes a daily panel of regions with trend, weekday and yearly pattern, a shared shock and noise, and an optional lift you choose |
| `incrementality design` | Picks regions that are easy to match and estimates how often a test of a given length would detect each lift |
| `incrementality analyze` | Reads a finished test and reports the lift, an interval, a p-value and a plain difference-in-differences number for comparison |

The same functions are available as a library: `simulate_panel`, `suggest_treated`, `power_curve`, `analyze_test`.

## Install

```bash
pip install -e .
```

Python 3.11 or newer. Runtime dependencies are numpy, scipy and pandas.

## Example

An experiment with a true lift of 8%, 3 treated regions out of 20, 120 days of history and a 28-day test:

```text
$ incrementality simulate --out p.csv --regions 20 --days 148 \
    --treated r00,r01,r02 --lift 0.08 --test-start 2026-05-01 --seed 7
$ incrementality analyze --csv p.csv --treated r00,r01,r02 --start 2026-05-01
lift      +8.50%
interval  +5.31% to +11.69%
p-value   0.003
diff-in-diff lift  +8.39%
pre-period fit error  2.43%
```

Input for `analyze` is a CSV with `date`, `region` and `outcome` columns, one row per
region per calendar day. Dates must be consecutive and every region must have every
date. Outcomes must be finite and nonnegative. Invalid inputs return an error.

`analyze --json` includes `alpha` and `df`, the confidence level parameter and the t
degrees of freedom used for the interval. Keep these fields when converting a geo
result into evidence for another model.

## How it works

1. **Counterfactual.** Each region's history is divided by its own average. The treated regions' average is then matched with a mix of control regions: nonnegative weights that sum to 1 and make the mix track the treated series before the test. After the test starts, that mix is what the treated regions would have done without ads.
2. **Lift.** Treated total over counterfactual total across the test days, minus 1.
3. **Uncertainty.** The same lift number is computed on earlier windows of the history that are as long as the test, each predicted with weights fit only on days before it. The windows slide by a quarter of their length. The spread of those pretend lifts is the noise. The interval and p-value use that spread with a t distribution, and the degrees of freedom are the number of non-overlapping test-length windows the history holds after the first 28 days.
4. **Design.** Regions the others track well are suggested for treatment. Power is the share of pretend tests, with the window slid along your history and the lift added by hand, that come out significant.

## How it was checked

`python scripts/validate.py --runs 200 --seed 1` ran 200 simulated experiments per row. Each has 20 regions and 3 treated regions; history and test length are 120 and 28 days unless the row says otherwise. This is the script's output, unedited:

| scenario | true lift | bias | spread | interval coverage | share flagged (p < 0.05) |
| --- | --- | --- | --- | --- | --- |
| no effect | +0% | +0.05% | 0.90% | 99% | 1% |
| lift 2% | +2% | +0.05% | 0.92% | 99% | 24% |
| lift 5% | +5% | +0.05% | 0.95% | 98% | 84% |
| lift 10% | +10% | +0.05% | 0.99% | 98% | 100% |
| lift 20% | +20% | +0.05% | 1.09% | 98% | 100% |
| no effect, noisy regions (10%) | +0% | +0.10% | 1.76% | 98% | 2% |
| lift 10%, noisy regions (10%) | +10% | +0.11% | 1.93% | 97% | 90% |
| no effect, 90 days of history, 14-day test | +0% | -0.11% | 1.28% | 96% | 4% |
| no effect, 180 days of history | +0% | -0.12% | 1.49% | 89% | 11% |
| no effect, 300 days of history | +0% | -0.03% | 1.06% | 100% | 0% |
| lift 5%, 180 days of history | +5% | -0.12% | 1.57% | 88% | 87% |

Reading it:

- On the default setup the estimate is close to unbiased, the intervals cover the truth more often than the nominal 95%, and a test with no effect was flagged in 1% of runs against the 5% allowed. The cost of being careful is power: with this history a 2% lift is flagged in about one run in four, a 5% lift in about five of six.
- The calibration is not uniform. With 180 days of history, no-effect tests were flagged in 11% of runs and the intervals covered 89%. With 300 days they were flagged in 0%. In this simulator the regions' yearly patterns differ and the test window lands where that pattern is steepest, so the gap between the synthetic control and the treated regions is larger than the earlier pre-period windows suggest. A real history can behave the same way when the seasonal slope is steep at the test start. Treat a p-value near 0.05 as borderline.

What I changed because of these checks: the first version took its spread from gaps measured inside the fitted window. Its intervals covered the truth only 78% of the time and it flagged 32% of no-effect experiments. The second version used short blocks that were shorter than the test, which hid the fact that errors grow with the prediction horizon. The current version measures the spread on windows as long as the test, each predicted from the days before it, the same way the real test is. A broader check across history lengths found the 180-day problem above, and it is not fixed.

Tests: `pytest`. They cover the weights (nonnegative, sum to 1, recover a known mixture), input checks (unbalanced, duplicate, NaN, zero or negative data, too few controls or days), recovery of an injected lift and the CLI. CI runs them on Python 3.11 to 3.13 with ruff and a secret scan.

## What this does not show

- Only simulated data has been used. The simulation is mine, so it is friendlier than real sales data in ways I cannot list. Real regions have promotions, holidays and spillover that this does not model.
- Spillover between treated and control regions makes the estimated lift smaller than the truth.
- It requires at least three control regions, at least 28 pre-period days and enough
  additional history to evaluate a placebo window as long as the test. A 28-day
  history cannot calibrate a 56-day test. More regions and a stable history are
  needed for a useful comparison; meeting the input checks alone does not establish
  reliable inference.
- It does not compare with the lift studies that ad platforms offer, and it makes no claim about how it would rank against them.
- The power numbers in `design` come from sliding windows along your own history, so they are only as good as that history.

## Not covered

- Connections to Google Ads or Meta. Input is a CSV.
- Marketing mix modelling or budget allocation.
- Multiple outcome metrics, staggered start dates, or regions that change treatment during the test.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
python scripts/validate.py --runs 200 --seed 1
```

To check calibration across history lengths, run the same no-effect and 5% lift cases
with a fixed 28-day test:

```bash
python -u scripts/validate.py --runs 100 --seed 1 \
    --history-days 90 120 150 180 210 240 270 300 --test-days 28
```

This replaces the default scenarios for that run. Each history gets both cases, so
changes to the intervals can be checked for false positives and lost power together.
Use a different seed for a separate check before accepting a method change. These
checks do not fix the calibration problem described above.

Built solo by Caleb Junwoo Park with Claude Code. MIT licence.
