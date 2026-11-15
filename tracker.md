# Phase tracker

Single source of truth for progress. `status.md` is a summary and must not contradict this file.
Plan: [`docs/PLAN.md`](docs/PLAN.md) v13.0.

Legend: `TODO` · `WIP` · `BLOCKED` · `DONE` · `AWAITING USER`

| Phase | Branch | TODOs | Gate | Status | Started | Finished | Audit |
|---|---|---|---|---|---|---|---|
| P0 | `chore/bootstrap` | 11 / 11 | fmt + clippy + tests green, CI green, no secrets | DONE | 2026-11-15 | 2026-11-15 | `audit/2026-11-15_P0_bootstrap.md` |
| P1 | `feat/custom-tokenizer-and-data` | 16 / 16 | round-trip 100 %, 2 B-token ablation, every dataset carded and hashed | DONE | 2026-11-15 | 2026-11-15 | `audit/2026-11-15_P1_tokenizer_data.md` |
| P2 | `feat/0grammar-nano-arch` | 10 / 10 | 49.59 M params, KV 1.22e-4, 3 ONNX graphs load | DONE | 2026-11-15 | 2026-11-15 | `audit/2026-11-15_P2_arch.md` |
| P3 | `feat/a100-training-pipeline` | 2 / 12 | A100 40GB allocation; precision gate; artifacts published | WIP | 2026-11-15 | — | `audit/2026-11-15_P3_training_wip.md` |
| P4 | `feat/rust-onnx-core` | 0 / 6 | SLO met on reference laptop, core RSS ≤ 90 MB | TODO | — | — | — |
| P5 | `feat/smart-memory-and-cache` | 0 / 9 | counts exact, popup and list work, reset confirmed, zero raw text | TODO | — | — | — |
| P6 | `feat/data-quality` | 0 / 10 | coverage matrix complete, human agreement ≥ 0.7, mixture ablation | TODO | — | — | — |
| P7 | `feat/cross-platform-ui` | 0 / 17 | all acceptance criteria on Android, iOS, Windows | TODO | — | — | — |
| P8 | `release/v1.0.0` | 0 / 9 | e2e green on three platforms, 72 h soak | TODO | — | — | — |

## Current

- Active phase: **P3 — A100 training**
- Blocking action: user must say **"start P3"**

## Phase protocol (enforced)

1. Work only inside the active phase.
2. All TODOs checked; all gate metrics recorded with artifacts.
3. Audit written; branch merged into `dev` with `--no-ff`.
4. Tracker updated.
5. **Stop and wait for the user to start the next phase.**

## Decision log (short form; full records in `docs/adr/` and `docs/PLAN.md` §6)

| Date | Decision |
|---|---|
| 2026-11-15 | FIX uses parallel edit tagging, not seq2seq (`adr/0001`) |
| 2026-11-15 | Two memory stores: 108-byte hot file + SQLite ledger (`adr/0002`) |
| 2026-11-15 | iOS ships Share Extension only; keyboard deferred (`adr/0003`) |
| 2026-11-15 | Control block at 128 slots, 52 in use (20 tones, 19 task tokens, 8 vibes) |
| 2026-11-15 | VIBE full rewrite ≤ 120 words; 121–200 span-edit only |
| 2026-11-15 | FIX SLO 25 ms @ 64 tokens, derived from FLOPs |
| 2026-11-15 | 8-minute Colab keepalive plus 500-step resumable checkpoints |
| 2026-11-15 | Phrase is retrieval from an 800-entry bank, per-sentence opt-in |
| 2026-11-15 | Gen Z is a register, closed 400-term lexicon, offensiveness gate |
| 2026-11-15 | Tone catalog pruned from 36 to 20 |
| 2026-11-15 | Adult vocabulary is corrected by default; Naughty amplifies flirtation without adding explicit content |
| 2026-11-15 | Narrow hard refusal on minors, non-consent, coercion, incest |
| 2026-11-15 | Islamic register retained permanently; Muslim reading library removed from scope |
| 2026-11-15 | Distribution is free and non-commercial; NC corpora used with attribution |
| 2026-11-15 | v1 platforms: Android, iOS, Windows |
| 2026-11-15 | P6 is data quality and evaluation, not a content library |
| 2026-11-15 | Mistake tracking is counts only: no rates, mastery, review or streaks |
| 2026-11-15 | Brand is one About me button; never trained into the model |
| 2026-11-15 | Only verified profile links ship |
| 2026-11-15 | Releases and model artifacts signed with Ed25519 |
| 2026-11-15 | Artifacts mirrored to Hugging Face and Kaggle from one manifest |
| 2026-11-15 | Contention run (80 % CPU/RAM) is part of the SLO gate |

## Deferred backlog

| Item | Reason |
|---|---|
| `0grammar-zh` | separate repository and model |
| macOS and Linux builds | post-v1 |
| iOS keyboard extension | ~60 MB extension limit vs 90 MB core |
| As-you-type inline mode | contradicts the selection-only contract |
| Cloud sync of history | privacy decision not taken |
| Hadith library, prayer times, qibla | out of scope; needs scholarship and location |





