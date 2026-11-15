from __future__ import annotations

import json
import re
from pathlib import Path

from training.tokenizer.emoji import emoji_table, load_table
from training.tokenizer.spec import (
    CONTROL_SLOT_COUNT,
    CONTROL_TOKENS,
    EMOJI_COUNT,
    MERGE_COUNT,
    VOCAB_SIZE,
    control_id,
    validate,
)

ROOT = Path(__file__).resolve().parents[2]


def test_table_is_valid() -> None:
    validate()
    assert len(CONTROL_TOKENS) == CONTROL_SLOT_COUNT == 128
    assert [token.id for token in CONTROL_TOKENS] == list(range(128))
    assert len({token.name for token in CONTROL_TOKENS}) == 128
    assert CONTROL_SLOT_COUNT + EMOJI_COUNT + MERGE_COUNT == VOCAB_SIZE == 16_384


def test_python_table_matches_rust_frozen_table() -> None:
    source = (ROOT / "crates" / "zero_grammar_core" / "src" / "spec.rs").read_text(encoding="utf-8")
    rust = re.findall(r'ct\("([^"]+)",\s*(\d+)\)', source)
    assert len(rust) == 128
    for (name, token_id), token in zip(rust, CONTROL_TOKENS, strict=True):
        assert (name, int(token_id)) == (token.name, token.id)


def test_twenty_tones_and_eight_vibes() -> None:
    tones = [token for token in CONTROL_TOKENS if token.name.startswith("<TONE:")]
    vibes = [token for token in CONTROL_TOKENS if token.name.startswith("<VIBE:")]
    assert len(tones) == 20
    assert len(vibes) == 8
    assert control_id("<TONE:NAUGHTY>") == 43
    assert control_id("<VIBE:ISLAMIC>") == 14


def test_emoji_table_is_120_unique_canonical_entries() -> None:
    table = load_table()
    assert len(table) == 120
    assert len(emoji_table()) == 120
    assert all("\ufe0f" not in emoji for emoji in table)
    for index, _emoji in enumerate(emoji_table()):
        assert 128 + index < 248


def test_tone_catalog_matches_control_tokens() -> None:
    catalog = json.loads((ROOT / "assets" / "tones" / "catalog.json").read_text(encoding="utf-8"))
    assert catalog["count"] == 20
    assert len(catalog["tones"]) == 20
    seen = set()
    for tone in catalog["tones"]:
        assert tone["control_id"] == control_id(tone["control"])
        assert tone["key"] not in seen
        seen.add(tone["key"])
        style = tone["style"]
        assert 1 <= style["brevity"] <= 5
        assert style["emoji"] in {"none", "low", "yes"}
        assert style["caps"] in {"normal", "lower"}


def test_lexicons_are_present_and_sized() -> None:
    spelling = (
        (ROOT / "assets" / "lexicon" / "spelling_60k.txt").read_text(encoding="utf-8").split()
    )
    assert len(spelling) == 60_000
    assert len(set(spelling)) == 60_000

    forms = json.loads(
        (ROOT / "assets" / "lexicon" / "full_forms.json").read_text(encoding="utf-8")
    )
    assert forms["count"] >= 300
    assert len({entry["source"] for entry in forms["entries"]}) == forms["count"]

    slang = json.loads((ROOT / "assets" / "lexicon" / "slang.json").read_text(encoding="utf-8"))
    assert slang["count"] == 400
    for entry in slang["entries"]:
        assert entry["offensiveness"] in (0, 1, 2, 3)
        assert entry["status"] in {"current", "dated", "retired"}
        assert len(entry["learn_explanation"].split()) <= 15


def test_registers_are_classified() -> None:
    register = json.loads(
        (ROOT / "assets" / "data" / "corpus_register.json").read_text(encoding="utf-8")
    )
    assert len(register["entries"]) >= 25
    for entry in register["entries"]:
        assert entry["verdict"] in register["verdicts"]
        assert entry["licence"]
        assert entry["source_url"]


def test_taxonomy_and_gazetteer() -> None:
    taxonomy = json.loads(
        (ROOT / "data" / "registry" / "error_taxonomy.json").read_text(encoding="utf-8")
    )
    assert taxonomy["count"] == 40
    assert len({category["id"] for category in taxonomy["categories"]}) == 40
    coverage = json.loads(
        (ROOT / "data" / "registry" / "taxonomy_coverage.json").read_text(encoding="utf-8")
    )
    assert len(coverage["matrix"]) == 40
    assert coverage["synthetic_gaps"] == []
    meta = json.loads(
        (ROOT / "assets" / "lexicon" / "gazetteer.meta.json").read_text(encoding="utf-8")
    )
    assert meta["counts"]["surnames"] > 80_000
    assert meta["counts"]["places"] == 30_000
