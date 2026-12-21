# Changelog

## 0.3.1 (2026-12-22)

- Reject positive infinity in monthly price indexes instead of returning invalid
  restatement factors ([#18](https://github.com/onuryuksel17/tms29/pull/18)).
  Nonmissing levels must be finite and positive: both `+inf` and `-inf` raise
  `ValueError`. Missing-month behavior is unchanged: an unused `NaN` is allowed;
  `factors` and `adjust` report a missing month if a source or target needs it.
