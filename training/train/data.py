"""Streaming pre-train batches: masked encoder input and copy decoder target."""

from __future__ import annotations

import random
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

import torch
from torch import Tensor

from ..datasets.wikipedia import iter_text
from ..tokenizer.normalise import normalise
from ..tokenizer.runtime import ZeroGrammarTokenizer
from ..tokenizer.spec import control_id

PAD = control_id("<pad>") or 0
BOS = control_id("<bos>") or 1
UNK = control_id("<unk>") or 3


@dataclass
class Batch:
    input_ids: Tensor
    attention_mask: Tensor
    task_id: Tensor
    decoder_input_ids: Tensor
    labels: Tensor
    original_ids: Tensor


def iter_text_lines(shards: int, max_lines: int | None = None) -> Iterator[str]:
    lines = 0
    for document in iter_text(range(shards)):
        for line in document.splitlines():
            line = normalise(line)
            if len(line) < 24:
                continue
            yield line
            lines += 1
            if max_lines is not None and lines >= max_lines:
                return


class PretrainBatcher:
    def __init__(
        self,
        tokenizer: ZeroGrammarTokenizer,
        *,
        shards: int,
        seq_len: int,
        batch_size: int,
        mask_probability: float = 0.15,
        seed: int = 20261115,
        max_lines: int | None = None,
        task_id: int = 0,
    ) -> None:
        self.tokenizer = tokenizer
        self.lines = iter_text_lines(shards, max_lines)
        self.seq_len = seq_len
        self.batch_size = batch_size
        self.mask_probability = mask_probability
        self.rng = random.Random(seed)
        self.task_id = task_id
        self._buffer: list[str] = []

    def _fill(self) -> None:
        while len(self._buffer) < self.batch_size:
            try:
                self._buffer.append(next(self.lines))
            except StopIteration:
                break

    def batch(self) -> Batch | None:
        self._fill()
        if not self._buffer:
            return None
        lines, self._buffer = self._buffer[: self.batch_size], self._buffer[self.batch_size :]
        encodings = self.tokenizer.raw.encode_batch(
            [self.tokenizer.prepare(line) for line in lines],
            add_special_tokens=False,
        )
        rows = [encoding.ids[: self.seq_len] for encoding in encodings]
        width = max(len(row) for row in rows)
        original = torch.full((len(rows), width), PAD, dtype=torch.long)
        for index, row in enumerate(rows):
            original[index, : len(row)] = torch.tensor(row, dtype=torch.long)
        attention = (original != PAD).long()
        corrupt = original.clone()
        mask = (
            torch.rand(
                corrupt.shape, generator=torch.Generator().manual_seed(self.rng.randrange(1 << 30))
            )
            < self.mask_probability
        ) & attention.bool()
        corrupt[mask] = UNK
        decoder_input = torch.full_like(original, PAD)
        decoder_input[:, 0] = BOS
        decoder_input[:, 1:] = original[:, :-1]
        labels = original.clone()
        labels[labels == PAD] = -100
        return Batch(
            input_ids=corrupt,
            attention_mask=attention,
            task_id=torch.full((len(rows),), self.task_id, dtype=torch.long),
            decoder_input_ids=decoder_input,
            labels=labels,
            original_ids=original,
        )


def move(batch: Batch, device: torch.device) -> Batch:
    return Batch(
        input_ids=batch.input_ids.to(device),
        attention_mask=batch.attention_mask.to(device),
        task_id=batch.task_id.to(device),
        decoder_input_ids=batch.decoder_input_ids.to(device),
        labels=batch.labels.to(device),
        original_ids=batch.original_ids.to(device),
    )


def cycle(batcher: PretrainBatcher) -> Iterable[Batch]:
    while True:
        batch = batcher.batch()
        if batch is None:
            return
        yield batch
