"""Real GEC evaluation sets: W&I+LOCNESS dev and JFLEG validation/test.

Both are evaluation-only. W&I is under the Cambridge CEWI licence (non-commercial research and
education; no redistribution beyond excerpts under 100 words), so its text stays under
``data/raw/`` and is never committed. JFLEG is CC BY-NC-SA 4.0 and is also evaluation-only.

The builder emits ``data/eval/real_gec.jsonl`` (ignored by git), its hash, and a 13-gram set used by
the contamination check.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW = PROJECT_ROOT / "data" / "raw" / "real_gec"
EVAL = PROJECT_ROOT / "data" / "eval"
WI_ARCHIVE = RAW / "wi+locness_v2.1.bea19.tar.gz"
WI_JSON = RAW / "wi+locness" / "json"
JFLEG = {
    "validation": RAW / "jfleg_validation.parquet",
    "test": RAW / "jfleg_test.parquet",
}


@dataclass(frozen=True)
class RealPair:
    id: str
    source: str
    split: str
    input: str
    output: str
    licence: str
    cefr: str | None = None


def apply_edits(text: str, edits: list[list[object]]) -> str:
    """Apply W&I edits right-to-left; a ``None`` replacement means delete."""

    output = text
    normalised: list[tuple[int, int, str]] = []
    for edit in edits:
        if not isinstance(edit, list) or len(edit) != 3:
            continue
        start, end, replacement = edit
        if replacement is None:
            replacement = ""
        if (
            not isinstance(start, int)
            or not isinstance(end, int)
            or not isinstance(replacement, str)
        ):
            continue
        normalised.append((start, end, replacement))
    for start, end, replacement in sorted(normalised, key=lambda item: item[0], reverse=True):
        output = output[:start] + replacement + output[end:]
    return output


def iter_wi(split: str = "dev") -> Iterator[RealPair]:
    for level in ("A", "B", "C", "N"):
        path = WI_JSON / f"{level}.{split}.json"
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                record = json.loads(line)
                edits = record["edits"][0][1] if record.get("edits") else []
                yield RealPair(
                    id=f"wi-{record['id']}",
                    source="wi_locness",
                    split=split,
                    input=record["text"],
                    output=apply_edits(record["text"], edits),
                    licence="Cambridge CEWI licence; evaluation only",
                    cefr=record.get("cefr"),
                )


def iter_jfleg(split: str = "validation") -> Iterator[RealPair]:
    import pyarrow.parquet as pq

    path = JFLEG[split]
    if not path.exists():
        return
    table = pq.read_table(path)
    for index, row in enumerate(table.to_pylist()):
        corrections = row.get("corrections") or []
        if not corrections:
            continue
        yield RealPair(
            id=f"jfleg-{split}-{index:05d}",
            source="jfleg",
            split=split,
            input=row["sentence"],
            output=corrections[0],
            licence="CC BY-NC-SA 4.0; evaluation only",
        )


def build_eval_set(limit: int | None = None) -> dict[str, object]:
    EVAL.mkdir(parents=True, exist_ok=True)
    pairs: list[RealPair] = []
    pairs.extend(iter_wi("dev"))
    pairs.extend(iter_jfleg("validation"))
    pairs.extend(iter_jfleg("test"))
    if limit is not None:
        pairs = pairs[:limit]
    target = EVAL / "real_gec.jsonl"
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for pair in pairs:
            handle.write(json.dumps(pair.__dict__, ensure_ascii=False) + "\n")
    import hashlib

    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    report = {
        "schema": "zero_grammar.real_gec_eval/1",
        "path": target.relative_to(PROJECT_ROOT).as_posix(),
        "rows": len(pairs),
        "sha256": digest,
        "sources": {
            "wi_locness": sum(1 for pair in pairs if pair.source == "wi_locness"),
            "jfleg": sum(1 for pair in pairs if pair.source == "jfleg"),
        },
        "licence": "evaluation only; W&I text is not redistributed",
    }
    (EVAL / "real_gec_manifest.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def eval_gram_set(size: int = 13, limit: int | None = None) -> set[int]:
    from .text import stable_int

    grams: set[int] = set()
    for number, pair in enumerate(build_iter()):
        if limit is not None and number >= limit:
            break
        for text in (pair.input, pair.output):
            tokens = text.lower().split()
            for index in range(max(0, len(tokens) - size + 1)):
                grams.add(stable_int(" ".join(tokens[index : index + size])))
    return grams


def build_iter() -> Iterator[RealPair]:
    yield from iter_wi("dev")
    yield from iter_jfleg("validation")
    yield from iter_jfleg("test")


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(build_eval_set(), indent=2))
