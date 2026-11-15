# Environment — verified snapshot

Snapshot date: **2026-11-15**. This file records what was true at that moment. Re-verify before
starting any phase that depends on it; do not treat these values as permanent.

## 1. Local machine

| Item | Value | Verified how |
|---|---|---|
| Workspace | `C:\Users\jisan\OneDrive\Desktop\Extra\0grammar` | shell |
| WSL | Ubuntu, WSL2, workspace at `/mnt/c/...` | `wsl --status` |
| git | 2.55.0.windows.3 | `git --version` |
| gh | 2.100.0, authenticated as `j1s4nn`, HTTPS + PAT in keyring | `gh auth status` |
| Node / npm | 24.15.0 / 11.12.1 | `node -v`, `npm -v` |
| Python (Windows / WSL) | 3.14.6 / 3.12.3 | `python --version` |
| Rust | 1.100.0 (2026-11-09), cargo 1.100.0 | `cargo build` of a scratch crate |
| MSVC | Visual Studio Build Tools 2026 | `vswhere -products *` |
| CPU (WSL view) | 16 logical cores | `nproc` |
| Python ML packages (P1) | `tokenizers` 0.23.3, `numpy` 2.5.2, `pytest` 9.1.1, `torch` 2.14.1+cpu | `pip list` |

### 1.1 P1 measurement notes

The tokenizer artifact and deterministic dataset builds ran on the Windows interpreter. The NLI
filter and the 2 B-token ablation ran on Colab because the local machine has no GPU and limited
headroom.

| Item | Value |
|---|---|
| Local corpus | 119 Project Gutenberg books, 80,469,124 characters, 87,699,365 bytes |
| Local Python packages | `tokenizers` 0.23.3, `numpy` 2.5.2, `pytest` 9.1.1, `torch` 2.14.1+cpu |
| Colab runtime | Python 3.13.16, 252.95 GB free disk |
| Colab accelerator | A100 40 GB requested; capacity unavailable, so **L4 23.7 GB** with 56.9 GB RAM was used |
| Ablation corpus | 22 Wikipedia 20231101.en shards, 5.96 GB parquet, 9,981,416,586 characters |
| Ablation sample | 1,522,639,951 whitespace words ≈ 1.979 B model tokens (98.9 % of 2 B) |
| 24k BPE training | 691.07 s, 2.49 M words/s |
| 12k / 16k / 24k eval builds | 59.82 / 69.31 / 69.16 s |
| NLI model | `cross-encoder/nli-MiniLM2-L6-H768`, A100/L4 GPU, threshold 0.5 |

| Measurement | Value | Artifact |
|---|---|---|
| 16k BPE training | 72.66 s | `audit/metrics/P1_tokenizer_training.json` |
| Local 12k / 16k / 24k ablation | 41.75 / 43.13 / 44.33 s | `audit/metrics/P1_tokenizer_ablation.json` |
| 2 B-token 12k / 16k / 24k ablation | 59.82 / 69.31 / 69.16 s eval builds; 691.07 s base train | `audit/metrics/P1_tokenizer_ablation_2b.json` |
| Round-trip suite | 917 / 917 cases | `audit/metrics/P1_tokenizer_roundtrip.json` |
| Dataset build + NLI + checks | 136.6 s on GPU, 125k rows | `data/manifest.json` |

These are P1 reproducibility numbers, not the reference hardware matrix in `docs/SLO.md`.

Credentials live outside the repository:

- `~/.config/kilo/kilo.jsonc`
- `~/.config/kilo/secrets/{colab,github,huggingface,wandb,telegram}.env`

## 2. GitHub

| Item | Value |
|---|---|
| Repository | `j1s4nn/0grammar`, private |
| Branches | `main` (releases), `dev` (integration), `chore/bootstrap` (P0) |
| Default branch | `main` |
| Actions | enabled; `ci` and `security` workflows |

## 3. GPU — Google Colab, probed live

| Property | Value |
|---|---|
| CLI | `google-colab-cli` 0.7.4 (`uv tool`), OAuth2 token valid |
| GPU | **1 × NVIDIA A100-SXM4-40GB**, 40 GB VRAM, SM 8.0 |
| GPUs per runtime | 1 (Colab does not multi-GPU) |
| Host RAM | 89.6 GB |
| vCPU | 12 |
| Disk | 236 GB free under `/content` |
| Torch / CUDA | 2.14.1+cu130 |
| BF16 | supported |
| Compute balance | 250.33 units at snapshot |

A100 **80 GB is not offered to this account**; the tier allocates 40 GB VRAM with ~90 GB host RAM.
That is sufficient: the measured training peak was 5.77 GB at batch 32 × 512.

### 3.1 Session lifetime and the 8-minute keepalive

Colab disconnects idle kernels and the CLI is fire-and-forget, so long runs must not rely on a
single interactive session. Every training job:

1. sends a **keepalive every 8 minutes** (a trivial kernel execution that also samples GPU state),
2. checkpoints to Hugging Face every 500 steps,
3. writes a resume token (`step`, `tokens_seen`, RNG seed) next to the checkpoint,
4. on reconnect, resumes from the newest checkpoint and continues; a lost session costs ≤ 8 min.

The watchdog is part of the training harness, not an operator habit.

### 3.2 Throughput baseline

Measured on the live A100 (session `a100probe`, 2026-11-15), 15 timed iterations after 3 warmups:

| Setting | Value |
|---|---|
| Model | 39.9 M encoder-style stack, d=512, 10 layers, FFN 2048, GELU |
| Batch × seq | 32 × 512 (16,384 tokens/step) |
| Precision | BF16 autocast, TF32 enabled |
| Step time | 55 ms (mean of 15) |
| Throughput | 296,019 tok/s |
| Peak VRAM | 5.77 GB |

**Caveats, stated so the number is not over-read:** single run, no variance reported; the benchmark
model is GELU/standard-attention, not the SwiGLU/GQA/cross-attention target; scaling to 50 M with
cross-attention is an estimate (200–230 k tok/s), not a measurement. P3 replaces this with a
measured number for the real model.

## 4. Re-verification checklist

Before P1: `cargo test`, Node and Python toolchains, CI green.
Before P3: `colab usage`, `nvidia-smi`, keepalive test over 30 minutes, HF write access.
Before P6: Android SDK/NDK 28+, JDK 17+, Tauri CLI; macOS runner availability for iOS.
Before P7: signing identities for each store.
