"""Render a ReconcileReport as Markdown or JSON."""

from __future__ import annotations

import json
from dataclasses import asdict

from .pipeline import ReconcileReport


def to_dict(report: ReconcileReport) -> dict:
    return {
        "stats": report.stats,
        "entities": [
            {
                "npi": e.npi,
                "name": e.name,
                "sources": e.sources,
                "member_count": e.member_count,
                "golden": e.golden,
                "proposals": [asdict(p) for p in e.proposals],
            }
            for e in report.entities
        ],
    }


def to_json(report: ReconcileReport) -> str:
    return json.dumps(to_dict(report), indent=2)


def to_markdown(report: ReconcileReport) -> str:
    s = report.stats
    out: list[str] = []
    out.append("# 🩺 Provider Directory Reconciliation Report\n")
    out.append(
        f"- **{s['records']}** records from **{s['sources']}** sources → "
        f"**{s['entities']}** providers (**{s['duplicates_merged']}** duplicates merged)"
    )
    out.append(
        f"- **{s['proposals']}** change proposals: "
        f"**{s['auto_update']}** auto-update · **{s['needs_review']}** need review"
    )
    out.append(
        f"- 💸 escalation rate: **{int(s['escalation_rate'] * 100)}%** "
        f"(only review items cost human/LLM time)\n"
    )

    updates = [(e, p) for e in report.entities for p in e.proposals if p.action == "update"]
    reviews = [(e, p) for e in report.entities for p in e.proposals if p.needs_review]

    out.append("## ✅ Auto-update proposals\n")
    if updates:
        out.append("| Provider | NPI | Field | Current | → Proposed | Conf | Sources |")
        out.append("|----------|-----|-------|---------|-----------|------|---------|")
        for e, p in updates:
            out.append(f"| {p.name} | {p.npi or '—'} | {p.field} | {p.current or '—'} | "
                       f"{p.proposed} | {p.confidence} | {', '.join(p.supporting_sources)} |")
    else:
        out.append("_None._")
    out.append("")

    out.append("## 🔎 Needs review (escalate)\n")
    if reviews:
        out.append("| Provider | NPI | Field | Current | Candidate | Conf | Sources |")
        out.append("|----------|-----|-------|---------|-----------|------|---------|")
        for e, p in reviews:
            out.append(f"| {p.name} | {p.npi or '—'} | {p.field} | {p.current or '—'} | "
                       f"{p.proposed} | {p.confidence} | {', '.join(p.supporting_sources)} |")
    else:
        out.append("_None._")
    out.append("")
    return "\n".join(out)
