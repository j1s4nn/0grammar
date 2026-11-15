"""Write dataset cards, split manifests and the top-level data manifest."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA = PROJECT_ROOT / "data"
CARDS = DATA / "cards"
SPLITS = DATA / "splits"

CARD_TEXT = {
    "synthetic_gec": (
        "Reversible rule corruption over public-domain Gutenberg sentences plus one hand-written "
        "pair per taxonomy category. The shipping mixture uses only generated data; real learner "
        "corpora are evaluation-only for licence reasons."
    ),
    "vibe": (
        "Eight register rewrites produced by deterministic style transforms (contraction or "
        "expansion, register opener, emoji policy). V0 synthetic data: a generated paraphrase "
        "model replaces it after the P6 quality gate."
    ),
    "tone": (
        "20 status tones x 4,000 deterministic rewrites, conditioned on the structured style "
        "profile in `assets/tones/catalog.json`. Invariance is checked with entity, number and "
        "negation equality; the distilled entailment head lands in P2."
    ),
    "emoji": (
        "Balanced appropriate/inappropriate emoji placements over held-in sentences, restricted "
        "to the 120-entry canonical table. Half the rows are deliberately wrong placements."
    ),
    "learn": (
        "LEARN targets are taxonomy tips of at most 15 words, anchored to the category of each GEC "
        "row, plus 400 slang explanation rows (meaning and register)."
    ),
    "tone_eval": (
        "Held-out 100 per tone, generated from a different seed than the training pairs and never "
        "trained on. The NLI score and automated rubric are recorded; human sign-off is a separate "
        "release gate."
    ),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write(result: dict[str, object]) -> dict[str, object]:
    CARDS.mkdir(parents=True, exist_ok=True)
    SPLITS.mkdir(parents=True, exist_ok=True)
    datasets = []
    for name, record in result.items():
        card_path = CARDS / f"{name}.md"
        contamination_rate = record["contamination"]["flagged_rate"]
        card = f"""# {name} dataset card

Generated: {date.today().isoformat()}
Seed: {record["seed"]}
Rows: {record["rows"]:,}
Splits: train {record["splits"]["train"]:,} / dev {record["splits"]["dev"]:,} / test {record["splits"]["test"]:,}
Licence: generated data, project licence (free, non-commercial distribution)

## Method

{CARD_TEXT[name]}

## Filters

- Deduplication: {record["dedup"]["strategy"]}; removed {record["dedup"]["removed"]:,} rows.
- Contamination: 13-word overlap against the 15 % held-out Gutenberg books; flagged
  {record["contamination"]["flagged_rows"]:,} rows ({contamination_rate:.4%}), removed.
- Every row is deterministic from the corpus, seed and builder version in `data/manifest.json`.

## Limitations

- This is a P1 feasibility build, not the final training mixture. Sizes are recorded in the
  manifest; the final mixture is generated in P3 with the same builders at full scale.
- Vibe and tone rows are rule-based style transforms, not model paraphrases. They are useful for
  pipeline validation and as a control set, and must not be treated as the P6 quality gate.
- The entailment filter is an invariance proxy (entities, numbers, negation, length). The distilled
  entailment head is trained in P2 and re-filters this data before training.
- Real learner corpora are used for evaluation only where their licence forbids redistribution;
  see `docs/DATA.md`.
"""
        card_path.write_text(card, encoding="utf-8")
        split_path = SPLITS / f"{name}.json"
        split_path.write_text(
            json.dumps(
                {
                    "dataset": name,
                    "seed": record["seed"],
                    "rule": "blake2b-64(id) mod 1000: <900 train, <950 dev, else test",
                    "counts": record["splits"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        record["card_sha256"] = _sha256(card_path)
        record["split_manifest"] = split_path.relative_to(PROJECT_ROOT).as_posix()
        datasets.append(record)

    manifest = {
        "schema": "zero_grammar.data_manifest/1",
        "generated": date.today().isoformat(),
        "seed": 20261115,
        "dataset_count": len(datasets),
        "datasets": datasets,
        "corpus": {
            "source": "Project Gutenberg, public domain in the United States",
            "hash_record": "data/raw/gutenberg_manifest.json",
        },
        "registries": {
            "error_taxonomy": "data/registry/error_taxonomy.json",
            "taxonomy_coverage": "data/registry/taxonomy_coverage.json",
            "corpus_register": "assets/data/corpus_register.json",
        },
        "tokenizer": "assets/tokenizer/manifest.json",
        "tones": "assets/tones/catalog.json",
        "slang": "assets/lexicon/slang.json",
        "note": "Raw and derived rows live outside git; this manifest and the cards are versioned.",
    }
    target = DATA / "manifest.json"
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
