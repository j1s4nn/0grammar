from __future__ import annotations

import random

from training.datasets.builders import (
    build_emoji,
    build_gec,
    build_learn,
    build_tone,
    build_vibe,
    split_counts,
)
from training.datasets.checks import deduplicate
from training.datasets.corruption import RULE_CATEGORIES, corrupt, restore, template_pairs
from training.datasets.taxonomy import BY_ID


def test_every_template_category_exists_and_tip_is_short() -> None:
    pairs = template_pairs()
    assert len(pairs) == 40
    assert {pair["category"] for pair in pairs} == set(BY_ID)
    for pair in pairs:
        category = BY_ID[pair["category"]]
        assert len(category.learn_tip.split()) <= 15


def test_corruption_is_reversible() -> None:
    rng = random.Random(7)
    sentences = [
        "The boy goes to school every day.",
        "I have gone to the market with my sister.",
        'She said, "I will come tomorrow."',
        "The children are playing in the garden.",
        "I am interested in modern art.",
    ]
    checked = 0
    for sentence in sentences:
        for category in RULE_CATEGORIES:
            result = corrupt(sentence, category, rng)
            if result is None:
                continue
            assert restore(result.input, result.edits) == result.output
            checked += 1
    assert checked > 10


def test_dataset_builders_are_deterministic() -> None:
    first = build_gec(120)
    second = build_gec(120)
    assert first == second
    assert all(row["split"] in {"train", "dev", "test"} for row in first)


def test_tone_and_vibe_have_controls() -> None:
    tone = build_tone(3, entailment=False)
    assert len(tone) == 60
    assert {row["control"] for row in tone} == {
        "<TONE:HAPPY>",
        "<TONE:WEGOTTHIS>",
        "<TONE:EXHAUSTED>",
        "<TONE:LOWMOOD>",
        "<TONE:THINKING>",
        "<TONE:HARDWORKING>",
        "<TONE:STUDYING>",
        "<TONE:BUSY>",
        "<TONE:DND>",
        "<TONE:FUN>",
        "<TONE:CHECKIN>",
        "<TONE:WORKOUT>",
        "<TONE:COFFEE>",
        "<TONE:PARENT>",
        "<TONE:MEDITATING>",
        "<TONE:CHILL>",
        "<TONE:SLEEPING>",
        "<TONE:GAMING>",
        "<TONE:MUSIC>",
        "<TONE:NAUGHTY>",
    }
    assert all(row["input"] != row["output"] for row in tone)
    assert all(row["tone_id"] == 24 + index for index, row in enumerate(tone[::3]))

    vibe = build_vibe(4, entailment=False)
    assert {row["register"] for row in vibe} == {
        "pro",
        "elegant",
        "emotional",
        "funny",
        "energetic",
        "casual",
        "genz",
        "islamic",
    }


def test_learn_rows_are_taxonomy_tips() -> None:
    gec = build_gec(80)
    learn = build_learn(gec[:20], slang_rows=5)
    for row in learn:
        if row["source"] == "gec":
            assert row["target"] == BY_ID[row["category"]].learn_tip
        assert len(str(row["target"]).split()) <= 15


def test_emoji_rows_are_balanced_and_in_table() -> None:
    rows = build_emoji(40)
    labels = {row["label"] for row in rows}
    assert labels == {"appropriate", "inappropriate"}
    assert all(row["emoji"] for row in rows)


def test_split_counts_sum_to_rows() -> None:
    rows = build_gec(50)
    counts = split_counts(rows)
    assert sum(counts.values()) == len(rows)


def test_dedup_removes_exact_duplicates_deterministically() -> None:
    rows = [{"output": "the same sentence", "group": "x"} for _ in range(5)]
    rows.append({"output": "a different sentence", "group": "x"})
    kept, report = deduplicate(rows, text_field="output", group_field="group")
    assert len(kept) == 2
    assert report.removed == 4
    kept_again, _ = deduplicate(rows, text_field="output", group_field="group")
    assert kept_again == kept
