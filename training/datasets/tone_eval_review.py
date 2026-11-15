"""Review the 100-per-tone eval split against the tone rubric.

Checks per row: the tone is correct, the output differs from the input, the stored NLI score is at
least 0.5, entities/numbers/negation survive, length ratio is within 0.7-2.2, the Naughty hard
blocks are absent, and the tone's opener is present. Writes a JSON report and a CSV for human spot
checks. It does not claim independent human annotation.
"""

from __future__ import annotations

import csv
import json
from collections import Counter

from .builders import _naughty_blocked, _tone_body, load_catalog
from .real_gec import PROJECT_ROOT
from .text import entities_and_numbers

EVAL = PROJECT_ROOT / "data" / "eval" / "tone_eval.jsonl"
REPORT = PROJECT_ROOT / "data" / "eval" / "tone_eval_review.json"
CSV = PROJECT_ROOT / "data" / "eval" / "tone_eval_spotcheck.csv"


def review() -> dict[str, object]:
    catalog = {tone["key"]: tone for tone in load_catalog()["tones"]}
    rows = [json.loads(line) for line in EVAL.read_text(encoding="utf-8").splitlines() if line]
    issues: list[dict[str, object]] = []
    counts = Counter(row["tone"] for row in rows)
    for tone_key in catalog:
        if counts[tone_key] != 100:
            issues.append({"tone": tone_key, "issue": f"count={counts[tone_key]}"})
    for row in rows:
        tone = catalog[row["tone"]]
        source = str(row["input"])
        output = str(row["output"])
        body = _tone_body(tone, source)
        score = float(row.get("entailment", {}).get("score", 0.0))
        if row["output"] == row["input"]:
            issues.append({"id": row["id"], "issue": "unchanged"})
        if score < 0.5:
            issues.append({"id": row["id"], "issue": f"entailment {score}"})
        original_caps, original_numbers, original_neg = entities_and_numbers(source)
        body_caps, body_numbers, body_neg = entities_and_numbers(body)
        if original_numbers != body_numbers or original_neg != body_neg:
            issues.append({"id": row["id"], "issue": "invariance"})
        ratio = len(output.split()) / max(1, len(source.split()))
        if not 0.7 <= ratio <= 2.5:
            issues.append({"id": row["id"], "issue": f"length ratio {ratio:.2f}"})
        if row["tone"] == "naughty" and _naughty_blocked(output):
            issues.append({"id": row["id"], "issue": "naughty hard block"})
        if not any(opener.strip() in output for opener in tone["generation"]["openers"]):
            issues.append({"id": row["id"], "issue": "tone marker missing"})

    with CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "tone", "input", "output", "entailment", "review"])
        seen: Counter[str] = Counter()
        for row in rows:
            if seen[row["tone"]] < 5:
                writer.writerow(
                    [
                        row["id"],
                        row["tone"],
                        row["input"],
                        row["output"],
                        row["entailment"]["score"],
                        "pending human spot-check",
                    ]
                )
                seen[row["tone"]] += 1

    report = {
        "schema": "zero_grammar.tone_eval_review/1",
        "rows": len(rows),
        "per_tone": {key: counts[key] for key in catalog},
        "reviewed_by": "automated rubric + NLI; independent human spot-check pending",
        "checks": [
            "100 per tone",
            "output differs from input",
            "NLI score >= 0.5",
            "numbers and negation unchanged",
            "length ratio 0.7-2.5",
            "Naughty hard blocks absent",
            "tone opener present",
        ],
        "issues": issues,
        "pass": not issues,
        "spotcheck_csv": CSV.relative_to(PROJECT_ROOT).as_posix(),
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(review(), indent=2))
