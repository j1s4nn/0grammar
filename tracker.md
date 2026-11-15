# Phase tracker

Single source of truth for progress. `status.md` is a summary and must not contradict this file.
Plan: [`docs/PLAN.md`](docs/PLAN.md) v7.0.

Legend: `TODO` · `WIP` · `BLOCKED` · `DONE` · `AWAITING USER`

| Phase | Branch | TODOs | Gate | Status | Started | Finished | Audit |
|---|---|---|---|---|---|---|---|
| P0 | `chore/bootstrap` | 11 / 11 | fmt + clippy + tests green, CI green, no secrets | DONE | 2026-11-15 | 2026-11-15 | `audit/2026-11-15_P0_bootstrap.md` |
| P1 | `feat/custom-tokenizer-and-data` | 0 / 16 | tokenizer round-trip 100 %, ablation recorded, licences verified | TODO | — | — | — |
| P2 | `feat/0grammar-nano-arch` | 0 / 10 | 49–51 M params, KV equivalence exact, ONNX loads | TODO | — | — | — |
| P3 | `feat/a100-training-pipeline` | 0 / 10 | precision gate with CI bounds, parity < 1e-3, artifacts published | TODO | — | — | — |
| P4 | `feat/rust-onnx-core` | 0 / 7 | SLO met on reference laptop, core RSS ≤ 90 MB | TODO | — | — | — |
| P5 | `feat/smart-memory-and-cache` | 0 / 7 | 10 MB cap holds, purge verified, zero raw text on disk | TODO | — | — | — |
| P6 | `feat/cross-platform-ui` | 0 / 18 | all UI acceptance criteria, 60 fps, a11y audit | TODO | — | — | — |
| P7 | `release/v1.0.0` | 0 / 9 | e2e green on five platforms, 72 h soak | TODO | — | — | — |

## Current

- Active phase: **none**
- Blocking action: **user must say "start P1"**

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
| 2026-11-15 | 32 control-token slots; 20 in use || 2026-11-15 | VIBE full rewrite ≤ 120 words; 121–200 span-edit only |
| 2026-11-15 | Control block widened to 64 slots, 31 in use (phrase + slang added) |
| 2026-11-15 | Phrase is retrieval from an 800-entry bank, per-sentence opt-in, density ≤ 3 per 1,000 words |
| 2026-11-15 | Gen Z is a 7th vibe, opt-in, warned, closed 400-term lexicon, offensiveness gate |
| 2026-11-15 | Mobile FIX soft cap 600 words, 1,000 by explicit opt-in |
| 2026-11-15 | Guarantees split into architectural / measured / excluded (`docs/GUARANTEES.md`) |
| 2026-11-15 | Ledger encrypted at rest by default, key in the OS keychain |
| 2026-11-15 | Releases and model artifacts signed; Ed25519 key pinned in the binary |
| 2026-11-15 | Artifacts published to both Hugging Face and Kaggle from one manifest |
| 2026-11-15 | Contention run (80 % CPU/RAM) is part of the SLO gate |
| 2026-11-15 | Control block widened to 128 slots, 66 used (35 status tones added) |
| 2026-11-15 | Status tones are contextual: max 4 inline, full catalog behind `More` |
| 2026-11-15 | Tone style is a structured profile, not free text |
| 2026-11-15 | FIX SLO 25 ms @ 64 tokens, derived from FLOPs, not from a marketing claim |
| 2026-11-15 | 8-minute Colab keepalive plus 500-step resumable checkpoints |

## Deferred backlog

| Item | Reason |
|---|---|
| `0grammar-zh` | separate repository and model |
| iOS keyboard extension | ~60 MB extension limit vs 90 MB core |
| As-you-type inline mode | contradicts the selection-only contract |
| Cloud sync of history | privacy decision not taken |
| Wayland parity | protocol limitation |
