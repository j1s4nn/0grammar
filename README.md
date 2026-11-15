# 0grammar

Offline, selection-triggered English grammar, spelling, tone and emoji assistant.
~50 M parameters, INT8 ONNX, Rust core, Tauri v2 shell, desktop and mobile.

**Status: pre-release, under active construction (P0).** Nothing here is usable yet.

## What it does

Select text in any app, click the floating trigger, then:

- **Fix** — spelling, grammar, punctuation, capitalization, abbreviation expansion, name-safe
- **Vibe** — Professional, Elegant, Emotional, Funny, Energetic, Casual, with 1–2 contextual emoji
- **Tense** — re-render the corrected text in present, past, or future
- **Learn** — one short, color-coded grammar tip, plus a year of personal mistake history

Everything runs on-device. No network, no telemetry, no background inference.

## Documentation

| File | Purpose |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | Master plan v3.1 (2026-11-15) |
| [`tracker.md`](tracker.md) | Phase tracker and gates |
| [`status.md`](status.md) | Current state snapshot |
| `audit/` | Per-phase audit reports |

## Language scope

English only. A separate Chinese project (`0grammar-zh`) is planned as a separate repository and model; this core is deliberately language-pack ready.

## Repository layout

```
crates/zero_grammar_core/   shared engine (tokenizer, inference, memory, hygiene)
crates/zero_grammar_ffi/    C ABI for mobile
apps/desktop/               Tauri v2 desktop shell
apps/mobile/                Tauri v2 Android/iOS targets
training/                   tokenizer, data, model, training, export, eval
notebooks/                  Colab bootstrap and runbooks
docs/                       plans and contracts
audit/                      phase audits and metrics
```
