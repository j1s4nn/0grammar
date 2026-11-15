from __future__ import annotations

from training.datasets.real_gec import apply_edits


def test_apply_edits_right_to_left_and_delete() -> None:
    text = "He go to school ."
    edits = [[3, 5, "goes"], [15, 16, ""]]
    assert apply_edits(text, edits) == "He goes to school."


def test_apply_edits_ignores_malformed_entries() -> None:
    assert apply_edits("abc", [["x", 2, "y"], [1, 2, "B"]]) == "aBc"


def test_real_gec_sources_are_eval_only() -> None:
    from training.datasets.registry import LICENCE_KEY, USE

    assert "eval" in USE["wi_locness"]
    assert "eval" in USE["jfleg"]
    assert "CEWI" in LICENCE_KEY["wi_locness"]
