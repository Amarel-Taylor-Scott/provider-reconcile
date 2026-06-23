"""provider-reconcile — keep a healthcare provider/practice directory accurate.

Cluster records across sources (entity resolution), reconcile each provider into a
golden record, and emit verify-then-update change proposals with confidence and
provenance — escalating only the ambiguous minority.
"""

from __future__ import annotations

from .__version__ import __version__
from .io_sources import from_rows, load, load_csv, load_json
from .match import cluster, pair_score
from .model import (ProviderRecord, format_phone, normalize_address,
                    normalize_phone, normalize_specialty)
from .pipeline import ReconcileReport, run
from .reconcile import ChangeProposal, EntityResult, reconcile_entity
from .report import to_json, to_markdown

__all__ = [
    "__version__",
    "ProviderRecord", "normalize_phone", "format_phone", "normalize_specialty",
    "normalize_address",
    "cluster", "pair_score",
    "reconcile_entity", "ChangeProposal", "EntityResult",
    "run", "ReconcileReport",
    "load", "load_csv", "load_json", "from_rows",
    "to_markdown", "to_json",
]
