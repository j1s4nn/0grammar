"""Corpus download and iteration.

Raw corpora are never committed (``.gitignore`` ignores ``data/raw/``). The downloader is
deterministic: a pinned list of Project Gutenberg ids, a pinned URL template, and a SHA-256 record
in ``data/raw/corpus.json`` produced after download.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "gutenberg"
GUTENBERG_URL = "https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt"
USER_AGENT = "0grammar-corpus/0.1 (+https://github.com/j1s4nn/0grammar)"

#: Public-domain English works used for tokenizer training. IDs are stable Gutenberg ids.
GUTENBERG_IDS: tuple[int, ...] = (
    11,
    16,
    33,
    35,
    36,
    45,
    46,
    74,
    76,
    84,
    98,
    113,
    120,
    125,
    126,
    140,
    158,
    159,
    160,
    161,
    164,
    166,
    174,
    195,
    205,
    209,
    215,
    241,
    244,
    253,
    254,
    259,
    260,
    270,
    271,
    281,
    285,
    289,
    301,
    345,
    360,
    403,
    430,
    436,
    478,
    514,
    520,
    564,
    572,
    580,
    588,
    639,
    643,
    653,
    659,
    730,
    766,
    786,
    834,
    844,
    863,
    910,
    996,
    1001,
    1023,
    1035,
    1065,
    1093,
    1100,
    1134,
    1155,
    1184,
    1200,
    1232,
    1250,
    1260,
    1297,
    1342,
    1350,
    1399,
    1400,
    1497,
    1524,
    1580,
    1590,
    1600,
    1612,
    1640,
    1661,
    1727,
    1780,
    1900,
    1952,
    1998,
    2020,
    2097,
    2148,
    2150,
    2195,
    2235,
    2400,
    2500,
    2531,
    2554,
    2600,
    2701,
    2781,
    2800,
    2900,
    3000,
    3020,
    3207,
    3300,
    3400,
    3500,
    3600,
    3700,
    3800,
    3900,
    4000,
)

_HEADER = re.compile(r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I)
_FOOTER = re.compile(r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I)
_JUNK = re.compile(
    r"^\s*(?:\[Illustration|\[Transcriber|Produced by|Updated editions|Character set)", re.I
)


def _download_one(book_id: int, target: Path, retries: int = 3) -> dict[str, object]:
    if target.exists() and target.stat().st_size > 20_000:
        data = target.read_bytes()
        return {
            "id": book_id,
            "path": target.relative_to(PROJECT_ROOT).as_posix(),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "cached": True,
        }

    url = GUTENBERG_URL.format(book_id=book_id)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
                data = response.read()
            if len(data) < 20_000:
                raise ValueError(f"suspiciously short download ({len(data)} bytes)")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return {
                "id": book_id,
                "path": target.relative_to(PROJECT_ROOT).as_posix(),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "cached": False,
                "attempt": attempt + 1,
            }
        except (urllib.error.URLError, TimeoutError, ValueError) as error:  # pragma: no cover
            last_error = error
    raise RuntimeError(f"failed to download Gutenberg {book_id}: {last_error}")


def download_gutenberg(ids: Iterable[int] = GUTENBERG_IDS, workers: int = 8) -> dict[str, object]:
    """Download the pinned corpus and write a hash record."""

    ids = tuple(ids)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    failures: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_download_one, book_id, RAW_DIR / f"pg{book_id}.txt"): book_id
            for book_id in ids
        }
        for future in as_completed(futures):
            book_id = futures[future]
            try:
                records.append(future.result())
            except Exception as error:  # noqa: BLE001 - record and continue
                failures.append({"id": book_id, "error": str(error)})

    records.sort(key=lambda item: int(item["id"]))
    payload = {
        "schema": "zero_grammar.corpus/1",
        "source": "Project Gutenberg",
        "url_template": GUTENBERG_URL,
        "licence": "public domain in the United States; Project Gutenberg terms for the header",
        "requested": len(ids),
        "downloaded": len(records),
        "failed": failures,
        "total_bytes": sum(int(item["bytes"]) for item in records),
        "books": records,
    }
    (RAW_DIR.parent / "gutenberg_manifest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    return payload


def _clean_book(text: str) -> Iterator[str]:
    start = _HEADER.search(text)
    if start:
        text = text[start.end() :]
    end = _FOOTER.search(text)
    if end:
        text = text[: end.start()]
    for line in text.splitlines():
        line = line.strip()
        if not line or _JUNK.match(line):
            continue
        yield line


def iter_corpus_lines(paths: Iterable[Path] | None = None) -> Iterator[str]:
    """Yield cleaned lines from the raw corpus (or explicit paths)."""

    if paths is None:
        paths = sorted(RAW_DIR.glob("pg*.txt"), key=lambda path: int(path.stem[2:]))
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        yield from _clean_book(text)


def corpus_stats(paths: Iterable[Path] | None = None) -> dict[str, object]:
    files = list(paths) if paths is not None else sorted(RAW_DIR.glob("pg*.txt"))
    lines = 0
    chars = 0
    bytes_total = 0
    for line in iter_corpus_lines(files):
        lines += 1
        chars += len(line)
    for path in files:
        bytes_total += path.stat().st_size
    return {
        "files": len(files),
        "lines": lines,
        "characters": chars,
        "bytes": bytes_total,
        "approx_tokens": chars // 4,
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in {"download", "stats"}:
        print("usage: python -m training.datasets.sources [download|stats]", file=sys.stderr)
        return 2
    command = argv[0] if argv else "download"
    if command == "download":
        result = download_gutenberg()
        print(json.dumps({k: v for k, v in result.items() if k != "books"}, indent=2))
    else:
        print(json.dumps(corpus_stats(), indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
