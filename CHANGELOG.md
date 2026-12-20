# Changelog

## Unreleased

- Reject positive infinity in monthly price indexes instead of returning invalid
  restatement factors. Nonmissing index levels must be finite and positive.
  NaN still represents a missing observation; `factors` and `adjust` report
  a missing month if a source or target needs it.
