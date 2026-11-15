"""Fast 2 B-token ablation: stream raw Wikipedia documents, no Python normalisation pass.

The slow path normalised and split every line in Python, which dominates 6 GB. Byte-level BPE does
not need that preprocessing; raw document text is fed to the trainer and a heartbeat file is written
so a remote job is observable without attaching to its stdout.
"""

from __future__ import annotations

import json
import time

from tokenizers import Tokenizer, decoders, pre_tokenizers, trainers
from tokenizers.models import BPE

from ..datasets.sources import PROJECT_ROOT
from ..datasets.wikipedia import iter_text
from ..tokenizer.runtime import sha256_file
from ..tokenizer.train import _read_trained_model
from .run_2b import _remap, eval_texts
from .run_ablation import ALPHA, _encode_ids, _unigram_bpb

REPORT = PROJECT_ROOT / "audit" / "metrics" / "P1_tokenizer_ablation_2b.json"
CACHE = PROJECT_ROOT / "data" / "raw" / "tokenizer_24k_2b_fast.json"
HEARTBEAT = PROJECT_ROOT / "data" / "raw" / "2b_heartbeat.json"
SIZES = (12_288, 16_384, 24_576)


def _heartbeat(**payload: object) -> None:
    HEARTBEAT.parent.mkdir(parents=True, exist_ok=True)
    HEARTBEAT.write_text(json.dumps(payload) + "\n", encoding="utf-8")


def train_base() -> dict[str, object]:
    if CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))
    started = time.perf_counter()
    words = 0
    documents = 0

    def stream():
        nonlocal words, documents
        for text in iter_text(range(21)):
            documents += 1
            words += len(text.split())
            if documents % 2_000 == 0:
                _heartbeat(
                    stage="train",
                    documents=documents,
                    words=words,
                    elapsed_seconds=round(time.perf_counter() - started, 1),
                    tokens_per_second=round(words / max(1, time.perf_counter() - started), 1),
                )
            yield text

    base = Tokenizer(BPE())
    base.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    base.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=24_576 - 248,
        min_frequency=2,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        special_tokens=[],
        show_progress=True,
        max_token_length=64,
    )
    base.train_from_iterator(stream(), trainer)
    vocab, merges = _read_trained_model(base)
    payload = {
        "trained_words": words,
        "documents": documents,
        "estimated_model_tokens": round(words * 1.3),
        "seconds": round(time.perf_counter() - started, 2),
        "vocab": vocab,
        "merges": merges,
    }
    CACHE.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    _heartbeat(stage="trained", documents=documents, words=words, seconds=payload["seconds"])
    return payload


def run() -> dict[str, object]:
    base = train_base()
    vocab = {str(key): int(value) for key, value in base["vocab"].items()}
    merges = [tuple(pair) for pair in base["merges"]]
    texts = eval_texts()
    eval_bytes = sum(len(text.encode("utf-8")) for text in texts)
    training_sample = list(iter_text(range(2)))[:100_000]
    results: list[dict[str, object]] = []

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
        _heartbeat(stage="eval", vocab_size=size, unigram_bpb=results[-1]["unigram_bpb"])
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
            "base_24k_training": "one pass over ~2 B tokens, raw documents",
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
        "base_sha256": sha256_file(CACHE),
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    _heartbeat(stage="done", report=str(REPORT))
    return report


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(run(), indent=2))
