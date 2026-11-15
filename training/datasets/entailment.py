"""Distilled NLI filter for VIBE and TONE meaning preservation.

P1 uses a small cross-encoder NLI model (MiniLM2-L6-H768, ~91 MB) on CPU. It is a real entailment
model, not the invariance proxy used in the first build. The distilled 8 M head that ships in the
app is trained in P2; this filter and that head must agree on the eval split before release.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

MODEL_NAME = "cross-encoder/nli-MiniLM2-L6-H768"
DEFAULT_THRESHOLD = 0.5
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT = PROJECT_ROOT / "audit" / "metrics" / "P1_entailment_filter.json"


class NliScorer:
    """Lazy CPU cross-encoder scorer."""

    def __init__(self, model_name: str = MODEL_NAME, max_length: int = 128) -> None:
        self.model_name = model_name
        self.max_length = max_length
        self._tokenizer = None
        self._model = None
        self._torch = None
        self._entailment_index = 1

    def _load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        self._model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        self._model.to(self._device)
        self._model.eval()
        labels = self._model.config.id2label
        self._entailment_index = next(
            index for index, label in labels.items() if str(label).lower() == "entailment"
        )

    def score_pairs(self, pairs: Sequence[tuple[str, str]], batch_size: int = 128) -> list[float]:
        self._load()
        assert self._torch is not None and self._tokenizer is not None and self._model is not None
        scores: list[float] = []
        with self._torch.inference_mode():
            for start in range(0, len(pairs), batch_size):
                batch = pairs[start : start + batch_size]
                encoded = self._tokenizer(
                    [premise for premise, _hypothesis in batch],
                    [hypothesis for _premise, hypothesis in batch],
                    padding=True,
                    truncation=True,
                    max_length=self.max_length,
                    return_tensors="pt",
                )
                encoded = {key: value.to(self._device) for key, value in encoded.items()}
                logits = self._model(**encoded).logits
                probs = self._torch.softmax(logits, dim=-1)[:, self._entailment_index]
                scores.extend(float(value) for value in probs)
        return scores

    def score_bidirectional(
        self, pairs: Sequence[tuple[str, str]], batch_size: int = 128
    ) -> list[float]:
        forward = self.score_pairs(pairs, batch_size=batch_size)
        backward = self.score_pairs([(b, a) for a, b in pairs], batch_size=batch_size)
        return [min(left, right) for left, right in zip(forward, backward, strict=True)]


_SCORER: NliScorer | None = None


def get_scorer() -> NliScorer:
    global _SCORER
    if _SCORER is None:
        _SCORER = NliScorer()
    return _SCORER


def filter_rows(
    rows: Sequence[dict[str, object]],
    *,
    threshold: float = DEFAULT_THRESHOLD,
    bidirectional: bool = False,
    limit: int | None = None,
    batch_size: int = 128,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    scorer = get_scorer()
    kept: list[dict[str, object]] = []
    rejected = 0
    scored = 0
    for start in range(0, len(rows), batch_size):
        batch = rows[start : start + batch_size]
        pairs = [(str(row["input"]), str(row["output"])) for row in batch]
        if bidirectional:
            forward = scorer.score_pairs(pairs, batch_size=batch_size)
            backward = scorer.score_pairs([(b, a) for a, b in pairs], batch_size=batch_size)
            scores = [min(left, right) for left, right in zip(forward, backward, strict=True)]
        else:
            scores = scorer.score_pairs(pairs, batch_size=batch_size)
        for row, score in zip(batch, scores, strict=True):
            row["entailment"] = {
                "model": MODEL_NAME,
                "score": round(score, 6),
                "bidirectional": bidirectional,
                "threshold": threshold,
            }
            if score >= threshold:
                kept.append(row)
            else:
                rejected += 1
            scored += 1
            if limit is not None and len(kept) >= limit:
                break
        if limit is not None and len(kept) >= limit:
            break
    report = {
        "model": MODEL_NAME,
        "pairs_scored": scored,
        "pairs_available": len(rows),
        "kept": len(kept),
        "rejected": rejected,
        "keep_rate": round(len(kept) / max(1, scored), 6),
        "threshold": threshold,
        "bidirectional": bidirectional,
        "early_stop_limit": limit,
    }
    return kept, report


def append_report(name: str, report: dict[str, object]) -> None:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[str, object] = {}
    if REPORT.exists():
        existing = json.loads(REPORT.read_text(encoding="utf-8"))
    existing[name] = report
    REPORT.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
