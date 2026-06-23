"""Entity resolution — cluster records that refer to the same real provider.

Strategy (cheap and deterministic):
1. Exact NPI match (the authoritative key) merges immediately.
2. Otherwise, block by (last name, state, zip3) and score candidate pairs with
   fuzzy similarity on name/address/practice; merge above a threshold.

Blocking keeps this O(n) in practice instead of comparing every pair.
"""

from __future__ import annotations

from difflib import SequenceMatcher

from .model import ProviderRecord, norm_text, normalize_address


def _ratio(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def pair_score(a: ProviderRecord, b: ProviderRecord) -> float:
    if a.npi and b.npi:
        return 1.0 if a.npi == b.npi else 0.0
    name = _ratio(a.name_norm(), b.name_norm())
    addr = _ratio(normalize_address(a.address), normalize_address(b.address))
    prac = _ratio(norm_text(a.practice), norm_text(b.practice))
    return 0.55 * name + 0.25 * addr + 0.20 * prac


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def cluster(records: list[ProviderRecord], threshold: float = 0.82) -> list[list[ProviderRecord]]:
    uf = _UnionFind(len(records))

    by_npi: dict[str, list[int]] = {}
    for i, r in enumerate(records):
        if r.npi:
            by_npi.setdefault(r.npi, []).append(i)
    for ids in by_npi.values():
        for j in ids[1:]:
            uf.union(ids[0], j)

    blocks: dict[tuple, list[int]] = {}
    for i, r in enumerate(records):
        blocks.setdefault(r.block_key(), []).append(i)
    for ids in blocks.values():
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                i, j = ids[x], ids[y]
                if uf.find(i) == uf.find(j):
                    continue
                ri, rj = records[i], records[j]
                if ri.npi and rj.npi and ri.npi != rj.npi:
                    continue  # different known NPIs => different providers
                if pair_score(ri, rj) >= threshold:
                    uf.union(i, j)

    groups: dict[int, list[ProviderRecord]] = {}
    for i, r in enumerate(records):
        groups.setdefault(uf.find(i), []).append(r)
    return list(groups.values())
