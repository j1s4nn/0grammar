# 0grammar

Offline, selection-driven English writing assistant: spelling, grammar, tone, tense, emoji and
a personal mistake history. ~50 M parameters, INT8 ONNX, one Rust core, Tauri v2 shell, desktop
and mobile.

**Status: pre-release.** P0 (bootstrap) is complete; P1 (tokenizer and data) has not started.
Nothing here is installable yet.

## How it works

Select text in any app. A trigger appears — never on a click, never while typing. Choose an
action:

| Action | Result |
|---|---|
| **Fix** | spelling, grammar, punctuation, capitalisation, abbreviations, name-safe; 1,000-word limit |
| **Vibe** | Professional, Elegant, Emotional, Funny, Energetic, Casual, Gen Z; meaning preserved |
| **Phrase** | suggests an idiom, proverb, phrasal verb or collocation for a sentence you choose |
| **Tense** | re-render the fix in present, past or future |
| **Learn** | one short colour-coded tip, plus a year of your recurring mistakes |

Everything runs locally. No network, no telemetry, no background inference, no keystroke capture.

## Design constraints

- **FIX is edit tagging, not generation.** Output tokens come from the input or from closed
  candidate sets (lexicon, gazetteer, morphology, function words), so it cannot paraphrase.
  When unsure, it abstains rather than guessing.
- **Vibe is verified.** Entity/number/negation invariance, a small entailment head, and a
  deterministic fallback ladder. Deliberation is at most four silent steps, disclosed in the app.
- **Phrase and slang are retrieval, not generation.** 800 curated phrases and 400 curated slang
  terms; nothing is invented, density is capped, and sensitive contexts suppress suggestions.
- **Memory is two stores.** A 108-byte hot state file and a 10 MB mistake ledger that stores
  categories, counts and 8-byte hashes — never sentences.
- **Performance is measured, not asserted.** Every SLO names a device and a method.

## Build

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
```

No GPU, no network and no model artifacts are required for the current tree.

## Documentation

| Document | Contents |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | decisions, phase contracts, per-phase TODO lists || [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) | traceability matrix, requirement → test |
| [`docs/ARCH.md`](docs/ARCH.md) | components, pipelines, budgets, failure behaviour |
| [`docs/ONNX_CONTRACT.md`](docs/ONNX_CONTRACT.md) | frozen tensor and tokenizer contract |
| [`docs/MEMORY_FORMAT.md`](docs/MEMORY_FORMAT.md) | byte layouts, schema, TTL, eviction, purge |
| [`docs/SLO.md`](docs/SLO.md) | hardware matrix, measurement method, targets, statistical gates |
| [`docs/UI_SPEC.md`](docs/UI_SPEC.md) | screens, states, copy, colour, motion, accessibility |
| [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md) | assets, adversaries, mitigations, residual risk |
| [`docs/DATA.md`](docs/DATA.md) | corpora, licences, generation, splits, contamination |
| [`docs/ENVIRONMENT.md`](docs/ENVIRONMENT.md) | dated verification snapshot |
| [`docs/adr/`](docs/adr) | architecture decision records |
| [`tracker.md`](tracker.md) | phase status (single source of truth) |
| [`audit/`](audit) | per-phase audit reports |

## Language scope

English only. A separate Chinese project (`0grammar-zh`) is planned as its own repository and
model; the core is deliberately language-pack ready.

## Privacy in one paragraph

No network permission, no analytics, no crash reporting that leaves the device. Only the text you
select is read, only when you select it. Mistake history stores categories and counts, never your
sentences. Deleting the data directory returns the app to a clean state.

## Licence

Proprietary; see [`LICENSE`](LICENSE).
