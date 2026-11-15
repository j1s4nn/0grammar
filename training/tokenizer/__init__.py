"""Tokenizer construction, canonicalisation and verification.

The public contract is the frozen id table in :mod:`training.tokenizer.spec`. The tokenizer
artifact is produced by :mod:`training.tokenizer.train` and verified by
:mod:`training.tokenizer.verify`.
"""

from __future__ import annotations

from .emoji import canonicalise_emoji, emoji_in_table
from .normalise import normalise
from .spec import (
    CONTROL_SLOT_COUNT,
    CONTROL_TOKENS,
    EMOJI_COUNT,
    EMOJI_FIRST_ID,
    MERGE_COUNT,
    MERGE_FIRST_ID,
    VOCAB_SIZE,
    VocabSpecError,
    control_id,
    control_name,
    is_control,
    is_emoji,
    is_merge,
    validate,
)

__all__ = [
    "CONTROL_SLOT_COUNT",
    "CONTROL_TOKENS",
    "EMOJI_COUNT",
    "EMOJI_FIRST_ID",
    "MERGE_COUNT",
    "MERGE_FIRST_ID",
    "VOCAB_SIZE",
    "VocabSpecError",
    "canonicalise_emoji",
    "control_id",
    "control_name",
    "emoji_in_table",
    "is_control",
    "is_emoji",
    "is_merge",
    "normalise",
    "validate",
]
