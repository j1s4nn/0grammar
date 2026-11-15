"""Write the taxonomy and coverage-matrix artifacts.

The matrix is explicit data, not a claim in prose. ``synthetic_rules`` and ``llm_gec`` are the only
generated sources that may enter the shipping mixture; the real corpora are research-licensed and
are used for evaluation or for training only where the register allows it.
"""

from __future__ import annotations

import json
from pathlib import Path

from .corruption import RULE_CATEGORIES
from .taxonomy import CATEGORIES, FAMILIES, as_dicts

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT = PROJECT_ROOT / "data" / "registry"

ALL = [category.id for category in CATEGORIES]

FULL: dict[str, list[str]] = {
    "wi_locness": ALL,
    "fce": ALL,
    "nucle": ALL,
    "lang8": [
        "E01",
        "E02",
        "E03",
        "E04",
        "E06",
        "E08",
        "E09",
        "E10",
        "E11",
        "E12",
        "E13",
        "E14",
        "E15",
        "E16",
        "E17",
        "E18",
        "E19",
        "E20",
        "E21",
        "E22",
        "E23",
        "E24",
        "E26",
        "E27",
        "E30",
        "E32",
        "E33",
        "E34",
        "E35",
        "E37",
        "E38",
        "E39",
        "E40",
    ],
    "conll2014": [
        "E01",
        "E02",
        "E03",
        "E04",
        "E06",
        "E08",
        "E09",
        "E10",
        "E11",
        "E12",
        "E13",
        "E14",
        "E15",
        "E16",
        "E17",
        "E18",
        "E19",
        "E20",
        "E21",
        "E22",
        "E23",
        "E24",
        "E25",
        "E26",
        "E27",
        "E28",
        "E31",
        "E32",
        "E34",
        "E35",
        "E36",
        "E37",
        "E38",
        "E39",
        "E40",
    ],
    "bea_dev": ALL,
    "jfleg": [
        "E01",
        "E02",
        "E03",
        "E04",
        "E07",
        "E08",
        "E09",
        "E10",
        "E11",
        "E13",
        "E14",
        "E15",
        "E16",
        "E17",
        "E18",
        "E19",
        "E20",
        "E21",
        "E22",
        "E23",
        "E25",
        "E26",
        "E27",
        "E28",
        "E29",
        "E30",
        "E31",
        "E33",
        "E34",
        "E35",
        "E36",
        "E39",
        "E40",
    ],
    "synthetic_rules": list(RULE_CATEGORIES),
    "llm_gec": ALL,
}

PARTIAL: dict[str, list[str]] = {
    "wi_locness": ["E05", "E07", "E13", "E29", "E31", "E36"],
    "fce": ["E05", "E07", "E29", "E31", "E36"],
    "nucle": ["E05", "E07", "E29", "E36"],
    "lang8": ["E05", "E07", "E25", "E28", "E29", "E31", "E36"],
    "conll2014": ["E05", "E07"],
    "bea_dev": [],
    "jfleg": ["E05", "E06", "E12", "E24", "E29", "E32", "E37", "E38"],
    "synthetic_rules": [c.id for c in CATEGORIES if c.id not in RULE_CATEGORIES],
    "llm_gec": ["E28", "E29", "E31"],
}

LICENCE_KEY = {
    "wi_locness": "Cambridge CEWI licence, evaluation only",
    "fce": "Cambridge research terms",
    "nucle": "NUS research terms",
    "lang8": "Lang-8 research terms",
    "conll2014": "eval only",
    "bea_dev": "eval only",
    "jfleg": "CC BY-NC-SA 4.0, eval only",
    "synthetic_rules": "generated, project licence",
    "llm_gec": "generated, project licence",
}

USE = {
    "wi_locness": "evaluation only; no redistribution",
    "fce": "eval only; raw text is never redistributed",
    "nucle": "eval only; raw text is never redistributed",
    "lang8": "eval only; noisy, no redistribution",
    "conll2014": "eval only; sealed test set, never trained on",
    "bea_dev": "eval only",
    "jfleg": "eval only",
    "synthetic_rules": "shipping mixture",
    "llm_gec": "shipping mixture after P6 quality gate",
}


def build() -> dict[str, object]:
    OUT.mkdir(parents=True, exist_ok=True)
    taxonomy = {
        "schema": "zero_grammar.error_taxonomy/1",
        "count": len(CATEGORIES),
        "families": list(FAMILIES),
        "categories": as_dicts(),
    }
    (OUT / "error_taxonomy.json").write_text(
        json.dumps(taxonomy, indent=2) + "\n", encoding="utf-8"
    )

    sources = sorted(set(FULL) | set(PARTIAL))
    rows: list[dict[str, object]] = []
    for category in CATEGORIES:
        row: dict[str, object] = {"id": category.id, "key": category.key, "family": category.family}
        for source in sources:
            if category.id in FULL.get(source, []):
                row[source] = "full"
            elif category.id in PARTIAL.get(source, []):
                row[source] = "partial"
            else:
                row[source] = "absent"
        rows.append(row)

    synthetic_full = set(FULL["synthetic_rules"])
    synthetic_partial = set(PARTIAL["synthetic_rules"])
    gaps = [
        category.id
        for category in CATEGORIES
        if category.id not in synthetic_full and category.id not in synthetic_partial
    ]
    coverage = {
        "schema": "zero_grammar.taxonomy_coverage/1",
        "sources": [
            {
                "key": source,
                "licence_key": LICENCE_KEY[source],
                "use": USE[source],
                "full": sorted(FULL.get(source, [])),
                "partial": sorted(PARTIAL.get(source, [])),
            }
            for source in sources
        ],
        "matrix": rows,
        "synthetic_gaps": gaps,
        "gate_note": (
            "Synthetic rules are the primary shipping source. A category with no synthetic "
            "coverage must be either added to the generator or covered by the P6 LLM set; it is "
            "not silently declared done."
        ),
    }
    (OUT / "taxonomy_coverage.json").write_text(
        json.dumps(coverage, indent=2) + "\n", encoding="utf-8"
    )
    return {"taxonomy": taxonomy["count"], "sources": len(sources), "synthetic_gaps": gaps}


def markdown_table() -> str:
    sources = sorted(set(FULL) | set(PARTIAL))
    header = "| id | category | family | " + " | ".join(sources) + " |"
    rule = "|---|---|---|" + "---|" * len(sources)
    lines = [header, rule]
    for category in CATEGORIES:
        cells = []
        for source in sources:
            if category.id in FULL.get(source, []):
                cells.append("full")
            elif category.id in PARTIAL.get(source, []):
                cells.append("part")
            else:
                cells.append("—")
        lines.append(
            f"| {category.id} | {category.label} | {category.family} | " + " | ".join(cells) + " |"
        )
    return "\n".join(lines)


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(build(), indent=2))
