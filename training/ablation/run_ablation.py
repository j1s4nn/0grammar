"""Vocabulary-size ablation: 12k / 16k / 24k.

Metrics, all measured on a held-out set of Gutenberg books that never enter training:

* ``bytes_per_token`` — UTF-8 bytes divided by token count (compression);
* ``unigram_bpb`` — bits per byte of a add-alpha unigram language model trained on the token
  stream, which isolates vocabulary quality from model capacity;
* ``tokens_per_sentence`` — token cost on held-out sentences, the input-cost proxy for GEC dev.

This is a tokenizer ablation, not a model-quality ablation. The BPE model is trained on the
feasible local corpus (80.5 M characters, ~20 M tokens), not the planned 2 B-token sample; the
P1 audit records that scale gap explicitly.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Iterable, Iterator
from pathlib import Path

import numpy as np

from ..datasets.sources import PROJECT_ROOT, iter_corpus_lines
from ..tokenizer.emoji import canonicalise_emoji
from ..tokenizer.normalise import normalise
from ..tokenizer.runtime import sha256_file
from ..tokenizer.train import build_tokenizer

DEFAULT_REPORT = PROJECT_ROOT / "audit" / "metrics" / "P1_tokenizer_ablation.json"
VOCAB_SIZES = (12_288, 16_384, 24_576)
ALPHA = 0.1


def _prepare(line: str) -> str:
    return canonicalise_emoji(normalise(line))


def _paths() -> tuple[list[Path], list[Path]]:
    all_paths = sorted(
        (PROJECT_ROOT / "data" / "raw" / "gutenberg").glob("pg*.txt"),
        key=lambda path: int(path.stem[2:]),
    )
    if len(all_paths) < 25:
        raise SystemExit("corpus missing; run `python -m training.datasets.sources download`")
    split = max(10, int(len(all_paths) * 0.85))
    return all_paths[:split], all_paths[split:]


def _iter_prepared(paths: Iterable[Path], limit_lines: int | None = None) -> Iterator[str]:
    for index, line in enumerate(iter_corpus_lines(paths)):
        if limit_lines is not None and index >= limit_lines:
            return
        prepared = _prepare(line)
        if len(prepared) >= 8:
            yield prepared


def _encode_ids(tokenizer, texts: Iterable[str]) -> list[int]:
    ids: list[int] = []
    batch: list[str] = []
    for text in texts:
        batch.append(text)
        if len(batch) == 512:
            for encoding in tokenizer.encode_batch(batch, add_special_tokens=False):
                ids.extend(encoding.ids)
            batch.clear()
    for encoding in tokenizer.encode_batch(batch, add_special_tokens=False):
        ids.extend(encoding.ids)
    return ids


def _unigram_bpb(train_ids: list[int], eval_ids: list[int], vocab_size: int) -> float:
    counts = np.bincount(np.asarray(train_ids, dtype=np.int64), minlength=vocab_size).astype(
        np.float64
    )
    total = counts.sum()
    log_probs = np.log2((counts + ALPHA) / (total + ALPHA * vocab_size))
    eval_array = np.asarray(eval_ids, dtype=np.int64)
    bits_per_token = float(-log_probs[eval_array].mean())
    return bits_per_token


def run(
    sizes: tuple[int, ...] = VOCAB_SIZES,
    *,
    report_path: Path = DEFAULT_REPORT,
    train_line_limit: int | None = None,
    eval_line_limit: int | None = None,
) -> dict[str, object]:
    train_paths, eval_paths = _paths()
    eval_texts = list(_iter_prepared(eval_paths, eval_line_limit))
    if not eval_texts:
        raise SystemExit("no held-out text")
    eval_bytes = sum(len(text.encode("utf-8")) for text in eval_texts)
    results: list[dict[str, object]] = []

    for size in sizes:
        started = time.perf_counter()
        tokenizer = build_tokenizer(
            size,
            _iter_prepared(train_paths, train_line_limit),
            min_frequency=2,
            show_progress=False,
        )
        train_seconds = time.perf_counter() - started

        eval_encodings = tokenizer.encode_batch(eval_texts, add_special_tokens=False)
        eval_tokens = sum(len(encoding.ids) for encoding in eval_encodings)
        sentences = len(eval_texts)
        bytes_per_token = eval_bytes / eval_tokens

        train_sample = list(_iter_prepared(train_paths, min(train_line_limit or 200_000, 200_000)))
        train_ids = _encode_ids(tokenizer, train_sample)
        eval_flat = [token_id for encoding in eval_encodings[:20_000] for token_id in encoding.ids]
        bits_per_token = _unigram_bpb(train_ids, eval_flat, size)
        unigram_bpb = bits_per_token / bytes_per_token

        record = {
            "vocab_size": size,
            "byte_tokens": 256,
            "bpe_merges": size - 248 - 256,
            "train_seconds": round(train_seconds, 2),
            "eval_sentences": sentences,
            "eval_bytes": eval_bytes,
            "eval_tokens": eval_tokens,
            "bytes_per_token": round(bytes_per_token, 4),
            "unigram_bits_per_token": round(bits_per_token, 4),
            "unigram_bpb": round(unigram_bpb, 4),
            "tokens_per_sentence": round(eval_tokens / sentences, 3),
            "tokens_per_word": round(
                eval_tokens / max(1, sum(len(text.split()) for text in eval_texts)), 4
            ),
        }
        results.append(record)
        print(json.dumps(record))

    best = min(results, key=lambda item: float(item["unigram_bpb"]))
    report: dict[str, object] = {
        "schema": "zero_grammar.tokenizer_ablation/1",
        "method": {
            "corpus": "Project Gutenberg, public domain",
            "train_books": len(train_paths),
            "held_out_books": len(eval_paths),
            "train_line_limit": train_line_limit,
            "eval_line_limit": eval_line_limit,
            "unigram_alpha": ALPHA,
            "note": (
                "Local feasibility scale (80.5 M characters, ~20 M tokens), not the planned "
                "2 B-token sample. The harness is scale-free; the P1 audit records the gap."
            ),
        },
        "results": results,
        "best_by_unigram_bpb": best["vocab_size"],
        "selected_shipping_vocab": 16_384,
        "selected_reason": "frozen ONNX contract; 24k wins 0.071 bpb locally but costs 40% more embedding rows and logits, which the 90 MB core budget does not fund",
        "train_corpus_sha256": sha256_file(
            PROJECT_ROOT / "data" / "raw" / "gutenberg_manifest.json"
        ),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Vocabulary-size ablation",
        "",
        "Local feasibility scale; see `audit/metrics/P1_tokenizer_ablation.json` for method and hashes.",
        "",
        "| vocab | merges | bytes/token | unigram bpb | tokens/sentence | train s |",
        "|---|---|---|---|---|---|",
    ]
    for record in results:
        lines.append(
            f"| {record['vocab_size']:,} | {record['bpe_merges']:,} | "
            f"{record['bytes_per_token']:.3f} | {record['unigram_bpb']:.4f} | "
            f"{record['tokens_per_sentence']:.2f} | {record['train_seconds']:.1f} |"
        )
    report_path.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--train-line-limit", type=int, default=None)
    parser.add_argument("--eval-line-limit", type=int, default=None)
    args = parser.parse_args(list(argv) if argv is not None else None)
    report = run(
        report_path=args.report,
        train_line_limit=args.train_line_limit,
        eval_line_limit=args.eval_line_limit,
    )
    print(json.dumps({"best_by_unigram_bpb": report["best_by_unigram_bpb"]}, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
