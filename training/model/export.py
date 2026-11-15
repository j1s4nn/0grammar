"""ONNX export stubs for the three P2 graphs (opset 17)."""

from __future__ import annotations

from pathlib import Path

import torch
from torch import Tensor, nn

from .config import ModelConfig
from .model import ZeroGrammarModel


class EncoderExport(nn.Module):
    def __init__(self, model: ZeroGrammarModel) -> None:
        super().__init__()
        self.model = model

    def forward(self, input_ids: Tensor, attention_mask: Tensor, task_id: Tensor):
        out = self.model.forward_encoder(input_ids, attention_mask, task_id)
        return (
            out["hidden"],
            out["pooled"],
            out["edit_logits"],
            out["err_prob"],
            out["spell_logits"],
            out["fullform_logits"],
            out["namecase_logits"],
            out["vibe_logits"],
            out["topic_logits"],
            out["tense_logits"],
            out["phrase_logits"],
            out["tone_logits"],
        )


class DecoderPrefillExport(nn.Module):
    def __init__(self, model: ZeroGrammarModel) -> None:
        super().__init__()
        self.model = model

    def forward(self, encoder_hidden: Tensor, encoder_mask: Tensor):
        return self.model.decoder_prefill(encoder_hidden, encoder_mask)


class DecoderStepExport(nn.Module):
    def __init__(self, model: ZeroGrammarModel) -> None:
        super().__init__()
        self.model = model

    def forward(
        self,
        input_ids: Tensor,
        self_k: Tensor,
        self_v: Tensor,
        cross_k: Tensor,
        cross_v: Tensor,
        position: Tensor,
    ):
        logits, next_k, next_v = self.model.decoder_step(
            input_ids, self_k, self_v, cross_k, cross_v, position
        )
        logits = logits + position.sum().to(logits.dtype) * 0.0
        return logits, next_k.half(), next_v.half()


def export_encoder(model: ZeroGrammarModel, path: Path, *, batch: int = 2, seq: int = 8) -> Path:
    wrapper = EncoderExport(model).eval()
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(
        wrapper,
        (
            torch.randint(0, model.config.vocab_size, (batch, seq)),
            torch.ones(batch, seq, dtype=torch.long),
            torch.zeros(batch, dtype=torch.long),
        ),
        str(path),
        input_names=["input_ids", "attention_mask", "task_id"],
        output_names=[
            "hidden",
            "pooled",
            "edit_logits",
            "err_prob",
            "spell_logits",
            "fullform_logits",
            "namecase_logits",
            "vibe_logits",
            "topic_logits",
            "tense_logits",
            "phrase_logits",
            "tone_logits",
        ],
        dynamic_axes={
            "input_ids": {0: "B", 1: "S"},
            "attention_mask": {0: "B", 1: "S"},
            "task_id": {0: "B"},
            "hidden": {0: "B", 1: "S"},
            "pooled": {0: "B"},
            "edit_logits": {0: "B", 1: "S"},
            "err_prob": {0: "B", 1: "S"},
            "spell_logits": {0: "B", 1: "S"},
            "fullform_logits": {0: "B", 1: "S"},
            "namecase_logits": {0: "B", 1: "S"},
            "vibe_logits": {0: "B"},
            "topic_logits": {0: "B"},
            "tense_logits": {0: "B", 1: "S"},
            "phrase_logits": {0: "B", 1: "S"},
            "tone_logits": {0: "B"},
        },
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )
    return path


def export_decoder_prefill(
    model: ZeroGrammarModel, path: Path, *, batch: int = 2, seq: int = 8
) -> Path:
    wrapper = DecoderPrefillExport(model).eval()
    path.parent.mkdir(parents=True, exist_ok=True)
    hidden = torch.randn(batch, seq, model.config.d_model, dtype=torch.float32)
    mask = torch.ones(batch, seq, dtype=torch.long)
    torch.onnx.export(
        wrapper,
        (hidden, mask),
        str(path),
        input_names=["encoder_hidden", "encoder_mask"],
        output_names=["cross_k", "cross_v"],
        dynamic_axes={
            "encoder_hidden": {0: "B", 1: "S"},
            "encoder_mask": {0: "B", 1: "S"},
            "cross_k": {1: "B", 3: "S"},
            "cross_v": {1: "B", 3: "S"},
        },
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )
    return path


def export_decoder_step(
    model: ZeroGrammarModel,
    path: Path,
    *,
    batch: int = 1,
    past: int = 3,
    seq: int = 6,
) -> Path:
    """Stub export; dynamic position scheduling lands in P4.

    PyTorch needs a Python integer for the RoPE slice, so the exported graph bakes position 0.
    The tensor contract and cache shapes are exercised here; P4 replaces the slice with an ONNX
    Gather on a precomputed table.
    """

    wrapper = DecoderStepExport(model).eval()
    path.parent.mkdir(parents=True, exist_ok=True)
    self_k = torch.zeros(2, batch, 4, past, 64, dtype=torch.float16)
    self_v = torch.zeros(2, batch, 4, past, 64, dtype=torch.float16)
    cross_k = torch.zeros(2, batch, 4, seq, 64, dtype=torch.float16)
    cross_v = torch.zeros(2, batch, 4, seq, 64, dtype=torch.float16)
    torch.onnx.export(
        wrapper,
        (
            torch.zeros(batch, 1, dtype=torch.long),
            self_k,
            self_v,
            cross_k,
            cross_v,
            torch.zeros(batch, 1, dtype=torch.long),
        ),
        str(path),
        input_names=["input_ids", "self_k", "self_v", "cross_k", "cross_v", "position"],
        output_names=["logits", "self_k_out", "self_v_out"],
        dynamic_axes={
            "input_ids": {0: "B"},
            "self_k": {1: "B", 3: "P"},
            "self_v": {1: "B", 3: "P"},
            "cross_k": {1: "B", 3: "S"},
            "cross_v": {1: "B", 3: "S"},
            "position": {0: "B"},
            "logits": {0: "B"},
            "self_k_out": {1: "B", 3: "Pplus1"},
            "self_v_out": {1: "B", 3: "Pplus1"},
        },
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )
    return path


def export_all(
    model: ZeroGrammarModel, directory: Path, config: ModelConfig | None = None
) -> dict[str, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    return {
        "encoder": export_encoder(model, directory / "encoder.onnx"),
        "decoder_prefill": export_decoder_prefill(model, directory / "decoder_prefill.onnx"),
        "decoder_step": export_decoder_step(model, directory / "decoder_step.onnx"),
    }
