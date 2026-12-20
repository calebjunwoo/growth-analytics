# growth-analytics

[![CI](https://github.com/calebjunwoo/growth-analytics/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/calebjunwoo/growth-analytics/actions/workflows/ci.yml)

The analysis I run when a growth team asks where the next dollar should go. One Python package with one command, `growth`, covering three questions in the order they usually come up:

1. **Do the unit economics work?** `growth metrics`: CAC payback, LTV, viral loops, A/B test sizes.
2. **Did the ads cause the sales?** `growth experiment`: design and read a geo experiment with a synthetic control.
3. **Where should the budget go?** `growth budget`: fit a response curve per channel from weekly data and split a budget, using experiment results where you have them.

Each part is checked against simulated data where the true answer is known, and the tables below say how often it gets that answer right. Nothing here connects to an ad account; inputs are CSV and JSON. The dashboard that pulls the data from Google Ads and Meta is [ads-dashboard](https://github.com/calebjunwoo/ads-dashboard).

## Install

```sh
pip install git+https://github.com/calebjunwoo/growth-analytics
```

Python 3.11 or later; numpy, scipy and pandas.

## A worked example

All the output below is copied from real runs of these commands.

**Unit economics.** CAC of 200, 50 a month in revenue at 80% gross margin, 5% monthly churn:

```text
$ growth metrics payback --cac 200 --revenue 50 --margin 0.8 --churn 0.05
payback_months: 5
ltv: 800
ltv_to_cac: 4
```

Payback is computed from gross margin, not revenue. `growth metrics sample-size --baseline 0.10 --mde 0.02` gives 3,841 users per variant; `growth metrics k-factor --invites 5 --conversion 0.15` gives 0.75 and a ceiling of 4,000 users per 1,000 seeded.

**A geo experiment.** Ads on in three regions out of twenty, a 28-day test after 120 days of history. Here the data is simulated with a true lift of 8%:

```text
$ growth experiment simulate --out geo.csv --regions 20 --days 150 --start 2026-01-01 \
    --treated r00,r07,r13 --lift 0.08 --test-start 2026-04-30 --seed 3
$ growth experiment analyze --csv geo.csv --treated r00,r07,r13 --start 2026-04-30
lift      +7.58%
interval  +3.54% to +11.62%
p-value   0.015
diff-in-diff lift  +6.88%
pre-period fit error  2.57%
```

Before a test, `growth experiment design` picks the regions that are easiest to match and estimates the chance of detecting each lift. For this panel it suggested r05, r10 and r15, with a 16% chance of detecting a 5% lift in 28 days and 60% for 10%. That is the number to show before anyone agrees to a test.

**The budget.** Three years of weekly spend and outcome for search, social and video, simulated so that spend in all three channels rises and falls together, as it often does in real accounts. Split 330 a week:

```text
$ growth budget allocate --csv weekly.csv --budget 330
current (mean mix scaled to the budget)
  search: 101.4 per week
  social: 81.0 per week
  video: 147.5 per week

recommended
  search: 111.4 per week
  social: 100.8 per week
  video: 117.8 per week

predicted gain: 0.4 per week (5th to 95th percentile -19.3 to 40.6)
warning: spend on search and social is highly correlated (0.86), so their effects cannot be told apart
...
```

The warnings matter more than the split. When channels move together, weekly data cannot say which one did the work, so the tool moves cautiously and says why. A geo test on one channel breaks the tie. `growth budget allocate --lift-tests tests.json` reads the experiment's JSON output as it is:

```json
[{"channel": "social", "spend_before": 77, "spend_after": 100, "baseline_outcome": 1823,
  "geo_result": <output of growth experiment analyze --json>}]
```

With a social test added, the recommendation moves to 116.7 / 102.8 / 110.6. Because the data is simulated, the true curves are known: the best split would gain 27.7 a week, the recommendation without the test gains 17.9, and with the test 21.4. In both runs, the predicted gain is far below the real one. On data like this the tool is conservative, so treat its gain as a floor.

## How well it works

**Experiments.** 200 simulated tests per row, 20 regions with 3 treated, 120 days of history and a 28-day test unless the row says otherwise. Coverage is how often the 95% interval contains the true lift; "flagged" is the share with p < 0.05.

| Scenario | True lift | Bias | Coverage | Flagged |
| --- | ---: | ---: | ---: | ---: |
| no effect | 0% | +0.05 pp | 99% | 1% |
| lift 2% | 2% | +0.05 pp | 99% | 24% |
| lift 5% | 5% | +0.05 pp | 98% | 84% |
| lift 10% | 10% | +0.05 pp | 98% | 100% |
| no effect, noisy regions | 0% | +0.10 pp | 98% | 2% |
| lift 10%, noisy regions | 10% | +0.11 pp | 97% | 90% |
| no effect, 90 days of history, 14-day test | 0% | -0.11 pp | 96% | 4% |
| no effect, 180 days of history | 0% | -0.12 pp | 89% | 11% |
| no effect, 300 days of history | 0% | -0.03 pp | 100% | 0% |

The estimate is close to the truth in every case, and with 120 days of history the interval is conservative. With 180 days it is not: 11% of tests with no effect are flagged against an intended 5%. More history is not automatically better, and the 180-day case is where I would distrust a borderline p-value.

**Budget.** 40 simulated worlds per row. "Gain captured" is the share of the best possible gain that the recommendation achieves.

| Scenario | Gain captured (median) | True gain inside the 90% range | Runs with a warning |
| --- | ---: | ---: | ---: |
| standard | 87% | 85% | 0% |
| true curve steeper than the model assumes | 91% | 80% | 0% |
| spend correlation 0.95 | 19% | 88% | 100% |
| almost constant spend | 17% | 95% | 100% |
| standard, correct lift tests | 92% | 82% | 2% |
| standard, one lift test twice too large | 26% | 10% | 92% |

When the history has the information, the split captures most of the gain. When it does not, the tool captures little and warns every time. A wrong lift test is the dangerous case: it pulls the recommendation the wrong way and makes the range confidently wrong. The tool warns in 92% of those runs, because the test disagrees with the weekly data, but it cannot tell which of the two is wrong.

Rerun both tables with `python scripts/validate_experiments.py` and `python scripts/validate_budget.py` (a few minutes each).

## Layout

```
src/growth_analytics/metrics/      unit economics, no dependencies beyond the standard library
src/growth_analytics/experiments/  geo experiments: simulate, design, analyze
src/growth_analytics/budget/       response curves, allocation, bootstrap ranges, lift-test calibration
src/growth_analytics/cli.py        the growth command
scripts/                           the two validation tables above
```

This repository joins three projects that started separately: growth-metrics-kit, incrementality-lab and budget-optimizer. Their full history is here.

## Development

```sh
pip install -e ".[dev]"
pytest          # 238 tests
ruff check . && mypy src
```

## Scope

Simulated panels have no spillover between regions, and simulated spend moves on its own schedule, not in response to demand. Real data where spend follows sales needs care that these checks do not cover. There are no confidence intervals in the unit-economics calculators beyond the test-size formula, no cohort curves and no discounting.

## Licence

MIT.
