from __future__ import annotations

from pathlib import Path

import pytest
import torch
from training.model.export import export_decoder_prefill, export_decoder_step, export_encoder
from training.model.layers import apply_rope, rope_tables
from training.model.model import ZeroGrammarModel
from training.model.verifier import Verifier


@pytest.fixture(scope="module")
def model() -> ZeroGrammarModel:
    torch.manual_seed(20261115)
    return ZeroGrammarModel().eval()


def test_parameter_budget(model: ZeroGrammarModel) -> None:
    count = model.count_parameters()
    assert 49_000_000 <= count <= 51_000_000, count
    assert model.config.tone_classes == 20
    assert model.config.encoder_layers == 8
    assert model.config.decoder_layers == 2


def test_encoder_contract_shapes(model: ZeroGrammarModel) -> None:
    ids = torch.randint(0, model.config.vocab_size, (3, 11))
    mask = torch.ones(3, 11, dtype=torch.long)
    task = torch.tensor([0, 1, 3])
    with torch.no_grad():
        out = model.forward_encoder(ids, mask, task)
    assert out["hidden"].shape == (3, 11, 512)
    assert out["pooled"].shape == (3, 512)
    assert out["edit_logits"].shape == (3, 11, 8)
    assert out["err_prob"].shape == (3, 11, 1)
    assert out["tone_logits"].shape == (3, 20)
    assert out["vibe_logits"].shape == (3, 6)
    assert out["topic_logits"].shape == (3, 12)


def test_rope_is_relative() -> None:
    torch.manual_seed(3)
    q = torch.randn(1, 2, 4, 64)
    k = torch.randn(1, 2, 4, 64)
    cos, sin = rope_tables(8, 64, torch.device("cpu"))
    q0 = apply_rope(q, cos, sin, 0)
    k0 = apply_rope(k, cos, sin, 0)
    q1 = apply_rope(q, cos, sin, 1)
    k1 = apply_rope(k, cos, sin, 1)
    score0 = (q0 * k0).sum(-1)
    score1 = (q1 * k1).sum(-1)
    assert torch.allclose(score0, score1, atol=1e-5)


def test_causal_prefix_is_stable(model: ZeroGrammarModel) -> None:
    ids = torch.randint(0, 100, (1, 10))
    mask = torch.ones(1, 10, dtype=torch.long)
    with torch.no_grad():
        hidden = model.forward_encoder(ids, mask, torch.zeros(1, dtype=torch.long))["hidden"]
        cross_k, cross_v = model.decoder_prefill(hidden, mask)
        full = model.decoder_full(ids, cross_k, cross_v, mask)
        changed = ids.clone()
        changed[:, 6:] = 999
        changed_full = model.decoder_full(changed, cross_k, cross_v, mask)
    assert torch.allclose(full[:, :6], changed_full[:, :6], atol=1e-5)


def test_kv_cache_matches_full_forward(model: ZeroGrammarModel) -> None:
    torch.manual_seed(11)
    batch, seq = 2, 7
    ids = torch.randint(0, 1000, (batch, seq))
    mask = torch.ones(batch, seq, dtype=torch.long)
    with torch.no_grad():
        hidden = model.forward_encoder(ids, mask, torch.zeros(batch, dtype=torch.long))["hidden"]
        cross_k, cross_v = model.decoder_prefill(hidden, mask)
        full = model.decoder_full(ids, cross_k, cross_v, mask)
        self_k = torch.zeros(2, batch, 4, 0, 64, dtype=torch.float32)
        self_v = torch.zeros(2, batch, 4, 0, 64, dtype=torch.float32)
        step_logits: list[torch.Tensor] = []
        for position in range(seq):
            logits, self_k, self_v = model.decoder_step(
                ids[:, position : position + 1],
                self_k,
                self_v,
                cross_k,
                cross_v,
                torch.full((batch, 1), position, dtype=torch.long),
            )
            step_logits.append(logits)
        stacked = torch.cat(step_logits, dim=1)
    assert self_k.shape == (2, batch, 4, seq, 64)
    assert torch.allclose(full, stacked, atol=3e-4, rtol=1e-4)


def test_verifier_budget() -> None:
    verifier = Verifier()
    assert verifier.count_parameters() <= 8_000_000
    ids = torch.randint(0, 16_384, (2, 20))
    mask = torch.ones(2, 20, dtype=torch.long)
    assert verifier(ids, mask).shape == (2, 2)


def test_encoder_onnx_loads(model: ZeroGrammarModel, tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    from onnxruntime import InferenceSession

    path = export_encoder(model, tmp_path / "encoder.onnx", batch=2, seq=6)
    session = InferenceSession(str(path), providers=["CPUExecutionProvider"])
    ids = torch.randint(0, 16_384, (2, 6)).numpy()
    mask = torch.ones((2, 6), dtype=torch.int64).numpy()
    task = torch.zeros(2, dtype=torch.int64).numpy()
    outputs = session.run(None, {"input_ids": ids, "attention_mask": mask, "task_id": task})
    assert outputs[0].shape == (2, 6, 512)
    assert outputs[-1].shape == (2, 20)


def test_decoder_prefill_onnx_loads(model: ZeroGrammarModel, tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    from onnxruntime import InferenceSession

    path = export_decoder_prefill(model, tmp_path / "decoder_prefill.onnx", batch=2, seq=6)
    session = InferenceSession(str(path), providers=["CPUExecutionProvider"])
    hidden = torch.randn(2, 6, 512).numpy()
    mask = torch.ones((2, 6), dtype=torch.int64).numpy()
    outputs = session.run(None, {"encoder_hidden": hidden, "encoder_mask": mask})
    assert outputs[0].shape == (2, 2, 4, 6, 64)
    assert outputs[1].shape == (2, 2, 4, 6, 64)


def test_decoder_step_onnx_loads(model: ZeroGrammarModel, tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    from onnxruntime import InferenceSession

    past, seq = 3, 6
    path = export_decoder_step(model, tmp_path / "decoder_step.onnx", batch=1, past=past, seq=seq)
    session = InferenceSession(str(path), providers=["CPUExecutionProvider"])
    inputs = {
        "input_ids": torch.zeros((1, 1), dtype=torch.long).numpy(),
        "self_k": torch.zeros((2, 1, 4, past, 64), dtype=torch.float16).numpy(),
        "self_v": torch.zeros((2, 1, 4, past, 64), dtype=torch.float16).numpy(),
        "cross_k": torch.zeros((2, 1, 4, seq, 64), dtype=torch.float16).numpy(),
        "cross_v": torch.zeros((2, 1, 4, seq, 64), dtype=torch.float16).numpy(),
        "position": torch.zeros((1, 1), dtype=torch.long).numpy(),
    }
    outputs = session.run(None, inputs)
    assert outputs[0].shape == (1, 1, 16_384)
    assert outputs[1].shape == (2, 1, 4, past + 1, 64)
    assert outputs[2].shape == (2, 1, 4, past + 1, 64)
