"""Build the closed 400-term Gen Z slang lexicon from the curated TSV.

Each entry carries senses, an offensiveness score, region, first-seen date, review dates and a
half-life. Offensiveness >= 2 is never eligible for suggestion; it may only be explained by LEARN.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE = PROJECT_ROOT / "assets" / "lexicon" / "slang.tsv"
TARGET = PROJECT_ROOT / "assets" / "lexicon" / "slang.json"
REVIEWED = date(2026, 11, 15)
NEXT_REVIEW = REVIEWED + timedelta(days=90)
MAX_TIP_WORDS = 15

HALF_LIFE = {"current": 24, "dated": 36, "retired": None}


class SlangError(ValueError):
    """Raised when the curated slang table is malformed."""


def _tip(term: str, meaning: str, status: str) -> str:
    register = {"current": "very informal", "dated": "dated slang", "retired": "old slang"}[status]
    text = f"{term}: {meaning}. {register.capitalize()}."
    words = text.split()
    if len(words) > MAX_TIP_WORDS:
        text = " ".join(words[: MAX_TIP_WORDS - 1]) + "."
    return text


def build() -> dict[str, object]:
    entries: list[dict[str, object]] = []
    seen: set[str] = set()
    for number, line in enumerate(SOURCE.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip() or line.startswith("#"):
            continue
        columns = line.split("\t")
        if len(columns) != 7:
            raise SlangError(f"line {number}: expected 7 columns, found {len(columns)}")
        term, meaning, example, offensiveness, region, status, first_seen = columns
        key = term.lower()
        if key in seen:
            raise SlangError(f"duplicate term {term!r}")
        seen.add(key)
        if status not in HALF_LIFE:
            raise SlangError(f"unknown status {status!r} for {term!r}")
        score = int(offensiveness)
        if score not in (0, 1, 2, 3):
            raise SlangError(f"offensiveness out of range for {term!r}")
        if region not in {"us", "uk", "au", "ca", "global"}:
            raise SlangError(f"unknown region {region!r} for {term!r}")
        year = int(first_seen)
        if not 1990 <= year <= REVIEWED.year:
            raise SlangError(f"implausible first_seen {year} for {term!r}")

        entries.append(
            {
                "id": f"S{len(entries) + 1:03d}",
                "term": term,
                "match": key,
                "senses": [{"meaning": meaning, "example": example, "register": "informal"}],
                "offensiveness": score,
                "region": region,
                "status": status,
                "first_seen": f"{year}-01-01",
                "half_life_months": HALF_LIFE[status],
                "reviewed": REVIEWED.isoformat(),
                "review_due": NEXT_REVIEW.isoformat(),
                "eligible_for_suggestion": score < 2 and status == "current",
                "learn_explanation": _tip(term, meaning, status),
            }
        )

    if len(entries) != 400:
        raise SlangError(f"expected 400 terms, found {len(entries)}")

    payload = {
        "schema": "zero_grammar.slang/1",
        "count": len(entries),
        "reviewed": REVIEWED.isoformat(),
        "review_due": NEXT_REVIEW.isoformat(),
        "review_policy": "review every 90 days; dated after 24 months, retired after 36",
        "suggestion_policy": "offensiveness >= 2 is never suggested; current-only for suggestions",
        "entries": entries,
    }
    TARGET.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {
        "schema": "zero_grammar.slang_meta/1",
        "count": len(entries),
        "eligible_for_suggestion": sum(1 for entry in entries if entry["eligible_for_suggestion"]),
        "by_status": {
            status: sum(1 for entry in entries if entry["status"] == status) for status in HALF_LIFE
        },
        "by_offensiveness": {
            str(score): sum(1 for entry in entries if entry["offensiveness"] == score)
            for score in range(4)
        },
        "sha256": hashlib.sha256(TARGET.read_bytes()).hexdigest(),
        "source": "original curation, 2026-11-15",
        "known_gap": "Native-speaker review of every sense is scheduled before P3; see P1 audit.",
    }


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(build(), indent=2))
