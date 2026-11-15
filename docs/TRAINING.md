# Training protocol and thesis record

Status: **P3 in progress.** Everything below is labelled either **measured** (a completed artifact
exists) or **planned** (a protocol commitment, not a result). The distinction is deliberate: a
thesis must not quote a planned number as a result.

## 1. Research questions

1. Can a ~50 M encoder-decoder with task heads deliver useful grammar, tone and emoji corrections
   at laptop/phone latency without a cloud call?
2. How much does a 16,384-id byte-level BPE vocabulary cost or save versus 12k and 24k at 2 B-token
   pretraining scale?
3. Does a directional entailment filter plus deterministic invariance checks reduce meaning drift
   in tone rewriting compared with style transfer without a verifier?
4. What is the accuracy/latency/memory trade-off of static INT8 QDQ versus fp32 for this model?

## 2. Hardware and compute accounting

| Item | Value | Label |
|---|---|---|
| Training GPU | A100 40 GB (Colab), fallback 80 GB only with owner approval | planned |
| A100 live rate | 8.88 CU/h (80 GB high-memory measured); 40 GB ~5.3–7 CU/h | measured |
| Budget cap | 18 h P3; 20 h hard stop | planned |
| Estimated cost at 40 GB | 95–126 CU, ~$9.54–$12.60 | derived |
| Pipeline smoke | CPU, 6 steps, loss 19.79 (MLM + decoder) | measured |
| 2 B ablation | 691.07 s for 24k BPE on 1.522B words, L4 | measured |

The 18 h is split as **12 h pre-train + 4 h multi-task SFT + 2 h QAT/parity**. Checkpoints every
500 steps make the run resumable if Colab preempts the VM.

## 3. Data

### 3.1 Pre-train corpus

| Property | Value |
|---|---|
| Source | Wikipedia `20231101.en` |
| Licence | CC BY-SA 4.0 |
| Shards | 22 parquet files, 5.96 GB compressed |
| Text | 9,981,416,586 characters |
| Tokens | 1,522,639,951 whitespace words ≈ **1.979 B model tokens** (98.9 % of 2 B) |
| Train/eval split | shards 0–20 train; shard 21 held out |
| Manifest | `data/raw/wikipedia/manifest.json` (SHA-256 per shard) |
| Tokenizer | `assets/tokenizer/zero_grammar_bpe_16384.json` |
| Tokenizer SHA | `eb864c91c5fcfebf725ea3e683d538219108980be3f5cd3e2e3249581c314064` |

The tokenizer ablation used the same corpus: 12k bpb 2.8334, 16k 2.7584, 24k 2.6698 on a 30 MB
held-out shard. 16k ships because the frozen ONNX contract and 90 MB core budget price 24k at 40 %
more embedding rows and logits.

### 3.2 Pre-train objective

- **Encoder MLM:** 15 % of non-pad tokens replaced by `<unk>` (id 3); loss on the masked positions
  using the tied LM head.
- **Decoder denoising/copy:** decoder input is `<bos>` followed by the original sequence shifted
  right; the decoder cross-attends to the masked encoder and predicts the original tokens.
- Total pre-train loss = MLM cross-entropy + decoder cross-entropy.
- Sequence length 256, dynamic padding, no packing (first protocol; packing is a P3 ablation).

### 3.3 SFT mixture

| Dataset | Rows | Task | Label |
|---|---|---|---|
| synthetic_gec | 16,059 | FIX | corrected sentence |
| vibe | 16,000 | VIBE | register rewrite |
| tone | 79,926 | VIBE/TONE | tone id (24–43) |
| tone_eval | 2,000 | eval only | 100 per tone |
| emoji | 4,968 | VIBE/EMOJI | appropriate/inappropriate |
| learn | 16,520 | LEARN | ≤15-word tip |
| real GEC eval | 1,853 | eval only | W&I dev + JFLEG |

All synthetic shards have cards in `data/cards/`, split manifests in `data/splits/`, and SHA-256
in `data/manifest.json`. The 13-word contamination check is zero against both the held-out
Gutenberg books and the real W&I/JFLEG sets.

### 3.4 Licences

The shipping mixture is generated from Project Gutenberg (public domain) and Wikipedia
(CC BY-SA 4.0). W&I+LOCNESS is under the Cambridge CEWI licence (evaluation only), FCE/NUCLE/
Lang-8/EFCAMDAT are research-only, and CoNLL-2014/BEA test are sealed. The full 30-source register
is `assets/data/corpus_register.json`.

## 4. Model and hyperparameters

