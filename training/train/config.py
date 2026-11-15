"""Training configuration and deterministic seeds."""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch


@dataclass
class TrainConfig:
    batch_size: int = 32
    grad_accum: int = 4
    seq_len: int = 256
    lr: float = 3e-4
    weight_decay: float = 0.1
    warmup_steps: int = 2_000
    max_steps: int = 200_000
    max_hours: float = 18.0
    checkpoint_every: int = 500
    milestone_every: int = 5_000
    log_every: int = 10
    mask_probability: float = 0.15
    bf16: bool = True
    num_workers: int = 0
    out_dir: str = "data/train"
    resume: bool = True
    seed: int = 20261115
    wikipedia_shards: int = 21
    max_lines: int | None = None
    keepalive_seconds: int = 60
    hf_repo: str | None = None
    hf_token_env: str = "HF_TOKEN"

    def save(self) -> dict[str, object]:
        return asdict(self)


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def resolve_out(config: TrainConfig) -> Path:
    path = Path(config.out_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path
