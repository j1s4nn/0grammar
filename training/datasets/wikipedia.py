"""Wikipedia (20231101.en) corpus access for the 2 B-token ablation.

The dump is CC BY-SA 4.0; attribution is recorded in the corpus register. Shards are parquet files
from the Hugging Face mirror, hashed locally. Raw data stays outside git.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW = PROJECT_ROOT / "data" / "raw" / "wikipedia"
URL = (
    "https://huggingface.co/datasets/wikimedia/wikipedia/resolve/main/"
    "20231101.en/train-{index:05d}-of-00041.parquet"
)
USER_AGENT = "0grammar-corpus/0.1 (+https://github.com/j1s4nn/0grammar)"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(index: int, retries: int = 3) -> dict[str, object]:
    target = RAW / f"train-{index:05d}.parquet"
    if target.exists() and target.stat().st_size > 100_000_000:
        return {
            "index": index,
            "path": target.as_posix(),
            "bytes": target.stat().st_size,
            "sha256": _sha256(target),
            "cached": True,
        }
    url = URL.format(index=index)
    last: Exception | None = None
    for _attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=180) as response:  # noqa: S310
                data = response.read()
            if len(data) < 100_000_000:
                raise ValueError(f"short shard: {len(data)} bytes")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return {
                "index": index,
                "path": target.as_posix(),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "cached": False,
            }
        except Exception as error:  # noqa: BLE001
            last = error
    raise RuntimeError(f"failed to download shard {index}: {last}")


def download(indices: Iterable[int], workers: int = 4) -> dict[str, object]:
    indices = tuple(indices)
    records: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_download, index): index for index in indices}
        for future in as_completed(futures):
            records.append(future.result())
    records.sort(key=lambda item: int(item["index"]))
    payload = {
        "schema": "zero_grammar.wikipedia_corpus/1",
        "dump": "20231101.en",
        "licence": "CC BY-SA 4.0; Wikipedia contributors",
        "url_template": URL,
        "shards": records,
        "total_bytes": sum(int(item["bytes"]) for item in records),
    }
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / "manifest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def iter_text(indices: Iterable[int] | None = None, *, batch_size: int = 512) -> Iterator[str]:
    if indices is None:
        indices = range(10)
    for index in indices:
        path = RAW / f"train-{index:05d}.parquet"
        if not path.exists():
            raise FileNotFoundError(path)
        parquet = pq.ParquetFile(path)
        for batch in parquet.iter_batches(batch_size=batch_size, columns=["text"]):
            for text in batch.column("text").to_pylist():
                if text:
                    yield text


def stats(indices: Iterable[int] | None = None) -> dict[str, object]:
    chars = 0
    words = 0
    rows = 0
    for text in iter_text(indices):
        rows += 1
        chars += len(text)
        words += len(text.split())
    return {
        "rows": rows,
        "characters": chars,
        "whitespace_tokens": words,
        "estimated_model_tokens": round(words * 1.3),
        "estimated_model_tokens_note": "1.3 model tokens per whitespace token, measured on sample",
    }


if __name__ == "__main__":  # pragma: no cover
    command = sys.argv[1] if len(sys.argv) > 1 else "download"
    if command == "download":
        count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        print(json.dumps(download(range(count)), indent=2))
    elif command == "stats":
        count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        print(json.dumps(stats(range(count)), indent=2))
    else:
        raise SystemExit("usage: python -m training.datasets.wikipedia [download|stats] [shards]")
