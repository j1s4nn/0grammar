"""2 B-token vocabulary ablation.

One 24k BPE is trained on ~2 B tokens of English Wikipedia. The 12k and 16k models are derived by
truncating the merge list, which is exact for BPE: learning 24,072 merges necessarily learns the
first 11,784 and 15,880 merges in the same order. This avoids three full passes over the corpus.

Training shards: Wikipedia 20231101.en shards 0..20. Evaluation shard: 21 (never trained on).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Iterable, Iterator

from tokenizers import Tokenizer, decoders, pre_tokenizers, trainers
from tokenizers.models import BPE

from ..datasets.sources import PROJECT_ROOT
from ..datasets.wikipedia import iter_text
from ..tokenizer.emoji import canonicalise_emoji, emoji_table
from ..tokenizer.normalise import normalise
from ..tokenizer.runtime import sha256_file
from ..tokenizer.spec import CONTROL_SLOT_COUNT, CONTROL_TOKENS, EMOJI_COUNT
from ..tokenizer.train import _read_trained_model
from .run_ablation import ALPHA, _encode_ids, _unigram_bpb

REPORT = PROJECT_ROOT / "audit" / "metrics" / "P1_tokenizer_ablation_2b.json"
BASE_CACHE = PROJECT_ROOT / "data" / "raw" / "tokenizer_24k_2b.json"
SIZES = (12_288, 16_384, 24_576)
TARGET_MODEL_TOKENS = 2_000_000_000
TOKENS_PER_WORD = 1.3
TARGET_WORDS = int(TARGET_MODEL_TOKENS / TOKENS_PER_WORD)


def iter_prepared(shards: Iterable[int]) -> Iterator[str]:
    for document in iter_text(shards):
        for line in document.splitlines():
            prepared = canonicalise_emoji(normalise(line))
            if len(prepared) >= 8:
                yield prepared


def count_words(shards: Iterable[int]) -> int:
    return sum(len(line.split()) for line in iter_prepared(shards))


def _remap(base_vocab: dict[str, int], merges: list[tuple[str, str]], vocab_size: int) -> Tokenizer:
    byte_side = vocab_size - CONTROL_SLOT_COUNT - EMOJI_COUNT
    merge_count = byte_side - 256
    if merge_count > len(merges):
        raise ValueError("not enough merges for requested vocabulary")
    controls = [token.name for token in CONTROL_TOKENS]
    emoji = list(emoji_table())
    forbidden = set(controls) | set(emoji)
    # Byte tokens occupy the first 256 trained ids; merge-result tokens follow in merge order.
    ordered = [token for token, _old in sorted(base_vocab.items(), key=lambda item: item[1])]
    if len(ordered) < byte_side:
        raise ValueError("base vocabulary is smaller than requested")
    selected = [token for token in ordered[:byte_side] if token not in forbidden]
    if len(selected) != byte_side:
        raise ValueError("control/emoji token collision in the byte-level vocabulary")

    remapped: dict[str, int] = {}
    for index, token in enumerate(controls):
        remapped[token] = index
    for index, token in enumerate(emoji):
        remapped[token] = CONTROL_SLOT_COUNT + index
    next_id = CONTROL_SLOT_COUNT + EMOJI_COUNT
    for token in selected:
        remapped[token] = next_id
        next_id += 1
    tokenizer = Tokenizer(
        BPE(
            vocab=remapped,
            merges=merges[:merge_count],
            unk_token=None,
            fuse_unk=False,
            byte_fallback=False,
        )
    )
    tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tokenizer.decoder = decoders.ByteLevel()
    tokenizer.add_special_tokens(controls + emoji)
    if tokenizer.get_vocab_size() != vocab_size:
        raise ValueError(f"vocab {tokenizer.get_vocab_size()} != {vocab_size}")
    return tokenizer


def train_base(limit_words: int = TARGET_WORDS) -> dict[str, object]:
    if BASE_CACHE.exists():
        payload = json.loads(BASE_CACHE.read_text(encoding="utf-8"))
        payload["cached"] = True
        return payload

    started = time.perf_counter()
    words = 0

    def counted() -> Iterator[str]:
        nonlocal words
        for line in iter_prepared(range(21)):
            words += len(line.split())
            yield line
            if words >= limit_words:
                return

    base = Tokenizer(BPE())
    base.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    base.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=24_576 - CONTROL_SLOT_COUNT - EMOJI_COUNT,
        min_frequency=2,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        special_tokens=[],
        show_progress=True,
        max_token_length=64,
    )
    base.train_from_iterator(counted(), trainer)
    vocab, merges = _read_trained_model(base)
    payload = {
        "trained_words": words,
        "estimated_model_tokens": round(words * TOKENS_PER_WORD),
        "seconds": round(time.perf_counter() - started, 2),
        "vocab": vocab,
        "merges": merges,
        "cached": False,
    }
    BASE_CACHE.parent.mkdir(parents=True, exist_ok=True)
    BASE_CACHE.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    return payload


def eval_texts(limit_bytes: int = 30_000_000) -> list[str]:
    texts: list[str] = []
    total = 0
    for text in iter_text([21]):
        for line in text.splitlines():
            prepared = canonicalise_emoji(normalise(line))
            if len(prepared) < 8:
                continue
            texts.append(prepared)
            total += len(prepared.encode("utf-8"))
            if total >= limit_bytes:
                return texts
    return texts


def run() -> dict[str, object]:
    base = train_base()
    vocab = {str(key): int(value) for key, value in base["vocab"].items()}
    merges = [tuple(pair) for pair in base["merges"]]
    texts = eval_texts()
    eval_bytes = sum(len(text.encode("utf-8")) for text in texts)
    results: list[dict[str, object]] = []
    training_sample = list(iter_prepared(range(2)))[:100_000]

    for size in SIZES:
        started = time.perf_counter()
        tokenizer = _remap(vocab, merges, size)
        encodings = tokenizer.encode_batch(texts, add_special_tokens=False)
        eval_tokens = sum(len(encoding.ids) for encoding in encodings)
        bytes_per_token = eval_bytes / eval_tokens
        train_ids = _encode_ids(tokenizer, training_sample)
        eval_flat = [token_id for encoding in encodings[:20_000] for token_id in encoding.ids]
        bits_per_token = _unigram_bpb(train_ids, eval_flat, size)
        results.append(
            {
                "vocab_size": size,
                "byte_tokens": 256,
                "bpe_merges": size - 248 - 256,
                "eval_sentences": len(texts),
                "eval_bytes": eval_bytes,
                "eval_tokens": eval_tokens,
                "bytes_per_token": round(bytes_per_token, 4),
                "unigram_bits_per_token": round(bits_per_token, 4),
                "unigram_bpb": round(bits_per_token / bytes_per_token, 4),
                "tokens_per_sentence": round(eval_tokens / len(texts), 3),
                "build_seconds": round(time.perf_counter() - started, 2),
            }
        )
        print(json.dumps(results[-1]))

    best = min(results, key=lambda item: float(item["unigram_bpb"]))
    report = {
        "schema": "zero_grammar.tokenizer_ablation_2b/1",
        "corpus": {
            "source": "Wikipedia 20231101.en",
            "licence": "CC BY-SA 4.0",
            "train_shards": "0..20",
            "eval_shard": 21,
            "trained_words": base["trained_words"],
            "estimated_model_tokens": base["estimated_model_tokens"],
            "training_seconds": base["seconds"],
            "manifest": "data/raw/wikipedia/manifest.json",
        },
        "method": {
            "base_24k_training": "one pass over ~2 B tokens",
            "derivation": "12k/16k are merge-prefix truncations of the 24k model",
            "eval": "30 MB held-out Wikipedia shard 21",
            "unigram_alpha": ALPHA,
        },
        "results": results,
        "best_by_unigram_bpb": best["vocab_size"],
        "selected_shipping_vocab": 16_384,
        "selected_reason": (
            "frozen ONNX contract; the 24k advantage in bpb must be weighed against 40% more "
            "embedding rows and logits within the 90 MB core budget"
        ),
        "base_sha256": sha256_file(BASE_CACHE),
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: Iterable[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__).parse_args(
        list(argv) if argv is not None else None
    )
    report = run()
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
