"""Separate contamination reports for the Gutenberg and real-GEC eval sets."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path

from .checks import contamination, eval_gram_set
from .real_gec import eval_gram_set as real_gec_grams

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC = PROJECT_ROOT / "data" / "synthetic"
EVAL = PROJECT_ROOT / "data" / "eval"
REPORT = PROJECT_ROOT / "audit" / "metrics" / "P1_contamination_external.json"


def _rows(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def run() -> dict[str, object]:
    gutenberg = eval_gram_set()
    real = real_gec_grams()
    report: dict[str, object] = {
        "schema": "zero_grammar.contamination_external/1",
        "eval_sets": {
            "gutenberg_held_out": len(gutenberg),
            "real_gec_wi_jfleg": len(real),
        },
        "datasets": {},
    }
    for path in sorted(SYNTHETIC.glob("*.jsonl")):
        rows = _rows(path)
        _kept_g, g_report = contamination(rows, gutenberg)
        _kept_r, r_report = contamination(rows, real)
        report["datasets"][path.stem] = {
            "rows": len(rows),
            "gutenberg": g_report,
            "real_gec": r_report,
        }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: Iterable[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__).parse_args(
        list(argv) if argv is not None else None
    )
    report = run()
    print(
        json.dumps(
            {
                name: {
                    "gutenberg_flagged": record["gutenberg"]["flagged_rows"],
                    "real_gec_flagged": record["real_gec"]["flagged_rows"],
                }
                for name, record in report["datasets"].items()
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
