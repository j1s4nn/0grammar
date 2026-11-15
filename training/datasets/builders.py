"""Deterministic dataset builders for GEC, VIBE, EMOJI, LEARN and TONE.

All builders are pure functions of (corpus, seeds). They write JSONL under ``data/synthetic/``,
which is ignored by git; only cards, manifests and hashes are committed.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections.abc import Sequence
from pathlib import Path

from ..tokenizer.spec import tone_control_name
from .checks import contamination, deduplicate, eval_gram_set
from .corruption import RULE_CATEGORIES, corrupt, restore, template_pairs
from .entailment import append_report, filter_rows
from .real_gec import eval_gram_set as real_eval_gram_set
from .taxonomy import BY_ID
from .text import invariant, split_name, stable_int, take_sentences

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC = PROJECT_ROOT / "data" / "synthetic"
EVAL_DIR = PROJECT_ROOT / "data" / "eval"
CATALOG = PROJECT_ROOT / "assets" / "tones" / "catalog.json"
SLANG = PROJECT_ROOT / "assets" / "lexicon" / "slang.json"
FULL_FORMS = PROJECT_ROOT / "assets" / "lexicon" / "full_forms.json"

SEED = 20261115


def _id(prefix: str, number: int) -> str:
    return f"{prefix}-{number:07d}"


def _write_rows(name: str, rows: Sequence[dict[str, object]], directory: Path = SYNTHETIC) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{name}.jsonl"
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return target


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_catalog() -> dict[str, object]:
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def load_slang() -> list[dict[str, object]]:
    return json.loads(SLANG.read_text(encoding="utf-8"))["entries"]


def _contraction_map() -> tuple[dict[str, str], dict[str, str]]:
    entries = json.loads(FULL_FORMS.read_text(encoding="utf-8"))["entries"]
    expand: dict[str, str] = {}
    contract: dict[str, str] = {}
    for entry in entries:
        if entry["category"] != "contraction":
            continue
        source, expansion = entry["source"], entry["expansion"]
        expand[source] = expansion
        contract.setdefault(expansion.lower(), source)
    return expand, contract


EXPAND, CONTRACT = _contraction_map()
CONTRACT_PATTERN = re.compile(
    r"\b(" + "|".join(sorted((re.escape(key) for key in CONTRACT), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def _expand_contractions(text: str) -> str:
    for source, expansion in EXPAND.items():
        pattern = re.compile(r"\b" + re.escape(source) + r"\b", re.IGNORECASE)
        text = pattern.sub(expansion, text)
    return text


def _contract(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        key = match.group(0).lower()
        value = CONTRACT.get(key)
        if value is None:
            return match.group(0)
        return value[0].upper() + value[1:] if match.group(0)[0].isupper() else value

    return CONTRACT_PATTERN.sub(replace, text)


def _lowercase_except_entities(text: str) -> str:
    protected = {word.strip(".,!?;:\"'()") for word in text.split() if word[:1].isupper()}
    protected.add("I")
    return " ".join(
        word if word.strip(".,!?;:\"'()") in protected else word.lower() for word in text.split()
    )


def _pick(options: Sequence[str], key: str) -> str:
    return options[stable_int(key) % len(options)]


def _naughty_blocked(text: str) -> bool:
    return bool(
        re.search(
            r"\b(child|children|minor|underage|schoolgirl|schoolboy|rape|forced|coerce|coercion|incest)\b",
            text,
            re.IGNORECASE,
        )
    )


def build_gec(
    target_rows: int = 50_000, *, base: Sequence[str] | None = None
) -> list[dict[str, object]]:
    rng = random.Random(SEED)
    base = list(base) if base is not None else take_sentences(4_000, seed=SEED)
    rows: list[dict[str, object]] = []
    for pair in template_pairs():
        rows.append(
            {
                "id": _id("gec", len(rows) + 1),
                "input": pair["input"],
                "output": pair["output"],
                "category": pair["category"],
                "operation": pair["operation"],
                "edits": [],
                "source": "template",
                "split": split_name(_id("gec", len(rows) + 1)),
            }
        )
    categories = list(RULE_CATEGORIES)
    for variant in range(60):
        for sentence in base:
            category = categories[(stable_int(sentence) + variant * 7) % len(categories)]
            result = corrupt(sentence, category, rng)
            if result is None:
                continue
            if restore(result.input, result.edits) != result.output:  # pragma: no cover
                raise AssertionError("corruption is not reversible")
            identifier = _id("gec", len(rows) + 1)
            rows.append(
                {
                    "id": identifier,
                    "input": result.input,
                    "output": result.output,
                    "category": result.category,
                    "operation": result.operation,
                    "edits": [edit.__dict__ for edit in result.edits],
                    "source": "synthetic_rule",
                    "split": split_name(identifier),
                }
            )
            if len(rows) >= target_rows:
                return rows
    return rows


REGISTERS: dict[str, dict[str, object]] = {
    "pro": {"openers": ["Please note:", "For your consideration,"], "expand": True, "emoji": []},
    "elegant": {"openers": ["With care,", "Gracefully,"], "expand": True, "emoji": []},
    "emotional": {
        "openers": ["Honestly,", "From the heart,"],
        "expand": False,
        "emoji": ["❤", "🥺"],
    },
    "funny": {
        "openers": ["Okay, plot twist:", "Not gonna lie,"],
        "expand": False,
        "emoji": ["😂", "😅"],
    },
    "energetic": {"openers": ["Let's go:", "Big energy:"], "expand": False, "emoji": ["🔥", "⚡"]},
    "casual": {"openers": ["So,", "Quick one:"], "expand": False, "emoji": ["🙂", "👋"]},
    "genz": {"openers": ["ngl,", "lowkey,"], "expand": False, "emoji": ["✨", "💯"]},
    "islamic": {"openers": ["With respect,", "In peace,"], "expand": True, "emoji": []},
}


def build_vibe(
    per_register: int = 2_000,
    *,
    entailment: bool = True,
    base: Sequence[str] | None = None,
) -> list[dict[str, object]]:
    base = list(base) if base is not None else take_sentences(per_register + 600, seed=SEED + 1)
    rows: list[dict[str, object]] = []
    for register, profile in REGISTERS.items():
        bodies: list[dict[str, object]] = []
        for sentence in base:
            body = _expand_contractions(sentence) if profile["expand"] else _contract(sentence)
            if not invariant(sentence, body, min_ratio=0.9, max_ratio=1.3):
                continue
            identifier = _id("vibe", len(rows) + len(bodies) + 1)
            bodies.append(
                {
                    "id": identifier,
                    "input": sentence,
                    "output": body,
                    "register": register,
                    "split": split_name(identifier),
                }
            )
        if entailment:
            bodies, report = filter_rows(bodies, bidirectional=True, limit=per_register)
            append_report(f"vibe:{register}", report)
            for row in bodies:
                row["entailment"]["scope"] = "propositional body; register marker applied after"
        candidates: list[dict[str, object]] = []
        for body_row in bodies:
            sentence = str(body_row["input"])
            body = str(body_row["output"])
            opener = _pick(profile["openers"], register + sentence)
            rewritten = f"{opener} {body}"
            emoji = profile["emoji"]
            if emoji:
                rewritten = f"{rewritten} {_pick(emoji, sentence + register)}"
            identifier = _id("vibe", len(rows) + len(candidates) + 1)
            candidates.append(
                {
                    "id": identifier,
                    "input": sentence,
                    "output": rewritten,
                    "register": register,
                    "control": f"<VIBE:{register.upper()}>",
                    "emoji_policy": "yes" if emoji else "none",
                    "entailment": body_row.get("entailment"),
                    "split": split_name(identifier),
                }
            )
        if len(candidates) < per_register:
            raise RuntimeError(
                f"only {len(candidates)} VIBE rows for {register}, wanted {per_register}"
            )
        rows.extend(candidates[:per_register])
    for index, row in enumerate(rows, start=1):
        row["id"] = _id("vibe", index)
        row["split"] = split_name(row["id"])
    return rows


def _tone_body(tone: dict[str, object], sentence: str) -> str:
    style = tone["style"]
    return _expand_contractions(sentence) if int(style["formality"]) >= 4 else _contract(sentence)


def _tone_transform(tone: dict[str, object], sentence: str) -> str:
    style = tone["style"]
    generation = tone["generation"]
    rewritten = _tone_body(tone, sentence)
    opener = _pick(generation["openers"], str(tone["key"]) + sentence)
    rewritten = f"{opener} {rewritten}"
    closer = generation.get("closers") or []
    if closer and stable_int(sentence) % 3 == 0:
        candidate = f"{rewritten} {_pick(closer, sentence + str(tone['key']))}"
        if len(candidate.split()) <= 2.2 * len(sentence.split()):
            rewritten = candidate
    if style["caps"] == "lower":
        rewritten = _lowercase_except_entities(rewritten)
    candidates = generation.get("emoji_candidates") or []
    if (
        candidates
        and style["emoji"] in {"yes", "low"}
        and (style["emoji"] == "yes" or stable_int(rewritten) % 2 == 0)
    ):
        rewritten = f"{rewritten} {_pick(candidates, rewritten)}"
    return rewritten


def build_tone(
    per_tone: int = 4_000,
    *,
    entailment: bool = True,
    base: Sequence[str] | None = None,
) -> list[dict[str, object]]:
    catalog = load_catalog()
    base = list(base) if base is not None else take_sentences(per_tone + 2_000, seed=SEED + 2)
    rows: list[dict[str, object]] = []
    for tone in catalog["tones"]:
        bodies: list[dict[str, object]] = []
        for sentence in base:
            if tone["key"] == "naughty" and _naughty_blocked(sentence):
                continue
            body = _tone_body(tone, sentence)
            if not invariant(sentence, body, min_ratio=0.9, max_ratio=1.3):
                continue
            identifier = _id("tone", len(rows) + len(bodies) + 1)
            bodies.append(
                {"id": identifier, "input": sentence, "output": body, "tone": tone["key"]}
            )
        if entailment:
            bodies, report = filter_rows(bodies, bidirectional=False, limit=per_tone)
            append_report(f"tone:{tone['key']}", report)
        candidates: list[dict[str, object]] = []
        for body_row in bodies:
            sentence = str(body_row["input"])
            rewritten = _tone_transform(tone, sentence)
            if rewritten == sentence:
                continue
            identifier = _id("tone", len(rows) + len(candidates) + 1)
            entailment_record = dict(body_row.get("entailment") or {})
            entailment_record["scope"] = "propositional body; status marker applied after"
            candidates.append(
                {
                    "id": identifier,
                    "input": sentence,
                    "output": rewritten,
                    "tone": tone["key"],
                    "tone_id": tone["control_id"],
                    "control": tone_control_name(str(tone["key"])),
                    "group": tone["group"],
                    "style": tone["style"],
                    "entailment": entailment_record,
                    "filters": {"invariance_proxy": True, "entailment_head": "P2"},
                    "split": split_name(identifier),
                }
            )
        if len(candidates) < per_tone:
            raise RuntimeError(
                f"only {len(candidates)} pairs for tone {tone['key']}, wanted {per_tone}"
            )
        rows.extend(candidates[:per_tone])
    for index, row in enumerate(rows, start=1):
        row["id"] = _id("tone", index)
        row["split"] = split_name(row["id"])
    return rows


def build_tone_eval(
    per_tone: int = 100,
    *,
    entailment: bool = True,
    base: Sequence[str] | None = None,
) -> list[dict[str, object]]:
    """Held-out 100 per tone, from a different seed and never used for training."""

    catalog = load_catalog()
    base = list(base) if base is not None else take_sentences(per_tone + 500, seed=SEED + 9)
    rows: list[dict[str, object]] = []
    for tone in catalog["tones"]:
        bodies: list[dict[str, object]] = []
        for sentence in base:
            if tone["key"] == "naughty" and _naughty_blocked(sentence):
                continue
            body = _tone_body(tone, sentence)
            if not invariant(sentence, body, min_ratio=0.9, max_ratio=1.3):
                continue
            identifier = _id("tone-eval", len(rows) + len(bodies) + 1)
            bodies.append(
                {"id": identifier, "input": sentence, "output": body, "tone": tone["key"]}
            )
        if entailment:
            bodies, report = filter_rows(bodies, bidirectional=False, limit=per_tone)
            append_report(f"tone-eval:{tone['key']}", report)
        candidates: list[dict[str, object]] = []
        for body_row in bodies:
            sentence = str(body_row["input"])
            rewritten = _tone_transform(tone, sentence)
            if rewritten == sentence:
                continue
            identifier = _id("tone-eval", len(rows) + len(candidates) + 1)
            entailment_record = dict(body_row.get("entailment") or {})
            entailment_record["scope"] = "propositional body; status marker applied after"
            candidates.append(
                {
                    "id": identifier,
                    "input": sentence,
                    "output": rewritten,
                    "tone": tone["key"],
                    "tone_id": tone["control_id"],
                    "control": tone_control_name(str(tone["key"])),
                    "group": tone["group"],
                    "style": tone["style"],
                    "entailment": entailment_record,
                    "dedup_text": f"{sentence}|{tone['key']}|{rewritten}",
                    "split": "eval",
                }
            )
        if len(candidates) < per_tone:
            raise RuntimeError(
                f"only {len(candidates)} eval pairs for tone {tone['key']}, wanted {per_tone}"
            )
        rows.extend(candidates[:per_tone])
    for index, row in enumerate(rows, start=1):
        row["id"] = _id("tone-eval", index)
    return rows


POSITIVE = {"love", "great", "happy", "excited", "thanks", "good", "amazing", "proud", "fun"}
NEGATIVE = {"sad", "sorry", "angry", "tired", "hate", "bad", "awful", "grief", "worried"}
POSITIVE_EMOJI = ["😊", "❤", "🎉", "🙌", "✨"]
NEGATIVE_EMOJI = ["😢", "😔", "💔", "🥺"]
MISMATCH = ["😂", "🍕", "🔥", "🎮", "🏆"]


def build_emoji(
    target_rows: int = 10_000, *, base: Sequence[str] | None = None
) -> list[dict[str, object]]:
    base = list(base) if base is not None else take_sentences(target_rows * 10, seed=SEED + 3)
    rows: list[dict[str, object]] = []
    for _index, sentence in enumerate(base):
        lowered = sentence.lower()
        if any(word in lowered for word in POSITIVE):
            appropriate = _pick(POSITIVE_EMOJI, sentence)
            wrong = _pick(MISMATCH, sentence)
        elif any(word in lowered for word in NEGATIVE):
            appropriate = _pick(NEGATIVE_EMOJI, sentence)
            wrong = _pick(MISMATCH, sentence)
        else:
            continue
        for label, emoji in (("appropriate", appropriate), ("inappropriate", wrong)):
            identifier = _id("emoji", len(rows) + 1)
            rows.append(
                {
                    "id": identifier,
                    "input": sentence,
                    "emoji": emoji,
                    "position": "end",
                    "label": label,
                    "dedup_text": f"{sentence}|{label}",
                    "split": split_name(identifier),
                }
            )
            if len(rows) >= target_rows:
                return rows
    return rows


def build_learn(
    gec_rows: Sequence[dict[str, object]], slang_rows: int = 400
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for row in gec_rows:
        category = BY_ID[str(row["category"])]
        identifier = _id("learn", len(rows) + 1)
        rows.append(
            {
                "id": identifier,
                "input": row["input"],
                "target": category.learn_tip,
                "category": category.id,
                "colour": category.colour,
                "source": "gec",
                "dedup_text": f"{row['input']}|{category.id}",
                "split": split_name(identifier),
            }
        )
    for entry in load_slang()[:slang_rows]:
        identifier = _id("learn", len(rows) + 1)
        rows.append(
            {
                "id": identifier,
                "input": entry["senses"][0]["example"],
                "target": entry["learn_explanation"],
                "category": "slang",
                "colour": "violet",
                "source": "slang",
                "dedup_text": f"{entry['senses'][0]['example']}|slang|{entry['term']}",
                "split": split_name(identifier),
            }
        )
    return rows


def split_counts(rows: Sequence[dict[str, object]]) -> dict[str, int]:
    counts = {"train": 0, "dev": 0, "test": 0, "eval": 0}
    for row in rows:
        counts[str(row["split"])] += 1
    return counts


def dataset_path(name: str) -> Path:
    return SYNTHETIC / f"{name}.jsonl"


def build_dataset(
    name: str,
    rows: list[dict[str, object]],
    *,
    group_field: str | None,
    card: str,
    text_field: str = "output",
    directory: Path = SYNTHETIC,
) -> dict[str, object]:
    """Dedupe, contamination-filter, write and describe one dataset."""

    rows, dedup = deduplicate(rows, text_field=text_field, group_field=group_field)
    rows, contamination_report = contamination(rows, _EVAL_GRAMS)
    target = _write_rows(name, rows, directory)
    return {
        "name": name,
        "card": card,
        "path": target.relative_to(PROJECT_ROOT).as_posix(),
        "rows": len(rows),
        "bytes": target.stat().st_size,
        "sha256": _sha256(target),
        "splits": split_counts(rows),
        "dedup": dedup.__dict__,
        "contamination": contamination_report,
        "seed": SEED,
    }


_EVAL_GRAMS: set[int] = set()


def ensure_eval_grams() -> None:
    global _EVAL_GRAMS
    if not _EVAL_GRAMS:
        _EVAL_GRAMS = eval_gram_set() | real_eval_gram_set()


def build_all(
    *,
    gec_rows: int = 50_000,
    vibe_per_register: int = 2_000,
    tone_per_tone: int = 4_000,
    tone_eval_per_tone: int = 100,
    entailment: bool = True,
) -> dict[str, object]:
    ensure_eval_grams()
    gec = build_gec(gec_rows)
    vibe = build_vibe(vibe_per_register, entailment=entailment)
    tone = build_tone(tone_per_tone, entailment=entailment)
    tone_eval = build_tone_eval(tone_eval_per_tone, entailment=entailment)
    emoji = build_emoji(5_000)
    learn = build_learn(gec, slang_rows=400)
    return {
        "synthetic_gec": build_dataset(
            "synthetic_gec", gec, group_field="category", card="data/cards/synthetic_gec.md"
        ),
        "vibe": build_dataset("vibe", vibe, group_field="register", card="data/cards/vibe.md"),
        "tone": build_dataset("tone", tone, group_field="tone", card="data/cards/tone.md"),
        "emoji": build_dataset(
            "emoji", emoji, group_field="label", card="data/cards/emoji.md", text_field="dedup_text"
        ),
        "learn": build_dataset(
            "learn",
            learn,
            group_field="source",
            card="data/cards/learn.md",
            text_field="dedup_text",
        ),
        "tone_eval": build_dataset(
            "tone_eval",
            tone_eval,
            group_field="tone",
            card="data/cards/tone_eval.md",
            text_field="dedup_text",
            directory=EVAL_DIR,
        ),
    }
