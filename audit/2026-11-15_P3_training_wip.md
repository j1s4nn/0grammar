# P3 — A100 training audit (WIP)

Date: 2026-11-15
Branch: `feat/a100-training-pipeline`
Status: **WIP — pipeline built, training not started**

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

## 2. What is blocked

**A100 40 GB allocation is unavailable.** Repeated `colab new --gpu A100` calls return
`Service Unavailable`. The 80 GB high-memory shape was available earlier but costs more and was not
approved for P3; it was not used. No paid GPU is running while this file says WIP.

Because the user explicitly requires A100 for training, P3 has **not** substituted L4 for the main
run. L4 was attempted for a validation smoke, but the Colab upload proxy failed with SSL EOF; the
session was stopped to avoid idle billing.

## 3. Compute accounting

| Item | Value |
|---|---|
| A100 units burned by P3 | **0** |
| L4 units burned by P3 validation attempt | ~0.1 CU (session minutes, stopped) |
| Balance at last check | 238.08 CU |
| A100 40 GB planned cap | 18 h (20 h hard stop) |
| Estimated 40 GB cost | 95–126 CU, ~$9.54–$12.60 |

## 4. Next actions (in order)

1. Retry A100 40 GB every 5 minutes; do not accept 80 GB without owner approval.
2. On allocation: clone/upload code, download 21 Wikipedia shards, run 50–100 steps with heartbeat.
3. Confirm step time, memory and loss are sane; then launch the 18 h run under the watchdog.
4. Keep `latest.pt` and milestones; publish logs/metrics to GitHub and checkpoints to HF/Drive.
5. SFT (4 h) → QAT (2 h) → parity → eval → publish.

## 5. No claims

No loss curve, throughput, accuracy, latency or model quality is claimed in this WIP audit. The
numbers above are smoke-test sanity checks only.
