"""Frozen vocabulary contract, mirrored from ``crates/zero_grammar_core/src/spec.rs``.

Layout (total 16,384 ids):

====  ================================================  =====
ids   contents                                          count
====  ================================================  =====
0-4   pad, bos, eos, unk, sep                            5
5-6   FIX, LEARN                                         2
7-14  eight register vibes                               8
15-18 THINK:1..4                                         4
19-23 EMOJI/FULLFORM toggles                             5
24-43 twenty status tones                               20
44-127 reserved                                         84
128-247 120 canonical emoji                            120
248-16383 byte-level alphabet (256) + BPE merges (15,880) 16,136
====  ================================================  =====

The merge block necessarily includes the 256 byte tokens that byte-level BPE starts from; only
the remaining 15,880 ids are learned merges. The total is unchanged at 16,384. This is recorded in
``docs/ONNX_CONTRACT.md`` §1.4 and in the P1 audit.
"""

from __future__ import annotations

from dataclasses import dataclass

VOCAB_SIZE = 16_384
CONTROL_SLOT_COUNT = 128
EMOJI_FIRST_ID = 128
EMOJI_COUNT = 120
MERGE_FIRST_ID = EMOJI_FIRST_ID + EMOJI_COUNT
MERGE_COUNT = VOCAB_SIZE - MERGE_FIRST_ID
BYTE_TOKEN_COUNT = 256
BPE_MERGE_COUNT = MERGE_COUNT - BYTE_TOKEN_COUNT

#: Total number of ids that are not control and not emoji (byte alphabet + merges).
assert MERGE_FIRST_ID + MERGE_COUNT == VOCAB_SIZE
assert BPE_MERGE_COUNT == 15_880


@dataclass(frozen=True)
class ControlToken:
    """A named control token and its frozen id."""

    name: str
    id: int


def _ct(name: str, token_id: int) -> ControlToken:
    return ControlToken(name=name, id=token_id)


_TONE_NAMES = [
    "HAPPY",
    "WEGOTTHIS",
    "EXHAUSTED",
    "LOWMOOD",
    "THINKING",
    "HARDWORKING",
    "STUDYING",
    "BUSY",
    "DND",
    "FUN",
    "CHECKIN",
    "WORKOUT",
    "COFFEE",
    "PARENT",
    "MEDITATING",
    "CHILL",
    "SLEEPING",
    "GAMING",
    "MUSIC",
    "NAUGHTY",
]

_VIBES = [
    "<VIBE:PRO>",
    "<VIBE:ELEGANT>",
    "<VIBE:EMOTIONAL>",
    "<VIBE:FUNNY>",
    "<VIBE:ENERGETIC>",
    "<VIBE:CASUAL>",
    "<VIBE:GENZ>",
    "<VIBE:ISLAMIC>",
]

_STRUCTURAL = ["<pad>", "<bos>", "<eos>", "<unk>", "<sep>", "<FIX>", "<LEARN>"]
_TOGGLES = [
    "<EMOJI:ON>",
    "<EMOJI:OFF>",
    "<FULLFORM:OFF>",
    "<FULLFORM:SMART>",
    "<FULLFORM:ALWAYS>",
]

_USED = (
    _STRUCTURAL
    + _VIBES
    + [f"<THINK:{index}>" for index in range(1, 5)]
    + _TOGGLES
    + [f"<TONE:{name}>" for name in _TONE_NAMES]
)

if len(_USED) != 44:  # pragma: no cover - import-time contract guard
    raise AssertionError(f"expected 44 used control slots, got {len(_USED)}")

CONTROL_TOKENS: tuple[ControlToken, ...] = tuple(
    _ct(name, token_id) for token_id, name in enumerate(_USED)
) + tuple(
    _ct(f"<reserved:{token_id}>", token_id) for token_id in range(len(_USED), CONTROL_SLOT_COUNT)
)


class VocabSpecError(ValueError):
    """Raised when the frozen vocabulary table is internally inconsistent."""


def validate() -> None:
    """Validate the frozen table. Mirrors ``spec.rs::validate``."""

    if len(CONTROL_TOKENS) != CONTROL_SLOT_COUNT:
        raise VocabSpecError("control table size does not match CONTROL_SLOT_COUNT")
    for expected, token in enumerate(CONTROL_TOKENS):
        if token.id != expected:
            raise VocabSpecError(f"control id {token.id} out of order at {expected}")
        if token.id >= VOCAB_SIZE:
            raise VocabSpecError(f"control id {token.id} outside the vocabulary")
    if len({token.name for token in CONTROL_TOKENS}) != CONTROL_SLOT_COUNT:
        raise VocabSpecError("duplicate control token name")
    if (
        EMOJI_FIRST_ID != CONTROL_SLOT_COUNT
        or MERGE_FIRST_ID != EMOJI_FIRST_ID + EMOJI_COUNT
        or MERGE_FIRST_ID + MERGE_COUNT != VOCAB_SIZE
    ):
        raise VocabSpecError("emoji and merge ranges do not partition the vocabulary")


def control_id(name: str) -> int | None:
    """Return the frozen id for an exact control-token name."""

    for token in CONTROL_TOKENS:
        if token.name == name:
            return token.id
    return None


def control_name(token_id: int) -> str | None:
    """Return the control-token name for an id."""

    if 0 <= token_id < CONTROL_SLOT_COUNT:
        return CONTROL_TOKENS[token_id].name
    return None


def is_control(token_id: int) -> bool:
    return 0 <= token_id < CONTROL_SLOT_COUNT


def is_emoji(token_id: int) -> bool:
    return EMOJI_FIRST_ID <= token_id < MERGE_FIRST_ID


def is_merge(token_id: int) -> bool:
    return MERGE_FIRST_ID <= token_id < VOCAB_SIZE


def used_control_tokens() -> tuple[ControlToken, ...]:
    """The 44 assigned control slots, excluding reserved placeholders."""

    return CONTROL_TOKENS[: len(_USED)]


def tone_control_name(tone: str) -> str:
    """Map a catalog tone id (``busy``) to its control token (``<TONE:BUSY>``)."""

    normalized = tone.strip().upper().replace("-", "").replace(" ", "")
    aliases = {
        "WEGOTTHIS": "WEGOTTHIS",
        "DONOTDISTURB": "DND",
        "LOWMOOD": "LOWMOOD",
        "HAVINGFUN": "FUN",
        "CHECKINGIN": "CHECKIN",
        "SUPERPARENT": "PARENT",
        "CHILLINATHOME": "CHILL",
        "FAMILY": "PARENT",
        "CHILLIN": "CHILL",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized not in _TONE_NAMES:
        raise KeyError(f"unknown tone {tone!r}")
    return f"<TONE:{normalized}>"


validate()
