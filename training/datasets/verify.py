"""Recompute every dataset hash in ``data/manifest.json``.

Run locally after a build; generated rows are not committed, so this is a build-machine check, not
a CI test. Writes ``audit/metrics/P1_data_manifest_verification.json``.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST = PROJECT_ROOT / "data" / "manifest.json"
REPORT = PROJECT_ROOT / "audit" / "metrics" / "P1_data_manifest_verification.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify() -> dict[str, object]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    results = []
    for dataset in manifest["datasets"]:
        path = PROJECT_ROOT / dataset["path"]
        actual = _sha256(path) if path.exists() else None
        card = PROJECT_ROOT / "data" / "cards" / f"{dataset['name']}.md"
        results.append(
            {
                "name": dataset["name"],
                "rows": dataset["rows"],
                "expected_sha256": dataset["sha256"],
                "actual_sha256": actual,
                "bytes_match": path.exists() and path.stat().st_size == dataset["bytes"],
                "rows_match": path.exists()
                and sum(1 for _ in path.open(encoding="utf-8")) == dataset["rows"],
                "card_exists": card.exists(),
                "card_sha256_match": card.exists() and _sha256(card) == dataset["card_sha256"],
            }
        )
    report = {
        "schema": "zero_grammar.data_manifest_verification/1",
        "manifest": "data/manifest.json",
        "datasets": len(results),
        "pass": all(
            item["expected_sha256"] == item["actual_sha256"]
            and item["bytes_match"]
            and item["rows_match"]
            and item["card_exists"]
            and item["card_sha256_match"]
            for item in results
        ),
        "results": results,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":  # pragma: no cover
    result = verify()
    print(json.dumps({k: v for k, v in result.items() if k != "results"}, indent=2))
    raise SystemExit(0 if result["pass"] else 1)
