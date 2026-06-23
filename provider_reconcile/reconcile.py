"""Reconcile a cluster of records into a golden record + change proposals.

When a ``master`` source (your current directory) is given, each field is
field-voted across the *fresh* sources; if their consensus differs from the
master, a **change proposal** is produced with a confidence and the supporting
sources. High-confidence proposals are auto-applicable updates; ambiguous ones
are flagged for review (the only cases worth escalating to a human or an LLM).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .model import (ProviderRecord, normalize_address, normalize_phone,
                    normalize_specialty, norm_text)

FIELDS = ("practice", "phone", "address", "specialty")


@dataclass
class ChangeProposal:
    npi: str
    name: str
    field: str
    current: str
    proposed: str
    action: str            # "update" | "confirm" | "review"
    confidence: float
    supporting_sources: list[str]
    needs_review: bool


@dataclass
class EntityResult:
    npi: str
    name: str
    golden: dict[str, str]
    proposals: list[ChangeProposal]
    member_count: int
    sources: list[str]


def _norm_field(name: str, value: str) -> str:
    if name == "phone":
        return normalize_phone(value)
    if name == "specialty":
        return normalize_specialty(value)
    if name == "address":
        return normalize_address(value)
    return norm_text(value)


def _display(name: str, members: list[ProviderRecord], chosen: str) -> str:
    for m in members:
        raw = getattr(m, name)
        if raw and _norm_field(name, raw) == chosen:
            return raw
    return chosen


def reconcile_entity(
    members: list[ProviderRecord],
    trust: dict[str, float] | None = None,
    master: str | None = None,
    *,
    update_threshold: float = 0.66,
    review_low: float = 0.40,
) -> EntityResult:
    trust = trust or {}
    npi = next((m.npi for m in members if m.npi), "")
    name = next((m.name() for m in members if m.name()), "")
    masters = [m for m in members if master and m.source == master]
    fresh = [m for m in members if not (master and m.source == master)]
    pool = fresh or members

    golden: dict[str, str] = {}
    proposals: list[ChangeProposal] = []

    for fname in FIELDS:
        weights: dict[str, float] = {}
        srcs: dict[str, set[str]] = {}
        for m in pool:
            nv = _norm_field(fname, getattr(m, fname))
            if not nv:
                continue
            weights[nv] = weights.get(nv, 0.0) + trust.get(m.source, 1.0)
            srcs.setdefault(nv, set()).add(m.source)
        if not weights:
            continue

        total = sum(weights.values())
        best = max(weights, key=lambda k: weights[k])
        confidence = round(weights[best] / total, 3)
        golden[fname] = _display(fname, pool, best)

        if master:
            current = getattr(masters[0], fname) if masters else ""
            current_norm = _norm_field(fname, current)
            if current_norm == best:
                action, needs_review = "confirm", False
            elif confidence >= update_threshold:
                action, needs_review = "update", False
            else:
                action, needs_review = "review", True
            if action == "confirm":
                continue  # nothing to change
            proposals.append(ChangeProposal(
                npi=npi, name=name, field=fname, current=current,
                proposed=golden[fname], action=action, confidence=confidence,
                supporting_sources=sorted(srcs[best]), needs_review=needs_review,
            ))
        else:
            if len(weights) > 1:  # sources disagree -> consolidate / flag
                action = "update" if confidence >= update_threshold else "review"
                proposals.append(ChangeProposal(
                    npi=npi, name=name, field=fname, current="(multiple sources)",
                    proposed=golden[fname], action=action, confidence=confidence,
                    supporting_sources=sorted(srcs[best]),
                    needs_review=(action == "review"),
                ))

    return EntityResult(
        npi=npi, name=name, golden=golden, proposals=proposals,
        member_count=len(members), sources=sorted({m.source for m in members}),
    )
