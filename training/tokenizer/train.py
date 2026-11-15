"""Train the frozen 16,384-id byte-level BPE tokenizer.

The trainer produces the 16,136-token byte-level model (256 byte tokens + 15,880 merges), then
remaps it so the frozen 128 control ids and 120 emoji ids occupy their contract positions.

Usage::

    python -m training.datasets.sources download
    python -m training.tokenizer.train --out assets/tokenizer/zero_grammar_bpe_16384.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections.abc import Iterable, Iterator
from pathlib import Path

from tokenizers import Tokenizer, decoders, pre_tokenizers, trainers
from tokenizers.models import BPE

from ..datasets.sources import PROJECT_ROOT, corpus_stats, iter_corpus_lines
from .emoji import canonicalise_emoji, emoji_table
from .normalise import normalise
from .runtime import ZeroGrammarTokenizer, sha256_file
from .spec import (
    CONTROL_SLOT_COUNT,
    CONTROL_TOKENS,
    EMOJI_COUNT,
    MERGE_COUNT,
    VOCAB_SIZE,
)

DEFAULT_OUT = PROJECT_ROOT / "assets" / "tokenizer" / "zero_grammar_bpe_16384.json"
DEFAULT_METRICS = PROJECT_ROOT / "audit" / "metrics" / "P1_tokenizer_training.json"


class TrainingError(RuntimeError):
    """Raised when the trainer cannot satisfy the frozen contract."""


def iter_training_text(limit_lines: int | None = None) -> Iterator[str]:
    """Canonicalised corpus lines, streamed so peak memory stays bounded."""

    for index, line in enumerate(iter_corpus_lines()):
        if limit_lines is not None and index >= limit_lines:
            return
        prepared = canonicalise_emoji(normalise(line))
        if len(prepared) >= 8:
            yield prepared


def _read_trained_model(tokenizer: Tokenizer) -> tuple[dict[str, int], list[tuple[str, str]]]:
    payload = json.loads(tokenizer.to_str())
    model = payload["model"]
    vocab: dict[str, int] = dict(model["vocab"])
    merges = [tuple(pair) for pair in model["merges"]]
    return vocab, merges


def build_tokenizer(
    vocab_size: int,
    texts: Iterable[str],
    *,
    min_frequency: int = 2,
    show_progress: bool = False,
) -> Tokenizer:
    """Train the byte-level model and remap it into the frozen id layout.

    ``vocab_size`` is the total including the 128 control ids and 120 emoji ids. The shipped
    artifact uses :data:`VOCAB_SIZE`; the ablation harness may request 12,288 or 24,576.
    """

    byte_side = vocab_size - CONTROL_SLOT_COUNT - EMOJI_COUNT
    if byte_side <= 256:
        raise TrainingError("vocabulary is too small for the 256-byte alphabet")
    base = Tokenizer(BPE())
    base.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    base.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=byte_side,
        min_frequency=min_frequency,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        special_tokens=[],
        show_progress=show_progress,
        max_token_length=64,
    )
    base.train_from_iterator(texts, trainer)
    base_vocab, merges = _read_trained_model(base)

    if len(base_vocab) != byte_side:
        raise TrainingError(
            f"trained model has {len(base_vocab)} byte-level tokens, expected {byte_side}; "
            "the corpus is too small or too repetitive"
        )
    if len(merges) != byte_side - 256:
        raise TrainingError(f"trained model has {len(merges)} merges, expected {byte_side - 256}")

    controls = [token.name for token in CONTROL_TOKENS]
    emoji = list(emoji_table())
    forbidden = set(controls) | set(emoji)

    remapped: dict[str, int] = {}
    for index, token in enumerate(controls):
        remapped[token] = index
    for index, token in enumerate(emoji):
        remapped[token] = CONTROL_SLOT_COUNT + index

    next_id = CONTROL_SLOT_COUNT + EMOJI_COUNT
    for token, _old_id in sorted(base_vocab.items(), key=lambda item: item[1]):
        if token in forbidden:
            continue
        remapped[token] = next_id
        next_id += 1

    if next_id != vocab_size:
        raise TrainingError(f"remapped vocabulary ends at {next_id}, expected {vocab_size}")

    tokenizer = Tokenizer(
        BPE(vocab=remapped, merges=merges, unk_token=None, fuse_unk=False, byte_fallback=False)
    )
    tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tokenizer.decoder = decoders.ByteLevel()
    tokenizer.add_special_tokens(controls + emoji)

    if tokenizer.get_vocab_size() != vocab_size:
        raise TrainingError(
            f"final tokenizer has {tokenizer.get_vocab_size()} ids, expected {vocab_size}"
        )
    return tokenizer


def train(
    *,
    out_path: Path = DEFAULT_OUT,
    vocab_size: int = VOCAB_SIZE,
    min_frequency: int = 2,
    limit_lines: int | None = None,
    metrics_path: Path | None = DEFAULT_METRICS,
    show_progress: bool = True,
) -> dict[str, object]:
    """Train and write the tokenizer. Returns the metrics record."""

    if vocab_size != VOCAB_SIZE:
        raise TrainingError(f"only the frozen vocabulary size {VOCAB_SIZE} is supported")
    if vocab_size - CONTROL_SLOT_COUNT - EMOJI_COUNT != MERGE_COUNT:
        raise TrainingError("frozen range arithmetic is inconsistent")

    started = time.perf_counter()
    tokenizer = build_tokenizer(
        vocab_size,
        iter_training_text(limit_lines),
        min_frequency=min_frequency,
        show_progress=show_progress,
    )
    payload = json.loads(tokenizer.to_str())
    merges = payload["model"]["merges"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tokenizer.save(str(out_path))

    # Load through the contract-checking wrapper before declaring success.
    wrapper = ZeroGrammarTokenizer.load(out_path)
    probes = [
        "The quick brown fox jumps over the lazy dog.",
        "I can't believe it's already Friday.",
        "email me at name@example.com or see https://example.com/a?b=1",
        "“Where are we going?” she asked — quietly…",
        "Café naïve résumé — déjà vu.",
        "مرحبا بالعالم",
        "日本語のテスト",
        "😀👍🏽❤️👨‍👩‍👧🇺🇸",
    ]
    passed = sum(1 for probe in probes if wrapper.round_trip(probe)[1])

    metrics: dict[str, object] = {
        "schema": "zero_grammar.tokenizer_training/1",
        "artifact": out_path.relative_to(PROJECT_ROOT).as_posix(),
        "artifact_sha256": sha256_file(out_path),
        "artifact_bytes": out_path.stat().st_size,
        "vocab_size": tokenizer.get_vocab_size(),
        "byte_tokens": 256,
        "bpe_merges": len(merges),
        "control_ids": len(CONTROL_TOKENS),
        "emoji_ids": len(emoji_table()),
        "min_frequency": min_frequency,
        "limit_lines": limit_lines,
        "corpus": corpus_stats(),
        "training_seconds": round(time.perf_counter() - started, 2),
        "probe_round_trip": f"{passed}/{len(probes)}",
        "probes": probes,
        "source_digest": hashlib.sha256("\n".join(sorted(probes)).encode("utf-8")).hexdigest(),
    }
    if metrics_path is not None:
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        metrics_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    return metrics


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--metrics", type=Path, default=DEFAULT_METRICS)
    parser.add_argument("--min-frequency", type=int, default=2)
    parser.add_argument("--limit-lines", type=int, default=None)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)

    metrics = train(
        out_path=args.out,
        min_frequency=args.min_frequency,
        limit_lines=args.limit_lines,
        metrics_path=args.metrics if args.metrics else None,
        show_progress=not args.quiet,
    )
    print(json.dumps({k: v for k, v in metrics.items() if k != "probes"}, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
