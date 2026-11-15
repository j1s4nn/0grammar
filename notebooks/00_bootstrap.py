"""0grammar - Colab bootstrap smoke test.

Run from WSL:

    colab run --gpu A100 notebooks/00_bootstrap.py --keep
    colab new -s og-train --gpu A100
    colab exec -s og-train -f notebooks/00_bootstrap.py

Verifies: accelerator, host resources, torch/CUDA, and that /content is writable.
This is a P0 connectivity proof, not the training pipeline.
"""

import os
import platform
import subprocess
import sys


def sh(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def main() -> int:
    print("== 0grammar bootstrap ==")
    print("python", sys.version.split()[0])
    print("host", platform.node())

    gpu = sh("nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv,noheader")
    print("gpu", gpu or "NONE")
    if not gpu:
        print("RESULT no_gpu")
        return 2

    print("cpus", os.cpu_count())
    print("ram_gb", round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, 1))

    try:
        import torch

        print("torch", torch.__version__, "cuda", torch.version.cuda)
        print("cuda_available", torch.cuda.is_available())
        print("device_count", torch.cuda.device_count())
        print("bf16", torch.cuda.is_bf16_supported())
        if torch.cuda.is_available():
            free, total = torch.cuda.mem_get_info()
            print("vram_free_gb", round(free / 1e9, 1), "vram_total_gb", round(total / 1e9, 1))
    except Exception as exc:  # pragma: no cover - remote environment
        print("torch_error", exc)

    probe = "/content/.og_bootstrap"
    with open(probe, "w", encoding="utf-8") as fh:
        fh.write("ok")
    print("writable_content", os.path.exists(probe))
    print("disk", sh("df -h /content | tail -1"))
    print("RESULT ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
