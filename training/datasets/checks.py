"""Deduplication (MinHash) and 13-gram contamination checks."""

from __future__ import annotations

import random
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .text import book_split, sentences, stable_int

MERSENNE = (1 << 61) - 1


@dataclass
class DedupReport:
    input_rows: int
    kept_rows: int
    removed: int
    groups: int
    strategy: str


def _shingles(text: str, size: int = 5) -> set[int]:
    tokens = text.lower().split()
    if len(tokens) < size:
        return {stable_int(" ".join(tokens))} if tokens else set()
    return {
        stable_int(" ".join(tokens[index : index + size]))
        for index in range(len(tokens) - size + 1)
    }


class MinHasher:
    """Small deterministic MinHash with banded LSH."""

    def __init__(self, hashes: int = 32, seed: int = 20261115) -> None:
        rng = random.Random(seed)
        self._coefficients = [
            (rng.randrange(1, MERSENNE - 1), rng.randrange(0, MERSENNE - 1)) for _ in range(hashes)
        ]

    def signature(self, text: str) -> tuple[int, ...]:
        shingles = _shingles(text)
        if not shingles:
            return tuple([0] * len(self._coefficients))
        return tuple(
            min(((a * value + b) % MERSENNE) for value in shingles) for a, b in self._coefficients
        )


def deduplicate(
    rows: Sequence[dict[str, object]],
    *,
    text_field: str = "output",
    group_field: str | None = None,
    bands: int = 8,
) -> tuple[list[dict[str, object]], DedupReport]:
    """Drop near-duplicates (Jaccard ~0.7+) within each group."""

    hasher = MinHasher()
    rows_per_band = max(1, 32 // bands)
    buckets: dict[tuple[object, int, int], int] = {}
    kept: list[dict[str, object]] = []
    groups: set[object] = set()
    for index, row in enumerate(rows):
        text = str(row.get(text_field, ""))
        group = row.get(group_field) if group_field else None
        groups.add(group)
        signature = hasher.signature(text)
        duplicate = False
        for band in range(bands):
            start = band * rows_per_band
            key = (
                group,
                band,
                stable_int(
                    ",".join(str(value) for value in signature[start : start + rows_per_band])
                ),
            )
            if key in buckets:
                duplicate = True
                break
        if duplicate:
            continue
        for band in range(bands):
            start = band * rows_per_band
            key = (
                group,
                band,
                stable_int(
                    ",".join(str(value) for value in signature[start : start + rows_per_band])
                ),
            )
            buckets.setdefault(key, index)
        kept.append(row)
    return kept, DedupReport(
        input_rows=len(rows),
        kept_rows=len(kept),
        removed=len(rows) - len(kept),
        groups=len(groups),
        strategy=f"minhash-32, {bands} bands, 5-word shingles, grouped by {group_field or 'none'}",
    )


def _grams(text: str, size: int = 13) -> Iterable[int]:
    tokens = text.lower().split()
    for index in range(max(0, len(tokens) - size + 1)):
        yield stable_int(" ".join(tokens[index : index + size]))


def eval_gram_set(limit_sentences: int = 100_000) -> set[int]:
    """13-grams from the held-out books, hashed to 64-bit integers."""

    _train, evaluation = book_split()
    grams: set[int] = set()
    for index, sentence in enumerate(sentences(evaluation)):
        if index >= limit_sentences:
            break
        grams.update(_grams(sentence))
    return grams


def contamination(
    rows: Sequence[dict[str, object]],
    grams: set[int],
    *,
    text_fields: tuple[str, ...] = ("input", "output"),
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Remove rows sharing a 13-gram with the held-out set; report the rate."""

    kept: list[dict[str, object]] = []
    flagged: list[int] = []
    for index, row in enumerate(rows):
        hit = False
        for field in text_fields:
            for gram in _grams(str(row.get(field, ""))):
                if gram in grams:
                    hit = True
                    break
            if hit:
                break
        if hit:
            flagged.append(index)
        else:
            kept.append(row)
    report = {
        "checked_rows": len(rows),
        "flagged_rows": len(flagged),
        "flagged_rate": round(len(flagged) / max(1, len(rows)), 6),
        "eval_grams": len(grams),
        "rule": "13-word overlap against 15 % held-out Gutenberg books",
        "sample_flagged": flagged[:20],
    }
    return kept, report
