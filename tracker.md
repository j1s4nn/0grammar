# 0grammar — Phase Tracker

Last updated: 2026-11-15
Plan: [`docs/PLAN.md`](docs/PLAN.md) v3.1

Legend: `TODO` · `WIP` · `BLOCKED` · `DONE`

| Phase | Branch | Scope | Gate | Status | Started | Finished | Audit |
|---|---|---|---|---|---|---|---|
| P0 | `chore/bootstrap` | repo skeleton, ignores, secret scan, toolchain, SSH, Colab/HF connectivity | clean clone builds; audit written | DONE | 2026-11-15 | 2026-11-15 | `audit/2026-11-15_P0_bootstrap.md` |
| P1 | `feat/custom-tokenizer-and-data` | 16,384 BPE + control + emoji tokens, lexicon/gazetteer/full-form tables, datasets | tokenizer round-trip 100 %, data cards | TODO | — | — | — |
| P2 | `feat/0grammar-nano-arch` | PyTorch model: 8L enc + 2L dec, heads, KV cache | 49–51 M params, KV equivalence | TODO | — | — | — |
| P3 | `feat/a100-training-pipeline` | pre-train, SFT, QAT, INT8 ONNX, HF release | precision gate, ONNX parity <1e-3 | TODO | — | — | — |
| P4 | `feat/rust-onnx-core` | `zero_grammar_core`, FFI, benches, EP selection | FIX p95 ≤25 ms, core RSS ≤90 MB | TODO | — | — | — |
| P5 | `feat/smart-memory-and-cache` | habit codec, mistake ledger, fusion, TTL, purge | 10 MB cap under 200k events | TODO | — | — | — |
| P6 | `feat/cross-platform-ui` | desktop shell, diff, vibes, tense, Learn, Insights, mobile | acceptance criteria, 60 fps, a11y | TODO | — | — | — |
| P7 | `release/v1.0.0` | packaging, signing, README, tag | e2e green, 72 h soak | TODO | — | — | — |

## Feature backlog (post-v1)

| Item | Note |
|---|---|
| `0grammar-zh` | separate repo + model; English core stays language-pack ready (§0.1 of plan) |
| As-you-type inline mode | explicitly out of scope for v1 |
| Cloud sync of mistake history | requires an explicit privacy decision; not planned |

## Decision log

| Date | Decision | Rationale |
|---|---|---|
| 2026-11-15 | A100-SXM4-40GB, 1 GPU per runtime is sufficient | 50 M model peaks at 5.8 GB; 250.33 compute units available |
| 2026-11-15 | FIX cap 1,000 words, sentence-aligned windows, streaming | bounded memory, first window <40 ms |
| 2026-11-15 | Tense mode uses morphology table, not model-generated verb spelling | removes irregular-verb hallucination class |
| 2026-11-15 | Ledger is SQLite, habit file stays <512 B | robustness vs. code volume; hot path needs only the small file |
