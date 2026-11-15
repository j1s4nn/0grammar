"""Atomic 500-step checkpoints with rolling and milestone retention."""

from __future__ import annotations

import json
import os
import queue
import random
import shutil
import threading
from pathlib import Path

import numpy as np
import torch
from torch import nn

HF_REPO_DEFAULT = None
_UPLOAD_QUEUE: queue.Queue[tuple[Path, str, str]] = queue.Queue(maxsize=1)
_UPLOAD_WORKER: threading.Thread | None = None


def _worker() -> None:
    while True:
        path, repo, token_env = _UPLOAD_QUEUE.get()
        try:
            upload_milestone(path, repo, token_env)
        finally:
            _UPLOAD_QUEUE.task_done()


def enqueue_upload(path: Path, repo: str, token_env: str = "HF_TOKEN") -> None:
    """Never block training on a 100 MB upload; keep only the newest pending snapshot."""
    global _UPLOAD_WORKER
    if _UPLOAD_WORKER is None or not _UPLOAD_WORKER.is_alive():
        _UPLOAD_WORKER = threading.Thread(target=_worker, daemon=True)
        _UPLOAD_WORKER.start()
    try:
        _UPLOAD_QUEUE.put_nowait((path, repo, token_env))
    except queue.Full:
        try:
            _UPLOAD_QUEUE.get_nowait()
            _UPLOAD_QUEUE.task_done()
        except queue.Empty:
            pass
        _UPLOAD_QUEUE.put_nowait((path, repo, token_env))


def upload_milestone(path: Path, repo: str, token_env: str = "HF_TOKEN") -> bool:
    """Upload a milestone beside the run; failures never kill training."""
    try:
        import os as _os

        from huggingface_hub import HfApi

        token = _os.environ.get(token_env)
        if not token:
            return False
        HfApi(token=token).upload_file(
            path_or_fileobj=str(path),
            path_in_repo=f"p3/{path.name}",
            repo_id=repo,
            repo_type="model",
        )
        return True
    except Exception:  # noqa: BLE001
        return False


def restore_milestone(
    directory: Path, repo: str, token_env: str = "HF_TOKEN"
) -> dict[str, object] | None:
    """Download the newest milestone from HF when the VM has no latest.pt."""
    try:
        import os as _os

        from huggingface_hub import HfApi, hf_hub_download

        token = _os.environ.get(token_env)
        if not token:
            return None
        files = HfApi(token=token).list_repo_files(repo_id=repo, repo_type="model")
        milestones = sorted(
            name for name in files if name.startswith("p3/step-") and name.endswith(".pt")
        )
        if not milestones:
            return None
        name = milestones[-1]
        local = hf_hub_download(repo_id=repo, filename=name, repo_type="model", token=token)
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / "latest.pt"
        shutil.copyfile(local, target)
        return {"restored": name, "path": str(target)}
    except Exception:  # noqa: BLE001
        return None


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
    hf_repo: str | None = None,
    hf_token_env: str = "HF_TOKEN",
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
        if hf_repo:
            enqueue_upload(milestone, hf_repo, hf_token_env)
    # Light model-only snapshot: survives a VM loss with at most one checkpoint interval.
    light = {
        "step": step,
        "loss": loss,
        "config": config,
        "model": {key: value.detach().half() for key, value in model.state_dict().items()},
        "light": True,
    }
    light_path = directory / f"latest_model_{step:07d}.pt"
    light_tmp = directory / f"latest_model_{step:07d}.pt.tmp"
    for old_light in sorted(directory.glob("latest_model_*.pt"))[:-2]:
        old_light.unlink(missing_ok=True)
    torch.save(light, light_tmp)
    os.replace(light_tmp, light_path)
    if hf_repo:
        enqueue_upload(light_path, hf_repo, hf_token_env)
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
    if "python_rng" in payload:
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
