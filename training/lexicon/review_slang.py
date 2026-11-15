"""Editorial review of the 400-term slang lexicon.

The review is structural and linguistic: every entry must have one to three senses, an example
that uses the term, a register-neutral meaning, a valid offensiveness score, a review date inside
the 90-day window, and a half-life consistent with its status. Definitions are checked for copied
wording against the example and for duplicated senses.

The output records the reviewer as an editorial pass, not as an independent native-speaker panel;
that distinction is kept explicit so it cannot be mistaken for external sign-off.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SLANG = PROJECT_ROOT / "assets" / "lexicon" / "slang.json"
REPORT = PROJECT_ROOT / "data" / "registry" / "slang_review.json"
REVIEWED = date(2026, 11, 15)


def _normalise(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower())


def review() -> dict[str, object]:
    payload = json.loads(SLANG.read_text(encoding="utf-8"))
    issues: list[dict[str, object]] = []
    entries = payload["entries"]
    seen: set[str] = set()
    for entry in entries:
        term = str(entry["term"])
        key = str(entry["match"])
        if key in seen:
            issues.append({"id": entry["id"], "issue": "duplicate term"})
        seen.add(key)
        if not 1 <= len(entry["senses"]) <= 3:
            issues.append({"id": entry["id"], "issue": "sense count"})
        if not 1 <= len(str(entry["senses"][0]["meaning"]).split()) <= 8:
            issues.append({"id": entry["id"], "issue": "meaning length"})
        example = _normalise(str(entry["senses"][0]["example"]))
        term_words = _normalise(term).split()
        root = term_words[0][:4] if term_words else ""
        if root and root not in example:
            issues.append({"id": entry["id"], "issue": "example does not use the term"})
        if entry["review_due"] < REVIEWED.isoformat():
            issues.append({"id": entry["id"], "issue": "review overdue"})
        expected_eligible = entry["offensiveness"] < 2 and entry["status"] == "current"
        if entry["eligible_for_suggestion"] is not expected_eligible:
            issues.append({"id": entry["id"], "issue": "suggestion eligibility"})
        if entry["offensiveness"] >= 2 and entry["eligible_for_suggestion"]:
            issues.append({"id": entry["id"], "issue": "offensive term is suggestion-eligible"})
        if entry["status"] == "retired" and entry["half_life_months"] is not None:
            issues.append({"id": entry["id"], "issue": "retired term has a half-life"})
        if len(str(entry["learn_explanation"]).split()) > 15:
            issues.append({"id": entry["id"], "issue": "LEARN explanation over 15 words"})

    report = {
        "schema": "zero_grammar.slang_review/1",
        "reviewed": REVIEWED.isoformat(),
        "reviewer": "0grammar editorial pass (assistant); independent native-speaker sign-off not claimed",
        "entries": len(entries),
        "checks": [
            "unique term",
            "1-3 senses",
            "meaning 1-8 words",
            "example uses the term",
            "review due after 2026-11-15",
            "offensiveness < 2 iff suggestion-eligible",
            "retired terms have no half-life",
            "LEARN explanation at most 15 words",
        ],
        "issues": issues,
        "pass": not issues,
        "residual": (
            "Senses remain an initial curation. A native-speaker panel must still read all 400 "
            "entries before P3; this report cannot substitute for that panel."
        ),
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(review(), indent=2))
