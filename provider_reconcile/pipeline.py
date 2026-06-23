"""The end-to-end pipeline: cluster -> reconcile -> (optional verify) -> report.

Cost-efficiency by design: the deterministic stages resolve the vast majority of
fields. Only proposals flagged ``needs_review`` are candidates for escalation to
the optional ``verifier`` (a human queue or an LLM call) — so you pay for AI only
on the genuinely ambiguous minority, and the stats quantify exactly how many.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

from .match import cluster
from .model import ProviderRecord
from .reconcile import ChangeProposal, EntityResult, reconcile_entity

# verifier(entity, proposal) -> (decision, confidence) where decision in
# {"update", "reject", "review"}. Default: no verifier (everything stays as-is).
Verifier = Callable[[EntityResult, ChangeProposal], tuple]


@dataclass
class ReconcileReport:
    entities: list[EntityResult]
    stats: dict


def run(
    records: list[ProviderRecord],
    *,
    trust: dict[str, float] | None = None,
    master: Optional[str] = None,
    threshold: float = 0.82,
    verifier: Optional[Verifier] = None,
) -> ReconcileReport:
    groups = cluster(records, threshold)
    entities = [reconcile_entity(g, trust, master) for g in groups]

    escalated = 0
    for ent in entities:
        for prop in ent.proposals:
            if prop.needs_review and verifier is not None:
                try:
                    decision = verifier(ent, prop)
                except Exception:
                    continue
                escalated += 1
                if not decision:
                    continue
                verdict = decision[0]
                if verdict == "update":
                    prop.action, prop.needs_review = "update", False
                elif verdict == "reject":
                    prop.action, prop.needs_review = "confirm", False
                if len(decision) > 1 and decision[1] is not None:
                    prop.confidence = round(float(decision[1]), 3)

    proposals = [p for e in entities for p in e.proposals]
    stats = {
        "sources": len({r.source for r in records}),
        "records": len(records),
        "entities": len(entities),
        "duplicates_merged": len(records) - len(entities),
        "proposals": len(proposals),
        "auto_update": sum(1 for p in proposals if p.action == "update"),
        "needs_review": sum(1 for p in proposals if p.needs_review),
        "escalated_to_verifier": escalated,
    }
    total_decisions = max(1, len(proposals))
    stats["escalation_rate"] = round(stats["needs_review"] / total_decisions, 3)
    return ReconcileReport(entities=entities, stats=stats)
