# Changelog

## 0.2.1 (2026-12-24)

First release on PyPI: `pip install growth-analytics`. The code is the same as 0.2.0.

## 0.2.0 (2026-12-21)

growth-metrics-kit, incrementality-lab and budget-optimizer are now one package, `growth-analytics`, with one command, `growth`. The history of all three is kept in this repository.

- `growth metrics`: the calculators from growth-metrics-kit (`growth_analytics.metrics`).
- `growth experiment`: geo experiments from incrementality-lab (`growth_analytics.experiments`).
- `growth budget`: response curves and budget splits from budget-optimizer (`growth_analytics.budget`). It reads `growth experiment analyze --json` output directly as a lift test.
- Requires Python 3.11.

Upgrading: replace `growth_metrics_kit`, `incrementality_lab` and `budget_optimizer` imports with `growth_analytics.metrics`, `.experiments` and `.budget`, and the `growth-metrics`, `incrementality` and `budget-optimizer` commands with `growth metrics`, `growth experiment` and `growth budget`.

## Earlier

Released separately as growth-metrics-kit 0.1.0, incrementality-lab 0.1.2 and budget-optimizer 0.1.0.
