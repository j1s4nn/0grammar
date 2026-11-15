"""Deterministic corpus text utilities and the train/eval book split."""

from __future__ import annotations

import hashlib
import random
import re
from collections.abc import Iterable, Iterator
from pathlib import Path

from .sources import PROJECT_ROOT, iter_corpus_lines

RAW_BOOKS = PROJECT_ROOT / "data" / "raw" / "gutenberg"
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
MIN_WORDS = 6
MAX_WORDS = 28


def book_split() -> tuple[list[Path], list[Path]]:
    """85 % training books, 15 % held-out books (deterministic by id)."""

    paths = sorted(RAW_BOOKS.glob("pg*.txt"), key=lambda path: int(path.stem[2:]))
    if len(paths) < 25:
        raise RuntimeError("corpus missing; run `python -m training.datasets.sources download`")
    cut = max(10, int(len(paths) * 0.85))
    return paths[:cut], paths[cut:]


def is_clean_sentence(sentence: str) -> bool:
    words = sentence.split()
    if not MIN_WORDS <= len(words) <= MAX_WORDS:
        return False
    if any(char.isdigit() for char in sentence):
        return True
    letters = sum(1 for char in sentence if char.isalpha())
    if letters / max(1, len(sentence)) < 0.72:
        return False
    if "http" in sentence or "@" in sentence or "`" in sentence:
        return False
    if not sentence[0].isupper() or sentence[-1] not in ".!?":
        return False
    return len(WORD.findall(sentence)) >= MIN_WORDS


def sentences(paths: Iterable[Path] | None = None) -> Iterator[str]:
    train_paths, _eval_paths = book_split()
    for line in iter_corpus_lines(list(paths) if paths is not None else train_paths):
        for sentence in SENTENCE_END.split(line):
            sentence = sentence.strip()
            if is_clean_sentence(sentence):
                yield sentence


def take_sentences(count: int, *, seed: int = 20261115) -> list[str]:
    """Deterministic reservoir sample of clean training-book sentences."""

    rng = random.Random(seed)
    reservoir: list[str] = []
    seen = 0
    for sentence in sentences():
        if stable_int(sentence) == 0:
            continue
        seen += 1
        if len(reservoir) < count:
            reservoir.append(sentence)
        else:
            index = rng.randrange(seen)
            if index < count:
                reservoir[index] = sentence
        if seen >= count * 40:
            break
    if len(reservoir) < count:
        raise RuntimeError(f"only {len(reservoir)} clean sentences, wanted {count}")
    return reservoir


def stable_int(text: str) -> int:
    """Stable 64-bit integer (Python's hash is salted per process)."""

    return int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "big")


def stable_fraction(text: str, buckets: int = 1000) -> int:
    return stable_int(text) % buckets


def split_name(identifier: str) -> str:
    """90 / 5 / 5 split by stable hash of the row identifier."""

    bucket = stable_fraction(identifier, 1000)
    if bucket < 900:
        return "train"
    if bucket < 950:
        return "dev"
    return "test"


def words(text: str) -> list[str]:
    return WORD.findall(text)


def entities_and_numbers(text: str) -> tuple[set[str], set[str], bool]:
    """Crude invariance features: capitalised words, numbers, negation present."""

    tokens = text.split()
    capitals = {
        token.strip(".,!?;:\"'()")
        for token in tokens
        if token[:1].isupper() and token.strip(".,!?;:\"'()").isalpha()
    }
    numbers = {token for token in tokens if any(char.isdigit() for char in token)}
    negation = any(
        token.lower().strip(".,!?;:\"'()") in {"not", "no", "never", "nobody", "nothing", "none"}
        or token.lower().endswith("n't")
        for token in tokens
    )
    return capitals, numbers, negation


def invariant(
    original: str, rewritten: str, *, min_ratio: float = 0.7, max_ratio: float = 1.5
) -> bool:
    original_words = original.split()
    rewritten_words = rewritten.split()
    if not rewritten_words:
        return False
    ratio = len(rewritten_words) / max(1, len(original_words))
    if not min_ratio <= ratio <= max_ratio:
        return False
    original_caps, original_numbers, original_neg = entities_and_numbers(original)
    new_caps, new_numbers, new_neg = entities_and_numbers(rewritten)
    if original_numbers != new_numbers or original_neg != new_neg:
        return False
    # Allow a small number of new capitalised sentence-initial words, but no lost names.
    return original_caps.issubset(new_caps)
