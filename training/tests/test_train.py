from __future__ import annotations

import torch
from torch import nn
from training.train.checkpoint import load, save
from training.train.config import TrainConfig
from training.train.pretrain import lr_lambda


def test_lr_schedule_warms_up_and_decays() -> None:
    assert lr_lambda(0, 10, 100) == 0.0
    assert 0.0 < lr_lambda(5, 10, 100) < 1.0
    assert lr_lambda(100, 10, 100) == 0.0
    assert lr_lambda(55, 10, 100) < lr_lambda(20, 10, 100)


def test_checkpoint_roundtrip(tmp_path) -> None:
    model = nn.Linear(4, 4)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    config = TrainConfig(max_steps=10).save()
    with torch.no_grad():
        model.weight.fill_(3.0)
    path = save(
        tmp_path,
        step=2,
        model=model,
        optimizer=optimizer,
        config=config,
        loss=1.5,
        milestone_every=100,
    )
    assert path.exists()
    restored = nn.Linear(4, 4)
    state = load(tmp_path, model=restored, optimizer=optimizer)
    assert state["step"] == 2
    assert torch.allclose(restored.weight, model.weight)


def test_smoke_config_is_small() -> None:
    config = TrainConfig(batch_size=2, seq_len=64, max_steps=6)
    assert config.batch_size * config.seq_len < 1_000
