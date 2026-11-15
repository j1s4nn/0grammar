"""8-minute keepalive for long Colab runs.

Colab drops idle kernels and the CLI is fire-and-forget, so a training job must both ping
the runtime and persist enough state to resume without losing more than one interval.

Run inside an existing session:

    colab new -s og-train --gpu A100
    colab exec -s og-train -f notebooks/keepalive.py

The heartbeat file is written to /content/keepalive.json and is safe to read at any time.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone

INTERVAL_SECONDS = 8 * 60


def _gpu_state() -> dict[str, object]:
    try:
        import torch

        if not torch.cuda.is_available():
            return {"available": False}
        free, total = torch.cuda.mem_get_info()
        return {
            "available": True,
            "name": torch.cuda.get_device_name(0),
            "free_gb": round(free / 1e9, 2),
            "total_gb": round(total / 1e9, 2),
            "allocated_gb": round(torch.cuda.memory_allocated() / 1e9, 2),
        }
    except Exception:  # noqa: BLE001 - keepalive must never crash the job
        return {"available": False}


def beat(path: str, step: int = 0, note: str = "") -> dict[str, object]:
    payload: dict[str, object] = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "pid": os.getpid(),
        "step": step,
        "note": note,
        "gpu": _gpu_state(),
    }
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    return payload


def run(path: str, minutes: int, step: int) -> None:
    deadline = time.monotonic() + minutes * 60
    while True:
        payload = beat(path, step=step, note="keepalive")
        print(json.dumps(payload), flush=True)
        if time.monotonic() + INTERVAL_SECONDS >= deadline:
            break
        time.sleep(INTERVAL_SECONDS)


def main() -> int:
    parser = argparse.ArgumentParser(description="Colab 8-minute keepalive")
    parser.add_argument("--path", default="/content/keepalive.json")
    parser.add_argument("--minutes", type=int, default=30)
    parser.add_argument("--step", type=int, default=0)
    args = parser.parse_args()
    run(args.path, args.minutes, args.step)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
