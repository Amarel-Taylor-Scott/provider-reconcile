"""Offline tests — normalization, matching, reconciliation, pipeline, report."""

from __future__ import annotations

import json

from provider_reconcile import (ProviderRecord, cluster, format_phone,
                                normalize_address, normalize_phone,
                                normalize_specialty, pair_score, run, to_json,
                                to_markdown)
from provider_reconcile.cli import build_demo_records


def test_normalizers():
    assert normalize_phone("(305) 555-0100") == "3055550100"
    assert normalize_phone("+1 305.555.0100") == "3055550100"
    assert normalize_phone("555-0100") == ""
    assert format_phone("3055550100") == "(305) 555-0100"
    assert normalize_specialty("Family Practice") == "family medicine"
    assert normalize_specialty("Cardiovascular Disease") == "cardiology"
    assert normalize_address("100 Ocean Drive") == normalize_address("100 Ocean Dr")


def test_pair_score_npi():
    a = ProviderRecord(npi="1", first="Jane", last="Smith")
    b = ProviderRecord(npi="1", first="J", last="Smith")
    c = ProviderRecord(npi="2", first="Jane", last="Smith")
    assert pair_score(a, b) == 1.0
    assert pair_score(a, c) == 0.0


def test_cluster_merges_npi_and_fuzzy():
    recs = [
        ProviderRecord(npi="1", first="Jane", last="Smith", state="FL", zip="33139"),
        ProviderRecord(npi="1", first="Jane A.", last="Smith", state="FL", zip="33139"),
        ProviderRecord(first="Bob", last="Jones", practice="Acme Health",
                       address="5 Main St", state="FL", zip="33139"),
        ProviderRecord(first="Bob", last="Jones", practice="Acme Health",
                       address="5 Main Street", state="FL", zip="33139"),
    ]
    groups = cluster(recs)
    assert len(groups) == 2  # the two Janes merge, the two Bobs merge


def test_different_npis_do_not_merge():
    recs = [
        ProviderRecord(npi="1", first="Jane", last="Smith", state="FL", zip="33139"),
        ProviderRecord(npi="2", first="Jane", last="Smith", state="FL", zip="33139"),
    ]
    assert len(cluster(recs)) == 2


def test_demo_pipeline_proposals():
    report = run(build_demo_records(),
                 trust={"npi_registry": 1.3, "insurer_roster": 1.0, "directory": 1.0},
                 master="directory")
    s = report.stats
    assert s["records"] == 5
    assert s["entities"] == 2          # Jane (x3) + John (x2)
    assert s["duplicates_merged"] == 3
    # find Jane's proposals
    jane = next(e for e in report.entities if e.npi == "1234567890")
    fields = {p.field: p for p in jane.proposals}
    # phone changed in both fresh feeds -> high-confidence auto-update
    assert "phone" in fields
    assert fields["phone"].action == "update"
    assert fields["phone"].proposed == "(305) 555-0199"
    assert fields["phone"].confidence >= 0.66


def test_specialty_normalization_avoids_false_conflict():
    # John Doe: directory 'Family Practice' vs feed 'Family Medicine' = same -> confirm (no proposal)
    report = run(build_demo_records(), master="directory")
    john = next(e for e in report.entities if e.npi == "2223334445")
    assert all(p.field != "specialty" for p in john.proposals)


def test_verifier_escalation_reduces_review():
    records = build_demo_records()
    # force a low-confidence scenario by removing trust weighting & adding a conflict
    records.append(ProviderRecord(npi="2223334445", first="John", last="Doe",
                                  practice="Bayside Family Care", phone="(786) 555-9999",
                                  address="50 Bay Street, Suite 7", state="FL", zip="33131",
                                  source="stale_feed", last_seen="2026-05-02"))

    seen = {"n": 0}

    def verifier(entity, proposal):
        seen["n"] += 1
        return ("update", 0.95)

    report = run(records, master="directory", verifier=verifier)
    # verifier only invoked on needs_review items, then they're resolved
    assert report.stats["escalated_to_verifier"] == seen["n"]
    assert report.stats["needs_review"] == 0


def test_report_renders():
    report = run(build_demo_records(), master="directory")
    md = to_markdown(report)
    assert "# 🩺 Provider Directory Reconciliation Report" in md
    assert "Auto-update proposals" in md
    assert "escalation rate" in md
    data = json.loads(to_json(report))
    assert data["stats"]["entities"] == 2
    assert "entities" in data
