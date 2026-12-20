# Changelog

## Unreleased

- Reject invalid dates, nonfinite outcomes, duplicate treatment regions, invalid
  confidence levels and zero counterfactuals. Refuse to shorten placebo windows
  when the history cannot support the requested test horizon.
- Validate simulation and design settings; include `alpha` and `df` in JSON results.
- Scan complete Git history in CI with a pinned gitleaks binary.
- `scripts/validate.py --history-days ... [--test-days N]` checks no effect and a 5% lift
  at every supplied history length. Rows are flushed as they finish for long runs.
- Invalid run counts, history lengths and test lengths exit with an argument error.

## 0.1.2 (2026-12-08)

- The placebo windows used for the interval and p-value are now as long as the test and each is predicted from all earlier days. Power at a 5% lift went from 72% to 84% on the default setup.
- `scripts/validate.py` also reports other history lengths. It showed that calibration worsens with 180 days of history (11% of no-effect tests flagged); this is documented, not fixed.

## 0.1.1 (2026-12-08)

- `incrementality analyze --json` prints the result as JSON so other tools can read it.

## 0.1.0 (2026-12-08)

- Synthetic panel simulator with an injected lift.
- Synthetic control weights and input checks.
- Lift, interval and p-value from an out-of-sample placebo spread.
- Region suggestion and power by sliding window.
- Command line interface and `scripts/validate.py`.
