# Resume point

Project paused by the owner on **2026-11-15**. Nothing is running. This file is the exact restart
contract; do not rely on chat history.

## Phase state

| Phase | State | Where |
|---|---|---|
| P0 bootstrap | complete | `dev` |
| P1 tokenizer/data | complete 16/16 | `dev` |
| P2 architecture | complete 10/10 | `dev` |
| **P3 A100 training** | **paused at 50,000 / 241,600 pre-train steps (20.7%)** | `feat/a100-training-pipeline` |

P1/P2 are merged and CI-green. P3 is not merged.

## What is saved

- Git branch: `feat/a100-training-pipeline` (pushed to origin).
- Pause tag: `p3-paused-2026-11-15`.
- HF checkpoints: private repo **`j1s4nn/0grammar-p3`**
  - `p3/step-0050000.pt` (full model + optimizer; newest full milestone)
  - `p3/step-0005000.pt` … `step-0050000.pt` milestones
  - `p3/latest_model.pt` and step-named light snapshots
- Local generated data (not committed): `data/synthetic/`, `data/eval/`, `data/raw/`.
- Dataset cards/splits/manifest: committed in `data/`.
- Audit/metrics: `audit/`, including `audit/2026-11-15_P3_training_wip.md`.
- Protocol/thesis record: `docs/TRAINING.md`.

The VM was lost twice; the newest HF checkpoint is step 50,000. No training process, Colab session,
cron task or wakeup is active.

## Compute left at pause

| GPU | Rate | Balance 219.50 CU |
|---|---|---|
| L4 | 1.94 CU/h | **113 h 08 m** |
| A100 40 GB | 6.73 CU/h | 32 h 37 m (capacity was unreliable) |
| A100 80 GB | 8.88 CU/h | 24 h 43 m |

## Resume commands

```bash
git clone --branch feat/a100-training-pipeline https://github.com/j1s4nn/0grammar.git
cd 0grammar
pip install -q tokenizers==0.23.3 pyarrow huggingface_hub
python -m training.datasets.wikipedia download 21
export HF_TOKEN=...            # from ~/.config/kilo/secrets/huggingface.env
python -m training.train.pretrain \
  --batch-size 32 --grad-accum 1 --seq-len 256 --max-steps 250000 \
  --out-dir data/train/p3 --wikipedia-shards 21 \
  --hf-repo j1s4nn/0grammar-p3
```

`restore_milestone` picks the highest step between full milestones and light snapshots, copies the
file (not a symlink), and resumes. Checkpoints upload asynchronously; the newest HF step is the
restore point.

On L4, expect lower throughput; measure 20 steps before committing the whole budget. Keep the
`max_hours` cap and `latest_model_*` uploads enabled.

## Still missing in P3

- Finish pre-train (remaining 191,600 steps at 50k).
- Multi-task SFT (pipeline exists in `training/train/sft.py`; loss 9.07 smoke).
- QAT + static QDQ INT8 export.
- ONNX/PyTorch parity, eval (CoNLL/BEA/JFLEG/social), latency/RAM.
- Manifest, Ed25519 signature, HF/Kaggle publication, SBOM, P3 audit completion.

## Guardrails

1. Never leave an A100 idle.
2. No 80 GB without owner approval.
3. Keep `latest_model_*` uploads enabled; a VM loss must cost ≤ one checkpoint interval.
4. Do not claim P3 results from smoke tests; only from recorded metrics.
