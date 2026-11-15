"""Verify tokenizer round-trip, id ranges and canonicalisation.

Exit code 0 means every case passed. The report is written to
``audit/metrics/P1_tokenizer_roundtrip.json``.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Iterable
from pathlib import Path

from ..datasets.sources import PROJECT_ROOT
from .emoji import canonicalise_emoji, emoji_table, load_table
from .normalise import normalise
from .runtime import DEFAULT_ARTIFACT, ZeroGrammarTokenizer, sha256_file
from .spec import VOCAB_SIZE

DEFAULT_REPORT = PROJECT_ROOT / "audit" / "metrics" / "P1_tokenizer_roundtrip.json"

TEXT_SUITE: tuple[str, ...] = (
    "The quick brown fox jumps over the lazy dog.",
    "I can't believe it's already Friday.",
    "She said, “We’ll meet at 7—don’t be late…”",
    "Café naïve résumé coöperate.",
    "e\u0301 is canonically é.",
    "مرحبا بالعالم",
    "Ελληνικά κείμενα",
    "Русский текст",
    "हिन्दी पाठ",
    "日本語のテスト",
    "한국어 테스트",
    "Emoji in the middle 😀 of a sentence.",
    "Line one\nline two\twith\twhitespace.",
    "https://example.com/a?b=1&c=2 and name@example.com",
    "Inline `code  with   spaces` is protected.",
)

EMOJI_VARIANT_SUITE: tuple[tuple[str, str], ...] = (
    ("❤️", "❤"),
    ("✌️", "✌"),
    ("☀️", "☀"),
    ("✈️", "✈"),
    ("👍🏽", "👍"),
    ("👨🏿‍💻", "👨‍💻"),
    ("🏳️‍🌈", "🏳‍🌈"),
    ("👨‍👩‍👧", "👨‍👩‍👧"),
    ("👨‍👩‍👧‍👦", "👨‍👩‍👧‍👦"),
    ("🇺🇸", "🇺🇸"),
    ("🇵🇰", "🇵🇰"),
    ("🏴‍☠️", "🏴‍☠"),
    ("🦄", "🦄"),
)

NORMALISATION_SUITE: tuple[tuple[str, str], ...] = (
    ("a  b\t c\n", "a b c"),
    ("“quoted” and ‘single’", "\"quoted\" and 'single'"),
    ("one—two–three", "one-two-three"),
    ("wait…", "wait..."),
    ("  spaces  ", "spaces"),
    ("e\u0301", "é"),
)


def _random_unicode(rng: random.Random) -> str:
    pools = [
        (0x0020, 0x007E),
        (0x00A0, 0x024F),
        (0x0370, 0x03FF),
        (0x0400, 0x04FF),
        (0x0600, 0x06FF),
        (0x0900, 0x097F),
        (0x4E00, 0x4E80),
        (0x1F300, 0x1F5FF),
    ]
    length = rng.randint(1, 24)
    out: list[str] = []
    while len(out) < length:
        low, high = rng.choice(pools)
        code = rng.randint(low, high)
        if 0xD800 <= code <= 0xDFFF:
            continue
        out.append(chr(code))
    return "".join(out)


def run_suite(
    artifact: Path = DEFAULT_ARTIFACT,
    report_path: Path | None = DEFAULT_REPORT,
) -> dict[str, object]:
    tokenizer = ZeroGrammarTokenizer.load(artifact)
    failures: list[dict[str, str]] = []
    cases = 0

    def check_round_trip(source: str) -> None:
        nonlocal cases
        cases += 1
        prepared = tokenizer.prepare(source)
        decoded = tokenizer.decode(tokenizer.encode(prepared, prepared=True).ids)
        if decoded != prepared:
            failures.append({"kind": "round_trip", "input": source, "decoded": decoded})
        if (
            tokenizer.encode(prepared, prepared=True).ids
            and max(tokenizer.encode(prepared, prepared=True).ids) >= VOCAB_SIZE
        ):
            failures.append({"kind": "id_range", "input": source})

    for text in TEXT_SUITE:
        check_round_trip(text)

    for raw, canonical in EMOJI_VARIANT_SUITE:
        cases += 1
        actual = canonicalise_emoji(normalise(raw))
        if actual != canonical:
            failures.append(
                {
                    "kind": "emoji_canonicalisation",
                    "input": raw,
                    "expected": canonical,
                    "actual": actual,
                }
            )
        check_round_trip(raw)

    for raw, canonical in NORMALISATION_SUITE:
        cases += 1
        actual = normalise(raw)
        if actual != canonical:
            failures.append(
                {"kind": "normalisation", "input": raw, "expected": canonical, "actual": actual}
            )
        check_round_trip(raw)

    for emoji in emoji_table():
        check_round_trip(emoji)

    for emoji, metadata in load_table().items():
        check_round_trip(f"I feel {emoji} today")
        expected_id = 128 + emoji_table().index(emoji)
        cases += 1
        actual_id = tokenizer.token_id(emoji)
        if actual_id != expected_id:
            failures.append(
                {
                    "kind": "emoji_id",
                    "input": emoji,
                    "expected": str(expected_id),
                    "actual": str(actual_id),
                }
            )
        if metadata["name"] == "":
            failures.append({"kind": "emoji_metadata", "input": emoji})

    rng = random.Random(20261115)
    for _ in range(500):
        candidate = _random_unicode(rng)
        check_round_trip(candidate)

    for control in ("<FIX>", "<TONE:NAUGHTY>", "<pad>"):
        cases += 1
        try:
            tokenizer.encode(f"please do {control} this")
        except Exception:  # noqa: BLE001 - any refusal is acceptable
            pass
        else:
            failures.append({"kind": "control_injection", "input": control})

    cases += 1
    if normalise(normalise("a  b")) != normalise("a  b"):
        failures.append({"kind": "normalisation_idempotence", "input": "a  b"})

    report: dict[str, object] = {
        "schema": "zero_grammar.tokenizer_roundtrip/1",
        "artifact": artifact.relative_to(PROJECT_ROOT).as_posix(),
        "artifact_sha256": sha256_file(artifact),
        "vocab_size": tokenizer.raw.get_vocab_size(),
        "cases": cases,
        "failures": failures,
        "pass": not failures,
        "round_trip_percent": 100.0
        if not failures
        else round(100 * (cases - len(failures)) / cases, 4),
        "suites": {
            "text": len(TEXT_SUITE),
            "emoji_variants": len(EMOJI_VARIANT_SUITE),
            "normalisation": len(NORMALISATION_SUITE),
            "emoji_table": len(emoji_table()),
            "random_unicode": 500,
        },
    }
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, default=DEFAULT_ARTIFACT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args(list(argv) if argv is not None else None)
    report = run_suite(args.artifact, args.report if args.report else None)
    print(json.dumps(report, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
