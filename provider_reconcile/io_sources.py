"""Load provider records from CSV or JSON sources.

CSV headers are matched case-insensitively to record fields; common aliases
(e.g. ``firstname``, `phone_number`, ``zipcode``) are accepted.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .model import ProviderRecord

_ALIASES = {
    "firstname": "first", "first_name": "first", "givenname": "first",
    "lastname": "last", "last_name": "last", "surname": "last",
    "phone_number": "phone", "phonenumber": "phone", "tel": "phone",
    "zipcode": "zip", "postal_code": "zip", "postalcode": "zip",
    "addr": "address", "street": "address", "address1": "address",
    "practice_name": "practice", "organization": "practice", "org": "practice",
    "taxonomy": "specialty", "provider_specialty": "specialty",
    "updated": "last_seen", "last_updated": "last_seen", "as_of": "last_seen",
}

_FIELDS = set(ProviderRecord().__dict__.keys())


def _canon(header: str) -> str:
    h = header.strip().lower().replace(" ", "_")
    if h in _FIELDS:
        return h
    return _ALIASES.get(h, h)


def from_rows(rows: list[dict], source: str) -> list[ProviderRecord]:
    out: list[ProviderRecord] = []
    for row in rows:
        kwargs = {}
        for k, v in row.items():
            field = _canon(str(k))
            if field in _FIELDS and field != "source":
                kwargs[field] = "" if v is None else str(v).strip()
        kwargs["source"] = source
        out.append(ProviderRecord(**kwargs))
    return out


def load_csv(path: str | Path, source: str = "") -> list[ProviderRecord]:
    p = Path(path)
    with p.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return from_rows(rows, source or p.stem)


def load_json(path: str | Path, source: str = "") -> list[ProviderRecord]:
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    rows = data["records"] if isinstance(data, dict) and "records" in data else data
    return from_rows(rows, source or p.stem)


def load(path: str | Path, source: str = "") -> list[ProviderRecord]:
    return load_json(path, source) if str(path).lower().endswith(".json") else load_csv(path, source)
