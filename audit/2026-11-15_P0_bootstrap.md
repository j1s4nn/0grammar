# P0 — Bootstrap Audit

Date: 2026-11-15
Branch: `chore/bootstrap` → `dev`
Plan: `docs/PLAN.md` v3.1
Status: **COMPLETE** — gate closed 2026-11-15

## 1. Scope

Repository skeleton, ignore rules, documentation baseline, toolchain installation,
credential verification, Colab connectivity proof. No product code.

## 2. Deliverables

| Item | Path | State |
|---|---|---|
| Master plan v3.1 (dated) | `docs/PLAN.md` | done |
| Phase tracker | `tracker.md` | done |
| Live status | `status.md` | done |
| Repo layout | `crates/`, `apps/`, `training/`, `notebooks/`, `audit/` | done |
| Ignore rules | `.gitignore`, `.gitattributes` | done |
| Colab bootstrap runbook | `notebooks/00_bootstrap.py`, `notebooks/README.md` | done |
| README stub | `README.md` | done |

## 3. Evidence

### 3.1 Git

```
origin  https://github.com/j1s4nn/0grammar.git (fetch/push)
* chore/bootstrap
  dev          -> origin/dev   (new branch)
  main         -> origin/main  (new branch)
```

Two commits on `main` before branching: scaffold, line-ending normalization.
Repository was empty and private before this phase.

### 3.2 Credentials

| Credential | Result |
|---|---|
| GitHub `gh` | authenticated as `j1s4nn`, HTTPS + PAT in keyring |
| Hugging Face | `whoami-v2` → user `j1s4nn`, type `user`, token valid |
| Colab CLI | OAuth2 token valid, `colab usage` returns balance |

No secret value was written to the repository, printed in logs, or committed.

### 3.3 GPU and Colab connectivity

`colab run --gpu A100 notebooks/00_bootstrap.py` completed end to end:

```
gpu        NVIDIA A100-SXM4-40GB, 40960 MiB, 8.0
cpus       12
ram_gb     89.6
torch      2.14.1+cu130 cuda 13.0
bf16       True
vram_free  42.0 GB / 42.4 GB
disk       236 GB free
writable   True
RESULT ok
```

Session `run-d7a16b` was stopped automatically; no idle VM left behind.

Earlier probe session `a100probe` produced the throughput baseline:
296,019 tok/s at 39.9 M params, 55 ms/step, 5.77 GB peak VRAM (batch 32 × 512, BF16).

### 3.4 Toolchain

| Tool | Version | State |
|---|---|---|
| git | 2.55.0 | ok |
| gh | 2.100.0 | ok |
| node / npm | 24.15.0 / 11.12.1 | ok |
| Python (Win / WSL) | 3.14.6 / 3.12.3 | ok |
| rustup | 1.29.3 | ok |
| rust stable toolchain | 1.100.0 (2026-11-09) | ok |
| MSVC build tools | Visual Studio Build Tools 2026 | ok |

Linker verification:

```
rustc 1.100.0 (0ef1bc386 2026-11-09)
cargo 1.100.0 (3acc79c0c 2026-11-05)
scratch crate: cargo build -> Finished `dev` profile in 1.36s
```

## 4. Gate criteria

| Criterion | State |
|---|---|
| Repository exists with `main` and `dev` published | pass |
| Plan, tracker, status committed and dated | pass |
| Secrets excluded from git | pass (`.gitignore` + no secret file in tree) |
| Colab A100 reachable and scriptable | pass |
| HF token valid | pass |
| Clean clone builds | pass (Rust 1.100.0 + VS Build Tools 2026, scratch crate linked) |
| Pre-commit secret scan | pass (`.githooks/pre-commit`, `core.hooksPath` set) |
| CI secret scan | pass (`.github/workflows/security.yml`, gitleaks) |

## 5. Open items

1. Ed25519 SSH key intentionally deferred — the Colab CLI authenticates independently and
   GitHub pushes use HTTPS; generating an unused key adds attack surface for no benefit.
   Revisit only if GitHub SSH remote or a Colab SSH workflow is adopted.
2. Node/Tauri CLI and Android SDK/NDK are **not** installed yet; they belong to P6, not P0,
   and installing them now would rot before the UI phase starts.
3. Branch protection on `main` is manual (GitHub UI); enable "require PR" before P7.

## 6. Notes / decisions recorded

- Colab provides **one A100 40 GB**, not 80 GB; sufficient (measured 5.8 GB peak).
- 250.33 compute units available; the probe and bootstrap consumed no visible units.
- Plan v3.1 adds: 1,000-word FIX cap with sentence-aligned streaming windows, tense mode
  with a deterministic morphology table, color-as-meaning typography, and the English-only
  language boundary with a separate future `0grammar-zh` project.

## 7. Next

P0 closed. Open **P1 `feat/custom-tokenizer-and-data`**: 16,384-token byte-level BPE with
control tokens and 120 emoji tokens, then the spelling lexicon, gazetteer, full-form table
and dataset builders.
