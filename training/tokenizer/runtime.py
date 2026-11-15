"""Runtime wrapper around the trained ``tokenizers`` artifact.

The wrapper is the only supported way to encode user text. It enforces three invariants that the
raw ``tokenizers`` object does not:

* every string is normalised (:func:`normalise`) and emoji-canonicalised before encoding;
* control tokens are never accepted from user text, so a user cannot inject ``<FIX>`` or
  ``<TONE:NAUGHTY>`` by typing it;
* every produced id is inside the frozen 16,384-id vocabulary.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from tokenizers import Tokenizer

from .emoji import canonicalise_emoji, emoji_table
from .normalise import normalise
from .spec import (
    CONTROL_TOKENS,
    EMOJI_COUNT,
    EMOJI_FIRST_ID,
    MERGE_COUNT,
    MERGE_FIRST_ID,
    VOCAB_SIZE,
    used_control_tokens,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ARTIFACT = PROJECT_ROOT / "assets" / "tokenizer" / "zero_grammar_bpe_16384.json"


class TokenizerContractError(RuntimeError):
    """Raised when an artifact or an input violates the frozen tokenizer contract."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _control_token_strings() -> tuple[str, ...]:
    return tuple(token.name for token in CONTROL_TOKENS)


@dataclass(frozen=True)
class Encoding:
    """Minimal encoding view used by tests and callers."""

    ids: list[int]
    tokens: list[str]

    def __len__(self) -> int:
        return len(self.ids)


class ZeroGrammarTokenizer:
    """Canonicalising, contract-checking tokenizer."""

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer
        self._verify_artifact()

    @classmethod
    def load(cls, path: Path | str = DEFAULT_ARTIFACT) -> ZeroGrammarTokenizer:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(
                f"tokenizer artifact missing: {path}; run `python -m training.tokenizer.train`"
            )
        return cls(Tokenizer.from_file(str(path)))

    @property
    def raw(self) -> Tokenizer:
        return self._tokenizer

    def _verify_artifact(self) -> None:
        vocab = self._tokenizer.get_vocab()
        if len(vocab) != VOCAB_SIZE:
            raise TokenizerContractError(f"vocab size {len(vocab)} != {VOCAB_SIZE}")
        for token in CONTROL_TOKENS:
            if vocab.get(token.name) != token.id:
                raise TokenizerContractError(
                    f"control id mismatch for {token.name}: {vocab.get(token.name)} != {token.id}"
                )
        for index, emoji in enumerate(emoji_table()):
            expected = EMOJI_FIRST_ID + index
            if vocab.get(emoji) != expected:
                raise TokenizerContractError(
                    f"emoji id mismatch for {emoji!r}: {vocab.get(emoji)} != {expected}"
                )
        ids = set(vocab.values())
        if ids != set(range(VOCAB_SIZE)):
            missing = sorted(set(range(VOCAB_SIZE)) - ids)[:8]
            raise TokenizerContractError(f"vocabulary is not a partition of 0..16384: {missing}")
        if max(vocab.values()) >= VOCAB_SIZE:
            raise TokenizerContractError("id outside the vocabulary")
        if MERGE_FIRST_ID + MERGE_COUNT != VOCAB_SIZE or EMOJI_COUNT != 120:
            raise TokenizerContractError("range constants are inconsistent")

    def prepare(self, text: str) -> str:
        """Normalise, canonicalise and reject control-token injection."""

        prepared = canonicalise_emoji(normalise(text))
        for control in _control_token_strings():
            if control in prepared:
                raise TokenizerContractError(
                    f"user text contains the reserved control token {control!r}"
                )
        return prepared

    def encode(self, text: str, *, prepared: bool = False) -> Encoding:
        if not prepared:
            text = self.prepare(text)
        encoding = self._tokenizer.encode(text, add_special_tokens=False)
        if encoding.ids and (min(encoding.ids) < 0 or max(encoding.ids) >= VOCAB_SIZE):
            raise TokenizerContractError("encoding produced an id outside the vocabulary")
        return Encoding(ids=list(encoding.ids), tokens=list(encoding.tokens))

    def decode(self, ids: list[int], *, skip_special_tokens: bool = False) -> str:
        if any(token_id < 0 or token_id >= VOCAB_SIZE for token_id in ids):
            raise TokenizerContractError("cannot decode an id outside the vocabulary")
        return self._tokenizer.decode(ids, skip_special_tokens=skip_special_tokens)

    def round_trip(self, text: str) -> tuple[str, bool]:
        prepared = self.prepare(text)
        decoded = self.decode(self.encode(prepared, prepared=True).ids)
        return decoded, decoded == prepared

    def token_id(self, token: str) -> int | None:
        return self._tokenizer.token_to_id(token)


def artifact_manifest(path: Path | str = DEFAULT_ARTIFACT) -> dict[str, object]:
    """Describe the artifact for the model/data manifest."""

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    tokenizer = ZeroGrammarTokenizer.load(path)
    return {
        "artifact": path.relative_to(PROJECT_ROOT).as_posix(),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "vocab_size": len(tokenizer.raw.get_vocab()),
        "control_tokens": len(CONTROL_TOKENS),
        "control_slots_used": len(used_control_tokens()),
        "emoji_tokens": len(emoji_table()),
        "byte_tokens": 256,
        "bpe_merges": MERGE_COUNT - 256,
        "normalisation": "NFC + quote/dash/ellipsis/whitespace canonicalisation",
        "emoji_canonicalisation": "strip VS16, fold skin tones, resolve ZWJ to table entry",
        "contract": "docs/ONNX_CONTRACT.md §1",
    }


def write_manifest(path: Path | str, artifact: Path | str = DEFAULT_ARTIFACT) -> dict[str, object]:
    manifest = artifact_manifest(artifact)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
