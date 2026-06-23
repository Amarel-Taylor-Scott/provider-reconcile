# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-06-22

### Added
- Field normalizers (phone, specialty synonyms, address abbreviations).
- Entity resolution: exact-NPI + blocked fuzzy matching (name/address/practice)
  with union-find clustering.
- Reconciliation: weighted field voting into a golden record, conflict detection,
  and verify-then-update change proposals with confidence + provenance.
- Cost-efficient pipeline: optional `verifier` hook escalates only `needs_review`
  proposals; stats report the escalation rate.
- Markdown + JSON reports; CSV/JSON source loading with header aliases.
- `provider-reconcile` CLI: `run`, `demo`, `version`. 8 offline tests + CI.
