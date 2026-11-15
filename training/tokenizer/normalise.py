"""Input normalisation policy.

Policy (docs/ONNX_CONTRACT.md §1.1):

* the string is NFC-normalised;
* typographic single quotes, double quotes, ellipses and dash variants are canonicalised;
* no-break and other Unicode spaces become U+0020;
* runs of whitespace collapse to one space and the string is trimmed, **except** inside protected
  spans (URLs, e-mail addresses, inline code), which are copied byte-for-byte;
* emoji canonicalisation is a separate step (:mod:`training.tokenizer.emoji`) because it needs the
  120-entry table.

The original user string is never replaced by this function; normalisation is only the model input.
"""

from __future__ import annotations

import re
import unicodedata

PROTECTED_SPAN = re.compile(
    r"""
    (?P<url>https?://[^\s<>"']+) |
    (?P<email>[\w.+-]+@[\w-]+(?:\.[\w-]+)+) |
    (?P<code>`[^`\n]+`)
    """,
    re.VERBOSE,
)

_QUOTE_MAP = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u2032": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u201f": '"',
    "\u2033": '"',
}
_DASH_MAP = {
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
}
_SPACE_MAP = {
    "\u00a0": " ",
    "\u2007": " ",
    "\u2009": " ",
    "\u202f": " ",
    "\u3000": " ",
}


def _canonicalise_characters(text: str) -> str:
    out: list[str] = []
    for char in text:
        if char in _QUOTE_MAP:
            out.append(_QUOTE_MAP[char])
        elif char in _DASH_MAP:
            out.append(_DASH_MAP[char])
        elif char in _SPACE_MAP:
            out.append(" ")
        elif char == "\u2026":
            out.append("...")
        else:
            out.append(char)
    return "".join(out)


def _collapse(text: str) -> str:
    """Collapse whitespace runs outside protected spans."""

    pieces: list[str] = []
    cursor = 0
    for match in PROTECTED_SPAN.finditer(text):
        pieces.append(re.sub(r"\s+", " ", text[cursor : match.start()]))
        pieces.append(match.group(0))
        cursor = match.end()
    pieces.append(re.sub(r"\s+", " ", text[cursor:]))
    return "".join(pieces).strip()


def normalise(text: str) -> str:
    """Return the canonical model-input form of ``text``."""

    if not isinstance(text, str):
        raise TypeError("text must be str")
    return _collapse(_canonicalise_characters(unicodedata.normalize("NFC", text)))


def normalisation_report(text: str) -> dict[str, object]:
    """Small diagnostic used by tests and the normalisation policy check."""

    canonical = normalise(text)
    return {
        "input": text,
        "nfc_before": unicodedata.is_normalized("NFC", text),
        "changed": canonical != text,
        "canonical": canonical,
        "output_nfc": unicodedata.is_normalized("NFC", canonical),
    }
