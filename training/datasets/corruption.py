"""Deterministic GEC corruption with reversible provenance.

Every rule returns the corrupted sentence plus an explicit edit list. Applying the inverse edits
must reproduce the original exactly; the builder asserts this for every row.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass

from .taxonomy import CATEGORIES


@dataclass(frozen=True)
class Edit:
    start: int
    end: int
    original: str
    replacement: str
    category: str


@dataclass(frozen=True)
class Corruption:
    input: str
    output: str
    category: str
    operation: str
    edits: tuple[Edit, ...]


def _replace(
    sentence: str, match: re.Match[str], replacement: str, category: str, operation: str
) -> Corruption:
    corrupted = sentence[: match.start()] + replacement + sentence[match.end() :]
    edit = Edit(
        start=match.start(),
        end=match.start() + len(replacement),
        original=match.group(0),
        replacement=replacement,
        category=category,
    )
    return Corruption(corrupted, sentence, category, operation, (edit,))


def _first(sentence: str, pattern: str, flags: int = 0) -> re.Match[str] | None:
    return re.search(pattern, sentence, flags)


def _lower_first(sentence: str) -> Corruption | None:
    match = _first(sentence, r"[A-Z]")
    if not match:
        return None
    return _replace(sentence, match, match.group(0).lower(), "E02", "lower_first")


def _duplicate_word(sentence: str, rng: random.Random) -> Corruption | None:
    matches = list(re.finditer(r"\b[A-Za-z]{3,}\b", sentence))
    if not matches:
        return None
    match = rng.choice(matches)
    replacement = f"{match.group(0)} {match.group(0)}"
    return _replace(sentence, match, replacement, "E06", "duplicate_word")


def _delete(
    sentence: str, pattern: str, category: str, operation: str, flags: int = 0
) -> Corruption | None:
    match = _first(sentence, pattern, flags)
    if not match:
        return None
    corrupted = sentence[: match.start()] + sentence[match.end() :]
    edit = Edit(match.start(), match.start(), match.group(0), "", category)
    return Corruption(corrupted, sentence, category, operation, (edit,))


def _space_before_comma(sentence: str) -> Corruption | None:
    match = _first(sentence, r",")
    if not match:
        return None
    return _replace(sentence, match, " ,", "E39", "space_before_comma")


def _contraction_apostrophe(sentence: str) -> Corruption | None:
    pattern = r"\b(don't|can't|won't|isn't|aren't|didn't|doesn't|haven't)\b"
    match = _first(sentence, pattern)
    if not match:
        return None
    return _replace(sentence, match, match.group(0).replace("'", ""), "E04", "drop_apostrophe")


def _agreement(sentence: str) -> Corruption | None:
    match = _first(sentence, r"\b(goes|does|has)\b")
    if not match:
        return None
    replacement = {"goes": "go", "does": "do", "has": "have"}[match.group(0)]
    return _replace(sentence, match, replacement, "E08", "agreement")


def _participle(sentence: str) -> Corruption | None:
    match = _first(sentence, r"\b(have|has|had) (gone|done|seen|written|taken)\b")
    if not match:
        return None
    form = {"gone": "went", "done": "did", "seen": "saw", "written": "wrote", "taken": "took"}[
        match.group(2)
    ]
    return _replace(sentence, match, f"{match.group(1)} {form}", "E09", "participle")


def _possessive(sentence: str) -> Corruption | None:
    match = _first(sentence, r"\b([A-Za-z]+)'s\b")
    if not match:
        return None
    return _replace(sentence, match, match.group(1) + "s", "E12", "drop_possessive")


def _pronoun_case(sentence: str) -> Corruption | None:
    match = _first(sentence, r"\bMe and ([A-Z][a-z]+)\b")
    if not match:
        return None
    return _replace(sentence, match, f"I and {match.group(1)}", "E14", "pronoun_case")


def _article(sentence: str) -> Corruption | None:
    match = _first(sentence, r"\b(a|an) ([a-z]+)\b")
    if not match:
        return None
    return _replace(sentence, match, match.group(2), "E16", "drop_article")


FIXED_RULES: dict[str, tuple[str, str, str]] = {
    "E13": (r"\bbetter\b", "more better", "double_comparative"),
    "E15": (r"\bthis information\b", "these information", "determiner"),
    "E18": (r"\binterested in\b", "interested on", "preposition"),
    "E21": (r"\bdiscussed about\b", "discussed", "drop_about"),
    "E26": (r"\bmade a mistake\b", "did a mistake", "word_choice"),
    "E27": (r"\bheavy rain\b", "strong rain", "collocation"),
    "E30": (r"\bturn it off\b", "turn off it", "phrasal_order"),
    "E32": (r"\bdon't know anything\b", "don't know nothing", "double_negative"),
    "E33": (r"\bmany people\b", "much people", "quantifier"),
    "E38": (r"\?$", ".", "question_mark"),
    "E40": (r"\bgoing to\b", "gonna", "informal_abbreviation"),
}

#: Categories with a real distributional rule (not just a template pair).
RULE_CATEGORIES: tuple[str, ...] = (
    "E02",
    "E04",
    "E06",
    "E08",
    "E09",
    "E12",
    "E13",
    "E14",
    "E15",
    "E16",
    "E18",
    "E21",
    "E26",
    "E27",
    "E30",
    "E32",
    "E33",
    "E34",
    "E35",
    "E37",
    "E38",
    "E39",
    "E40",
)


def corrupt(sentence: str, category: str, rng: random.Random) -> Corruption | None:
    """Apply one rule for ``category``; ``None`` when the rule does not match."""

    if category == "E02":
        return _lower_first(sentence)
    if category == "E04":
        return _contraction_apostrophe(sentence)
    if category == "E06":
        return _duplicate_word(sentence, rng)
    if category == "E08":
        return _agreement(sentence)
    if category == "E09":
        return _participle(sentence)
    if category == "E12":
        return _possessive(sentence)
    if category == "E14":
        return _pronoun_case(sentence)
    if category == "E16":
        return _article(sentence)
    if category == "E34":
        return _delete(sentence, r",", "E34", "drop_comma")
    if category == "E35":
        return _delete(sentence, r"[.!?]$", "E35", "drop_terminal")
    if category == "E37":
        return _delete(sentence, r"[\"]", "E37", "drop_quote")
    if category == "E39":
        return _space_before_comma(sentence)
    if category in FIXED_RULES:
        pattern, replacement, operation = FIXED_RULES[category]
        match = _first(sentence, pattern)
        if not match:
            return None
        return _replace(sentence, match, replacement, category, operation)
    return None


def restore(corrupted: str, edits: tuple[Edit, ...]) -> str:
    """Apply inverse edits, right to left, and return the original."""

    text = corrupted
    for edit in sorted(edits, key=lambda item: item.start, reverse=True):
        text = text[: edit.start] + edit.original + text[edit.end :]
    return text


def template_pairs() -> list[dict[str, object]]:
    """One hand-written pair per taxonomy category, guaranteeing coverage."""

    return [
        {
            "input": category.example_bad,
            "output": category.example_good,
            "category": category.id,
            "operation": "template",
            "edits": [],
        }
        for category in CATEGORIES
    ]