| Item | Value |
|---|---|
| Parameters | 49,589,819 |
| Encoder / decoder | 8 / 2 layers |
| Width / heads | 512, 8 query / 4 KV, head_dim 64 |
| FFN | SwiGLU 2,048 |
| Norm / position | RMSNorm, RoPE |
| Vocab | 16,384, tied embeddings and LM head |
| Pre-train batch | 32 × grad-accum 4 = 128 sequences |
| Pre-train steps | up to 200,000 (18 h cap is the real stop) |
| LR | 3e-4, AdamW (0.9, 0.95), weight decay 0.1 |
| Schedule | 2,000-step warmup, cosine decay |
| Precision | bfloat16 autocast on A100 |
| Grad clip | 1.0 |
| Checkpoints | every 500 steps + milestones every 5,000 |
| Resume | `latest.pt` restores model, optimiser, step and RNG |

## 5. Procedure

1. Stage code and tokenizer on the A100 session.
2. Run `python -m training.train.pretrain --out-dir data/train/p3` under the watchdog.
3. Every 500 steps: atomic checkpoint; every 5,000: milestone; heartbeat every 60 s.
4. If the kernel dies: the watchdog restarts `pretrain.py --resume`, which loads `latest.pt`.
5. At the pre-train stop, run multi-task SFT on the mixture (4 h cap).
6. QAT fine-tune (2 h cap), then static QDQ INT8 export.
7. Run parity (fp32 ONNX vs PyTorch `max|Δlogit| < 1e-3`; task drop < 0.3 pt).
8. Evaluate CoNLL-2014 M2, BEA-dev, JFLEG GLEU, and the 5,000-sentence social set.
9. Measure latency/RAM on the reference matrix; write the manifest and model card.

## 6. What to record for the thesis

For every run, keep:

- `data/train/p3/train_log.jsonl`: step, total/MLM/decoder loss, LR, elapsed.
- `data/train/p3/heartbeat.json` and `last_run.json`.
- `data/train/p3/step-*.pt` (milestones) and `latest.pt` (not committed; stored on HF/Drive).
- `audit/metrics/P3_*.json`: throughput, GPU memory, eval scores, parity, latency.
- The exact git commit, tokenizer SHA, corpus manifest SHA, and package versions.
- Random seeds and the resume history (which step ranges came from which session).

Do **not** publish only the final loss. The thesis needs the loss curve, tokens/s, memory, resume
events, and the eval protocol.

## 7. Planned ablations

| Ablation | Variants | Metric |
|---|---|---|
| Vocabulary | 12k / 16k / 24k at 2 B tokens | bpb, tokens/sentence, downstream FIX |
| Objective | MLM+denoise vs denoise-only | FIX M2, GLEU |
| Data | synthetic-only vs synthetic+real (if licence allows) | M2, GLEU, abstain rate |
| Verifier | no filter vs NLI filter | meaning-drift rate, human preference |
| Quantisation | fp32 vs INT8 QDQ | accuracy drop, latency, RAM |

## 8. Limitations to state explicitly

- The 2 B sample is 1.979 B tokens, not exactly 2.000 B.
- Pre-train data is Wikipedia; the product is used on social text, so domain shift is expected.
- Synthetic GEC/tone/vibe data is rule-based with NLI filtering; it is not human-written.
- Independent human tone/slang panels have not signed off; they remain P6 release gates.
- The model is 49.6 M parameters; it cannot match a 1 B+ LLM on open-ended rewriting.
- The verifier is untrained until P3; random weights are not a filter.
- `decoder_step.onnx` currently bakes position 0; dynamic scheduling is P4.
- 40 GB A100 was unavailable at the last attempt; the run must retry, not silently use 80 GB.

## 9. Reproduction commands

```bash
# 1. corpus + tokenizer (P1)
python -m training.datasets.sources download
python -m training.datasets.wikipedia download 22
python -m training.tokenizer.train --quiet

# 2. data mixture (P1)
python -m training.datasets.cli

# 3. pipeline smoke (CPU)
python -m training.train.pretrain --smoke --wikipedia-shards 2 --max-lines 40

# 4. pre-train (A100 40 GB)
python -m training.train.pretrain --out-dir data/train/p3

# 5. resume after preemption
python -m training.train.pretrain --out-dir data/train/p3
```

## 10. Outputs and storage

| Artifact | Location | Committed? |
|---|---|---|
| Code and configs | `training/` | yes |
| Tokenizer | `assets/tokenizer/` | yes |
| Dataset cards/splits/manifest | `data/cards`, `data/splits`, `data/manifest.json` | yes |
| Raw corpora | `data/raw/` | no (gitignored) |
| Synthetic rows/checkpoints/logs | `data/synthetic`, `data/train` | no |
| Eval sets (W&I/JFLEG) | `data/eval` | no (licence) |
| Metrics/audits | `audit/` | yes |
| Model weights | Hugging Face + Kaggle | external, hash in manifest |

## 11. Current state

- P1 and P2 are complete and CI-green.
- P3 pre-train/SFT/QAT code is being built; the CPU smoke passes.
- A100 40 GB allocation is pending; no paid A100 is running while this document is written.
- No training result is claimed in this document yet.
