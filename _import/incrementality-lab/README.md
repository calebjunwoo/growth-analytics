# incrementality-lab

Design and read geo experiments in Python. Turn ads on in some regions, leave similar regions alone, and estimate how much of the difference the ads caused.

The point of the repo is the checking. Every number the tool produces can be compared with a simulated experiment where the true effect is known, and `scripts/validate.py` does that and prints the result. Everything here runs on synthetic data. No ad account is contacted and no client data is used.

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
$ incrementality analyze --panel panel.csv --treated R01 R07 R13 --start 2025-05-01
pre-period fit: treated mean 1142.8, synthetic control 1142.8, RMSPE 30.99 (2.71% of the level), R^2 0.9839
lift: +6.90%  (90% interval +4.09% to +10.14%, p = 0.002)
DiD check: +7.29%  (parallel trends, for comparison)
```

The 90% interval covered the true 8% in this run. It does not always.

## Design choices

The synthetic control is a weighted average of the untreated regions. The weights are non-negative, sum to 1, and are chosen to match the treated mean as closely as possible over the history. A small penalty on the sum of squared weights (`ridge=0.1`, scaled by the number of control regions and the spread of the data) keeps the fit off a corner solution.

The interval and the p-value come from placebo tests: the same analysis is run on fake test dates inside the history, where the true effect is zero by construction, and the spread of those fake lifts says how much the method moves on its own. The interval is the estimate minus the 5th and 95th percentiles of that spread. The p-value is the share of placebos at least as far from zero as the estimate, counting the estimate itself in the denominator, so it is never 0.

The checks below drove three changes:

- the placebo dates now leave a gap of one test length before the real test starts, so a placebo window cannot overlap the real test;
- the design step requires the synthetic control to fit the whole history, not just its tail;
- the fit is reported with every analysis, so a poor match is visible rather than hidden.

## Verification

`scripts/validate.py` repeats the whole pipeline on simulated data where the true lift is known. Each case runs 200 times and records how often the tool reports a significant result when nothing happened (false positive rate, at p < 0.10), how often the 90% interval contains the true lift (coverage), and how close the estimate is (bias). The history length is the main thing varied.

| Case | History | True lift | False positive rate | Coverage | Mean estimate | Bias |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| no effect, 60-day history | 60d | 0% | 0.115 | 0.875 | -0.20% | -0.20 pp |
| no effect, 120-day history | 120d | 0% | 0.080 | 0.915 | +0.22% | +0.22 pp |
| no effect, 180-day history | 180d | 0% | 0.160 | 0.820 | +0.16% | +0.16 pp |
| 5% lift, 120-day history | 120d | 5% | — | 0.905 | 4.97% | -0.03 pp |
| 10% lift, 120-day history | 120d | 10% | — | 0.910 | 9.92% | -0.08 pp |

Reading the table:

- With 120 days of history the false-positive rate is 0.080 against an intended 0.10, and coverage is 0.915 against an intended 0.90. With a 5% or 10% lift the estimate is within 0.1 percentage points of the truth on average.

```bash
python scripts/validate.py --reps 200
```

The default run does 30 reps and takes about 15 seconds; 200 reps takes a few minutes. `tests/` covers the panel simulator, the synthetic control fit, the placebo interval and the CLI. The CI workflow runs them on Python 3.11, 3.12 and 3.13.

## Scope

The interval and p-value are experimental: calibration depends on the history length, and the 180-day case above exceeds the intended false-positive rate (0.160 vs 0.10, coverage 0.820 vs 0.90), so longer history is not automatically better here. Simulated panels have no spillover between regions, so a real test where ads leak into control regions is outside what the checks cover. Real data would need a daily panel with a complete date-by-region grid, no missing values, positive values, and treated regions that are easy to match — the design step reports which regions those are. Input is CSV only; there is no connection to an ad platform.

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m pytest
```

## Licence

MIT.
