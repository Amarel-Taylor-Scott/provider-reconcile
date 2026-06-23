# 🩺 provider-reconcile

[![CI](https://github.com/Amarel-Taylor-Scott/provider-reconcile/actions/workflows/ci.yml/badge.svg)](https://github.com/Amarel-Taylor-Scott/provider-reconcile/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Keep a healthcare provider/practice directory accurate — cost-efficiently.**

Provider data changes constantly: doctors move, practices rebrand or merge, phones
and addresses change, specialties appear differently across sources, and feeds
conflict. `provider-reconcile` continuously **detects, verifies, and proposes
updates** by reconciling your current directory against fresh data feeds:

1. **Entity resolution** — cluster records that refer to the same real provider
   (exact NPI, then fuzzy name/address/practice with blocking).
2. **Reconcile** — field-vote across the fresh sources into a golden record.
3. **Change proposals** — where the consensus differs from your directory, emit a
   proposal with a **confidence** and the **supporting sources** (provenance).
4. **Escalate only the ambiguous minority** — high-confidence changes are
   auto-applicable; low-confidence ones are flagged for review.

**Why it's cheap:** the deterministic pipeline resolves the bulk of fields with no
AI at all. You only pay a human (or an LLM, via a pluggable `verifier`) on the
small `needs_review` set — and every report quantifies that escalation rate.

The core is **pure-stdlib** (no dependencies, no network) and fully tested.

## Install

```bash
pip install -e .
```

## Quick start

```bash
# See it work on a built-in messy 3-source example (no files needed):
provider-reconcile demo

# Reconcile your own sources (CSV or JSON), naming each 'source:path':
provider-reconcile run directory:current.csv npi:npi_feed.csv insurer:roster.csv \
    --master directory --trust npi=1.3 insurer=1.0 --out report.md

# Machine-readable output:
provider-reconcile run directory:current.csv npi:npi_feed.csv --master directory --json
```

Example (`provider-reconcile demo`):

```markdown
- 5 records from 3 sources → 2 providers (3 duplicates merged)
- 3 change proposals: 3 auto-update · 0 need review
- 💸 escalation rate: 0% (only review items cost human/LLM time)

| Provider   | NPI        | Field    | Current             | → Proposed           | Conf | Sources                   |
| Jane Smith | 1234567890 | practice | Sunrise Cardiology  | Sunrise Heart Center | 1.0  | insurer_roster, npi_registry |
| Jane Smith | 1234567890 | phone    | (305) 555-0100      | (305) 555-0199       | 1.0  | insurer_roster, npi_registry |
```

## Input format

Any CSV/JSON with provider columns. Headers are matched case-insensitively, and
common aliases are accepted (`first_name`, `phone_number`, `zipcode`,
`practice_name`, `taxonomy`, `last_updated`, …). Recognized fields:

`npi, first, last, specialty, practice, phone, address, city, state, zip, last_seen`

## Library API + the verify hook

```python
from provider_reconcile import load, run, to_markdown

records = (load("current.csv", "directory")
           + load("npi_feed.csv", "npi"))

def verifier(entity, proposal):
    # called ONLY for needs_review proposals — wire in a human queue or an LLM:
    decision = my_llm_or_reviewer(entity, proposal)   # -> "update" / "reject"
    return (decision, 0.95)

report = run(records, master="directory", trust={"npi": 1.3}, verifier=verifier)
print(to_markdown(report))
print(report.stats)   # records, entities, duplicates_merged, auto_update, needs_review, escalation_rate
```

## How matching avoids false changes

- `(305) 555-0100`, `+1 305.555.0100` → same phone.
- `Family Practice` ≡ `Family Medicine`; `Cardiovascular Disease` ≡ `Cardiology`.
- `100 Ocean Drive` ≡ `100 Ocean Dr`.
- Records with **different known NPIs never merge**, even if names match.

## Notes & scope

This is a reconciliation/decisioning engine, not a data source: you bring the
feeds (NPPES/NPI registry exports, insurer rosters, your directory). It contains
no PHI and makes no network calls. Always validate proposals against your own
data-governance rules before applying them.

## License

[MIT](LICENSE) © Amarel Taylor Scott.
