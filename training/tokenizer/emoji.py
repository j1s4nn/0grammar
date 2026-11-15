"""Emoji canonicalisation against the frozen 120-entry table.

Order, exactly as specified in ``docs/ONNX_CONTRACT.md`` §1.2:

1. strip U+FE0F (VS16);
2. fold skin-tone modifiers (U+1F3FB..U+1F3FF) to the base emoji;
3. map a ZWJ sequence to its canonical table entry when present, otherwise to its first component;
4. look the result up in the table. An emoji outside the table is left as-is and tokenises as
   bytes; it is never eligible for emoji insertion.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EMOJI_TABLE_PATH = PROJECT_ROOT / "assets" / "tokenizer" / "emoji_table.json"

VS16 = "\ufe0f"
ZWJ = "\u200d"
SKIN_TONES = {chr(code) for code in range(0x1F3FB, 0x1F400)}


class EmojiTableError(ValueError):
    """Raised when the emoji table is malformed or the wrong size."""


@lru_cache(maxsize=1)
def load_table() -> dict[str, dict[str, str]]:
    """Load the table as ``{emoji: {name, group}}``."""

    payload = json.loads(EMOJI_TABLE_PATH.read_text(encoding="utf-8"))
    entries = payload["entries"]
    if len(entries) != 120:
        raise EmojiTableError(f"expected 120 emoji, found {len(entries)}")
    table: dict[str, dict[str, str]] = {}
    for entry in entries:
        key = entry["emoji"]
        if key in table:
            raise EmojiTableError(f"duplicate emoji entry {key!r}")
        if VS16 in key:
            raise EmojiTableError(f"canonical emoji must not contain VS16: {key!r}")
        table[key] = {"name": entry["name"], "group": entry["group"]}
    return table


def emoji_table() -> tuple[str, ...]:
    """Canonical emoji in table order (the id order is index 128 + position)."""

    return tuple(load_table())


def emoji_id(emoji: str) -> int | None:
    """Id of a canonical emoji, or ``None`` when it is not in the table."""

    for index, value in enumerate(emoji_table()):
        if value == emoji:
            return 128 + index
    return None


def emoji_in_table(text: str) -> bool:
    """True when every emoji cluster in ``text`` is a canonical table entry."""

    return bool(text) and all(
        canonical in load_table() for canonical in _clusters(text)[1] if canonical
    )


def _is_regional_indicator(char: str) -> bool:
    return 0x1F1E6 <= ord(char) <= 0x1F1FF


def _is_modifier(char: str) -> bool:
    return char == VS16 or char in SKIN_TONES or 0x1F3FB <= ord(char) <= 0x1F3FF


def _is_emoji_base(char: str) -> bool:
    code = ord(char)
    return (
        0x1F000 <= code <= 0x1FAFF
        or 0x2600 <= code <= 0x27BF
        or 0x2B00 <= code <= 0x2BFF
        or 0x2190 <= code <= 0x21FF
        or code in {0x2764, 0x2705, 0x274C, 0x2B50, 0x2728, 0x26A1, 0x2615, 0x270C, 0x2708}
    )


def _consume_cluster(text: str, start: int) -> tuple[int, str]:
    """Consume one emoji cluster starting at ``start`` and return ``(end, cluster)``."""

    index = start

    if _is_regional_indicator(text[index]):
        index += 1
        if index < len(text) and _is_regional_indicator(text[index]):
            index += 1
        return index, text[start:index]

    if not _is_emoji_base(text[index]):
        return start + 1, text[start : start + 1]

    index += 1
    while index < len(text) and _is_modifier(text[index]):
        index += 1

    while index < len(text) and text[index] == ZWJ:
        probe = index + 1
        if probe >= len(text) or not _is_emoji_base(text[probe]):
            break
        probe += 1
        while probe < len(text) and _is_modifier(text[probe]):
            probe += 1
        index = probe

    return index, text[start:index]


def _strip(cluster: str) -> str:
    return "".join(char for char in cluster if char != VS16 and char not in SKIN_TONES)


def canonicalise_cluster(cluster: str) -> str:
    """Canonicalise one emoji cluster according to the table."""

    table = load_table()
    candidate = _strip(cluster)
    if candidate in table:
        return candidate
    if ZWJ in candidate:
        first = _strip(candidate.split(ZWJ)[0])
        if first in table:
            return first
    return candidate


def _clusters(text: str) -> tuple[list[str], list[str]]:
    """Split text into literal runs and emoji clusters in order."""

    literals: list[str] = []
    clusters: list[str] = []
    index = 0
    run_start = 0
    while index < len(text):
        char = text[index]
        if _is_regional_indicator(char) or (_is_emoji_base(char) and not char.isdigit()):
            if run_start < index:
                literals.append(text[run_start:index])
                clusters.append("")
                run_start = index
            end, cluster = _consume_cluster(text, index)
            literals.append("")
            clusters.append(cluster)
            index = end
            run_start = end
        else:
            index += 1
    if run_start < len(text):
        literals.append(text[run_start:])
        clusters.append("")
    return literals, clusters


def canonicalise_emoji(text: str) -> str:
    """Canonicalise every emoji cluster in ``text``; other characters are untouched."""

    literals, clusters = _clusters(text)
    out: list[str] = []
    for literal, cluster in zip(literals, clusters, strict=True):
        out.append(literal)
        if cluster:
            out.append(canonicalise_cluster(cluster))
    return "".join(out)


def split_clusters(text: str) -> list[tuple[str, str]]:
    """Diagnostic helper: ``(kind, value)`` pairs with kind ``literal`` or ``emoji``."""

    literals, clusters = _clusters(text)
    pairs: list[tuple[str, str]] = []
    for literal, cluster in zip(literals, clusters, strict=True):
        if literal:
            pairs.append(("literal", literal))
        if cluster:
            pairs.append(("emoji", canonicalise_cluster(cluster)))
    return pairs


if __name__ == "__main__":  # pragma: no cover - manual inspection
    print(len(load_table()))  # noqa: T201
