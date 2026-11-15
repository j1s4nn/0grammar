"""Atomic 500-step checkpoints with rolling and milestone retention."""

from __future__ import annotations

import json
import os
import random
from pathlib import Path

import numpy as np
import torch
from torch import nn


def save(
    directory: Path,
    *,
    step: int,
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    config: dict[str, object],
    loss: float,
    milestone_every: int = 5_000,
    keep_last: int = 3,
) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "step": step,
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "config": config,
        "loss": loss,
        "python_rng": random.getstate(),
        "numpy_rng": np.random.get_state(),
        "torch_rng": torch.get_rng_state(),
        "cuda_rng": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None,
    }
    temporary = directory / "latest.pt.tmp"
    latest = directory / "latest.pt"
    torch.save(payload, temporary)
    os.replace(temporary, latest)

    history = sorted(directory.glob("step-*.pt"), key=lambda path: int(path.stem.split("-")[1]))
    for old in history[: max(0, len(history) - keep_last)]:
        old.unlink(missing_ok=True)
    if step % milestone_every == 0:
        milestone = directory / f"step-{step:07d}.pt"
        if not milestone.exists():
            os.replace(latest, milestone)
            torch.save(payload, latest)
    (directory / "state.json").write_text(
        json.dumps({"step": step, "loss": loss, "latest": str(latest)}, indent=2) + "\n",
        encoding="utf-8",
    )
    return latest


def load(
    directory: Path, *, model: nn.Module, optimizer: torch.optim.Optimizer | None = None
) -> dict[str, object]:
    path = directory / "latest.pt"
    if not path.exists():
        return {"step": 0, "loss": None, "resumed": False}
    payload = torch.load(path, map_location="cpu", weights_only=False)
    model.load_state_dict(payload["model"])
    if optimizer is not None and "optimizer" in payload:
        optimizer.load_state_dict(payload["optimizer"])
    random.setstate(payload["python_rng"])
    np.random.set_state(payload["numpy_rng"])
    torch.set_rng_state(payload["torch_rng"])
    if payload.get("cuda_rng") and torch.cuda.is_available():
        torch.cuda.set_rng_state_all(payload["cuda_rng"])
    return {
        "step": int(payload["step"]),
        "loss": payload.get("loss"),
        "resumed": True,
        "config": payload.get("config"),
    }
