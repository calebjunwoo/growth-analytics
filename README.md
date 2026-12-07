# incrementality-lab

Design and read geo experiments in Python. Turn ads on in some regions, leave similar regions alone, and estimate how much of the difference the ads caused.

The point of the repo is the checking. Every number the tool produces can be compared with a simulated experiment where the true effect is known, and `scripts/validate.py` does that and prints the result.

Everything here runs on synthetic data. No ad account is contacted and no client data is used.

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
interval  +5.17% to +11.83%
p-value   0.008
diff-in-diff lift  +8.39%
pre-period fit error  2.43%
```

Input for `analyze` is a CSV with `date`, `region` and `outcome` columns, one row per region per day.

## How it works

1. **Counterfactual.** Each region's history is divided by its own average. The treated regions' average is then matched with a mix of control regions: nonnegative weights that sum to 1 and make the mix track the treated series before the test. After the test starts, that mix is what the treated regions would have done without ads.
2. **Lift.** Treated total over counterfactual total across the test days, minus 1.
3. **Uncertainty.** The same lift number is computed on earlier windows of the history that are as long as the test, each predicted with weights fit only on days before it. The spread of those pretend lifts is the noise. The interval and p-value use that spread with a t distribution, and the degrees of freedom are the number of non-overlapping test-length windows in the part of the history that was predicted out of sample (the later 60%).
4. **Design.** Regions the others track well are suggested for treatment. Power is the share of pretend tests, with the window slid along your history and the lift added by hand, that come out significant.

## How it was checked

`python scripts/validate.py --runs 200 --seed 1` ran 200 simulated experiments per row. Each has 20 regions, 3 treated, 120 history days and a 28-day test. This is the script's output, unedited:

| scenario | true lift | bias | spread | interval coverage | share flagged (p < 0.05) |
| --- | --- | --- | --- | --- | --- |
| no effect | +0% | +0.05% | 0.90% | 99% | 1% |
| lift 2% | +2% | +0.05% | 0.92% | 99% | 22% |
| lift 5% | +5% | +0.05% | 0.95% | 99% | 72% |
| lift 10% | +10% | +0.05% | 0.99% | 99% | 98% |
| lift 20% | +20% | +0.05% | 1.09% | 99% | 100% |
| no effect, noisy regions (10%) | +0% | +0.10% | 1.76% | 100% | 0% |
| lift 10%, noisy regions (10%) | +10% | +0.11% | 1.93% | 100% | 78% |

Reading it: the estimate is close to unbiased, the intervals cover the truth more often than the nominal 95%, and a test with no effect was flagged in 1% of runs against the 5% allowed. The cost of being careful is power. With this much history, a 2% lift is flagged in about one run in five and a 5% lift in about seven of ten.

What I changed because of these checks: the first version took its spread from gaps measured inside the fitted window. Its intervals covered the truth only 78% of the time and it flagged 32% of no-effect experiments. Gaps between a synthetic control and its target persist for weeks, so a short history holds only a few independent windows. The current method pays for that, and the numbers above are what it costs.

Tests: `pytest`. They cover the weights (nonnegative, sum to 1, recover a known mixture), input checks (unbalanced, duplicate, NaN, zero or negative data, too few controls or days), recovery of an injected lift and the CLI. CI runs them on Python 3.11 to 3.13 with ruff and a secret scan.

## What this does not show

- Only simulated data has been used. The simulation is mine, so it is friendlier than real sales data in ways I cannot list. Real regions have promotions, holidays and spillover that this does not model.
- Spillover between treated and control regions makes the estimated lift smaller than the truth.
- It needs about 10 or more regions and a stable history of at least 28 days before the test. Fewer regions or a shorter history raises an error instead of returning a number.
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

Built solo by Caleb Junwoo Park with Claude Code. MIT licence.
