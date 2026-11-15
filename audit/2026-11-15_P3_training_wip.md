# P3 — A100 training audit (WIP)

Date: 2026-11-15
Branch: `feat/a100-training-pipeline`
Status: **PAUSED — pre-train reached step 50,000 / 241,600 (20.7%)**

## 1. What exists

| Item | State | Evidence |
|---|---|---|
| Pre-train pipeline (MLM + denoising/copy) | built, CPU smoke passed | `training/train/pretrain.py` |
| 500-step atomic checkpoints + resume | built, tested | `training/train/checkpoint.py`, `test_train.py` |
| Heartbeat/keepalive | built | `training/train/keepalive.py` |
| Multi-task SFT (FIX/VIBE/LEARN/EMOJI + tone head) | built, CPU smoke passed | `training/train/sft.py` |
| 18 h budget and protocol | documented | `docs/TRAINING.md` |
| 2 B-token corpus | 22 Wikipedia shards, 1.979 B tokens | `data/raw/wikipedia/manifest.json` |
| P3 audit | this file (WIP) | — |

Smoke numbers (CPU, not training results):

- Pre-train: 6 steps, loss **19.79** (MLM + decoder), 14.3 s.
- SFT: 4 steps, loss **9.07**, 133,473 rows available.

## 1.1 Actual pre-train state

| Item | Value |
|---|---|
| Steps completed | 50,000 / 241,600 (20.7%) |
| Last loss | ~4.22 (MLM ~3.7, decoder ~0.5) |
| Checkpoint | HF `j1s4nn/0grammar-p3`, `p3/step-0050000.pt` |
| Light snapshots | every 500 steps; newest-step restore |
| VM losses | 2; first cost ~18k steps before persistence, second/third cost <500 steps |
| Resume doc | `docs/RESUME.md` |

The 50,000-step checkpoint is full (model + optimizer). Restore was tested and fixed for HF
symlinks and newest-step selection.

## 2. What is blocked

**Paused by owner on 2026-11-15.** A100 40 GB capacity became unreliable; the owner paused the
project rather than burn more units. No paid GPU is running. L4 is available with ~113 h from the
219.50 CU balance, but the run was not resumed without a monitoring cadence and owner approval.

Because the user explicitly requires A100 for training, P3 has **not** substituted L4 for the main
run. L4 was attempted for a validation smoke, but the Colab upload proxy failed with SSL EOF; the
session was stopped to avoid idle billing.

## 3. Compute accounting

| Item | Value |
|---|---|
| A100 units burned by P3 | ~17.5 CU over three sessions |
| L4 units burned by P3 validation attempt | ~0.1 CU (session minutes, stopped) |
| Balance at pause | **219.50 CU** |
| A100 40 GB planned cap | 18 h (20 h hard stop) |
| Estimated 40 GB cost | 95–126 CU, ~$9.54–$12.60 |

## 4. Next actions (in order)

1. Resume from `p3/step-0050000.pt` per `docs/RESUME.md`.
2. On allocation: clone/upload code, download 21 Wikipedia shards, run 50–100 steps with heartbeat.
3. Confirm step time, memory and loss are sane; then launch the 18 h run under the watchdog.
4. Keep `latest.pt` and milestones; publish logs/metrics to GitHub and checkpoints to HF/Drive.
5. SFT (4 h) → QAT (2 h) → parity → eval → publish.

## 5. No claims

No loss curve, throughput, accuracy, latency or model quality is claimed in this WIP audit. The
numbers above are smoke-test sanity checks only.
