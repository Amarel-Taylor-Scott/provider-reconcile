"""Provider record model + field normalizers.

Healthcare provider data arrives messy and inconsistent across sources. These
normalizers put fields into a canonical form so the same real-world value matches
regardless of formatting ("Family Practice" vs "Family Medicine", "(305)
555-0100" vs "305.555.0100", "Street" vs "St").
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_NONDIGIT = re.compile(r"\D+")
_NONALNUM = re.compile(r"[^a-z0-9 ]+")
_WS = re.compile(r"\s+")


def normalize_phone(value: str) -> str:
    digits = _NONDIGIT.sub("", value or "")
    if len(digits) > 10:
        digits = digits[-10:]
    return digits if len(digits) == 10 else ""


def format_phone(digits: str) -> str:
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}" if len(digits) == 10 else (digits or "")


def norm_text(value: str) -> str:
    return _WS.sub(" ", _NONALNUM.sub(" ", (value or "").lower())).strip()


_SPECIALTY = {
    "family practice": "family medicine",
    "family physician": "family medicine",
    "internal med": "internal medicine",
    "cardiovascular disease": "cardiology",
    "cardiovascular": "cardiology",
    "peds": "pediatrics",
    "ob gyn": "obstetrics and gynecology",
    "obgyn": "obstetrics and gynecology",
    "ent": "otolaryngology",
}


def normalize_specialty(value: str) -> str:
    n = norm_text(value)
    return _SPECIALTY.get(n, n)


_ADDR = {
    "street": "st", "avenue": "ave", "boulevard": "blvd", "drive": "dr",
    "road": "rd", "lane": "ln", "court": "ct", "suite": "ste",
    "apartment": "apt", "floor": "fl", "north": "n", "south": "s",
    "east": "e", "west": "w",
}


def normalize_address(value: str) -> str:
    n = norm_text(value)
    for long, short in _ADDR.items():
        n = re.sub(rf"\b{long}\b", short, n)
    return n


@dataclass
class ProviderRecord:
    npi: str = ""
    first: str = ""
    last: str = ""
    specialty: str = ""
    practice: str = ""
    phone: str = ""
    address: str = ""
    city: str = ""
    state: str = ""
    zip: str = ""
    source: str = ""
    last_seen: str = ""   # ISO date string preferred (lexicographically comparable)

    def name(self) -> str:
        return f"{self.first} {self.last}".strip()

    def name_norm(self) -> str:
        return norm_text(self.name())

    def block_key(self) -> tuple[str, str, str]:
        return (norm_text(self.last), (self.state or "").upper(), (self.zip or "")[:3])
