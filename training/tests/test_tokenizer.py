from __future__ import annotations

import json
from pathlib import Path

import pytest
from training.tokenizer.emoji import canonicalise_emoji, emoji_id
from training.tokenizer.normalise import normalise
from training.tokenizer.runtime import (
    DEFAULT_ARTIFACT,
    TokenizerContractError,
    ZeroGrammarTokenizer,
)

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def tokenizer() -> ZeroGrammarTokenizer:
    return ZeroGrammarTokenizer.load(DEFAULT_ARTIFACT)


def test_artifact_matches_manifest() -> None:
    manifest = json.loads(
        (ROOT / "assets" / "tokenizer" / "manifest.json").read_text(encoding="utf-8")
    )
    via_manifest = ZeroGrammarTokenizer.load(ROOT / manifest["artifact"])
    assert via_manifest.raw.get_vocab_size() == manifest["vocab_size"] == 16_384
    assert manifest["bpe_merges"] == 15_880
    assert manifest["control_tokens"] == 128
    assert manifest["emoji_tokens"] == 120


def test_round_trip_unicode_and_emoji(tokenizer: ZeroGrammarTokenizer) -> None:
    cases = [
        "The quick brown fox jumps over the lazy dog.",
        "“Where are we going?” she asked — quietly…",
        "Café naïve résumé coöperate.",
        "مرحبا بالعالم",
        "日本語のテスト",
        "e\u0301 is é",
        "😀👍🏽❤️👨‍👩‍👧🇺🇸",
        "Inline `code  with   spaces` is protected.",
    ]
    for case in cases:
        prepared = tokenizer.prepare(case)
        decoded = tokenizer.decode(tokenizer.encode(prepared, prepared=True).ids)
        assert decoded == prepared


def test_every_emoji_has_its_contract_id(tokenizer: ZeroGrammarTokenizer) -> None:
    for emoji in ("😀", "👍", "❤", "🔥", "🇺🇸", "👨‍👩‍👧", "🏳‍🌈"):
        assert tokenizer.token_id(emoji) == emoji_id(emoji)


def test_vs16_skin_tone_and_zwj_fold() -> None:
    assert canonicalise_emoji("❤️") == "❤"
    assert canonicalise_emoji("👍🏽") == "👍"
    assert canonicalise_emoji("👨🏿‍💻") == "👨‍💻"
    assert canonicalise_emoji("🏳️‍🌈") == "🏳‍🌈"
    assert canonicalise_emoji("unknown 🦄") == "unknown 🦄"


def test_normalisation_policy() -> None:
    assert normalise("  a  b\t c\n") == "a b c"
    assert normalise("“x” ‘y’") == "\"x\" 'y'"
    assert normalise("one—two–three") == "one-two-three"
    assert normalise("wait…") == "wait..."
    assert normalise("e\u0301") == "é"
    assert normalise("https://a.example/x  y") == "https://a.example/x y"


def test_control_tokens_cannot_be_injected(tokenizer: ZeroGrammarTokenizer) -> None:
    for injection in ("<FIX>", "<pad>", "<TONE:NAUGHTY>", "<reserved:44>"):
        with pytest.raises(TokenizerContractError):
            tokenizer.encode(f"please {injection} this")


def test_ids_stay_in_range(tokenizer: ZeroGrammarTokenizer) -> None:
    encoding = tokenizer.encode("word " * 10_000)
    assert encoding.ids
    assert min(encoding.ids) >= 0
    assert max(encoding.ids) < 16_384
