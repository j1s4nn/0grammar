# 0grammar

**Grammar and tone fixes in about 25 milliseconds, entirely on your device.**
No cloud, no account, no subscription, no telemetry. 56 MB. Works with the network off.

[![CI](https://github.com/j1s4nn/0grammar/actions/workflows/ci.yml/badge.svg)](https://github.com/j1s4nn/0grammar/actions/workflows/ci.yml)
[![Security](https://github.com/j1s4nn/0grammar/actions/workflows/security.yml/badge.svg)](https://github.com/j1s4nn/0grammar/actions/workflows/security.yml)
![Platforms](https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Android%20%7C%20iOS-2b2b2b)
![Model](https://img.shields.io/badge/model-50M%20INT8-2b2b2b)
![Bundle](https://img.shields.io/badge/bundle-56%20MB-2b2b2b)

> **Status: pre-release.** P0 (bootstrap) is complete; P1 (tokenizer and data) has not started.
> Nothing here is installable yet. Benchmarks below are engineering targets, labeled as such.

---

## Why this exists

Every grammar tool worth using sends your text to a server. That is fine until the text is a
contract draft, a medical message, a resignation letter, or something written on a plane.

0grammar is built on three constraints that cannot be relaxed:

1. **Offline by construction.** No network permission, no HTTP client in the dependency tree, no
   endpoint to leak through. Not a policy — an absence.
2. **Instant.** One forward pass over a 50 M quantized model. No round trip, no queue, no outage.
3. **Honest.** When the model is unsure, it says "No confident fix" instead of inventing one.

## What it does

Select text in any app, click the trigger, choose an action:

| Action | Result |
|---|---|
| **Fix** | spelling, grammar, punctuation, capitalisation, abbreviations, name-safe; 1,000-word limit |
| **Vibe** | 8 registers (including Islamic) plus 20 status tones (Busy, Studying, Chillin', Coffee, Do Not Disturb …) — pinned row always visible, the rest recommended by context, adult tone opt-in |
| **Phrase** | an idiom, proverb, phrasal verb or collocation for a sentence you choose — never auto-applied |
| **Tense** | re-render the fix in present, past or future |
| **Learn** | one short colour-coded tip, plus a year of your recurring mistakes |
| **Muslim** | a verified offline library: Quran in Arabic and English, Basics, Living, History, Contributions, Glossary |

## Performance targets

Modeled from the FLOP budget and a measured A100 throughput baseline; replaced with device
measurements in P4. Hardware: i5-1135G7 class laptop and a Snapdragon 8 Gen 2 class phone.

| Action | Input | Desktop p50 / p99 | Phone p50 / p99 |
|---|---|---|---|
| Fix | ≤ 64 tokens | **25 / 55 ms** | **90 / 200 ms** |
| Fix | 1,000 words | 600 ms / 1.2 s | 2.5 s / 4.5 s (opt-in) |
| Vibe | ≤ 120 words | 350 / 800 ms | 900 ms / 1.8 s |
| Phrase | per sentence | 30 / 90 ms | 100 / 250 ms |
| Tense | after a fix | 60 / 150 ms | 150 / 300 ms |
| Learn | one tip | 120 / 300 ms | 300 / 600 ms |

Memory: core ≤ 90 MB, total desktop footprint measured and published. Cold start ≤ 700 ms.
Full method and worst cases: [`docs/SLO.md`](docs/SLO.md).

## Honest limits

- **Recall is lower than cloud LLMs.** This is a 50 M on-device model, optimised for precision and
  for not destroying your sentence. It will miss errors that GPT-class models catch.
- **Idioms and slang can still land badly.** Phrase suggestions are opt-in, density-capped, and
  suppressed in sensitive contexts; slang is off by default.
- **Not every app.** Elevated windows, DRM-protected surfaces, some custom-rendered Electron UIs and
  Wayland global selection are OS limits. macOS needs Accessibility permission for in-place insert;
  without it the app copies instead.
- **"Zero error" is scoped.** It means zero harmful edits on the published gate (≤ 0.2 % at 95 %
  confidence, target ≤ 0.1 %), not universal correctness. See [`docs/GUARANTEES.md`](docs/GUARANTEES.md).

## How it works

```
selection -> trigger -> encoder (8L, 512d, INT8) -> edit tags + closed candidate solver -> verifier -> diff
                                  |                                         |
                                  +-> vibe: 2-4 silent steps + span decode -+
                                  +-> phrase: retrieval from 800 entries ---+
```

- **Fix cannot paraphrase:** output tokens come from your text or from closed sets (lexicon,
  gazetteer, morphology, function words).
- **Vibe is verified:** entity, number and negation invariance, a small entailment head, and a
  deterministic fallback ladder.
- **Phrase and slang are retrieval:** 800 curated phrases, 400 curated slang terms, nothing invented.
- **Tones are contextual:** a pinned row never disappears, up to four recommendations change with the
  message, and playful tones are disabled in condolence, legal, medical and complaint messages.
- **Adult text is handled, not moralised:** profanity is preserved, and an optional 18+ tone is
  suggestive only, hard-blocked on any reference to minors.
- **Memory is two stores:** a 108-byte hot file, and a 10 MB encrypted ledger of categories, counts
  and 8-byte hashes — never sentences.

## Install

Not yet. P8 produces signed installers for Windows (MSI), macOS (DMG, notarised), Linux
(AppImage/deb), Android (AAB) and iOS (IPA).

## FAQ

**Does it upload my text?** There is no network code in the product and no network permission in
the manifests. Your text cannot leave the device.

**Does it work offline?** That is the only mode. Airplane mode, hospital wifi, corporate firewall:
identical behaviour.

**Why is recall lower than a cloud model?** Because a 45–55 M parameter model fits in 56 MB and runs
on a mid-range phone. The trade is deliberate: fewer suggestions, far fewer wrong ones.

**What does it store?** Your tone/topic priors (108 bytes) and an encrypted list of mistake
categories with counts. No sentences. Delete the data folder and it is gone.

**Does it work on Android?** Yes, as a text-processing action in the share menu. iOS ships a Share
Extension; there is no iOS keyboard extension in v1.

**Is it free?** Licensing is not finalised. The repository is proprietary.

## Documentation

| Document | Contents |
|---|---|
| [`docs/PLAN.md`](docs/PLAN.md) | decisions, phase contracts, per-phase TODOs |
| [`docs/GUARANTEES.md`](docs/GUARANTEES.md) | what is guaranteed, measured, and explicitly not |
| [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) | 58 requirements traced to tests |
| [`docs/ARCH.md`](docs/ARCH.md) | components, pipelines, budgets |
| [`docs/ONNX_CONTRACT.md`](docs/ONNX_CONTRACT.md) | frozen tensor and tokenizer contract |
| [`docs/MEMORY_FORMAT.md`](docs/MEMORY_FORMAT.md) | byte layouts, schema, TTL, eviction |
| [`docs/SLO.md`](docs/SLO.md) | hardware matrix, method, worst cases |
| [`docs/UI_SPEC.md`](docs/UI_SPEC.md) | screens, states, copy, colour, motion |
| [`docs/TONES.md`](docs/TONES.md) | 20 status tones, style profiles, context gates |
| [`docs/BRAND.md`](docs/BRAND.md) | creator block, verified links, why branding is never trained |
| [`docs/MUSLIM.md`](docs/MUSLIM.md) | Quran library, licensing, verse integrity, Islamic tone |
| [`docs/SECURITY.md`](docs/SECURITY.md) | signing, SBOM, fuzzing, encryption |
| [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md) | 17 threats with mitigations |
| [`docs/PUBLISHING.md`](docs/PUBLISHING.md) | HF and Kaggle release process |
| [`docs/MARKETING.md`](docs/MARKETING.md) | positioning and launch assets |
| [`tracker.md`](tracker.md) | phase status |

## Build

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
```

No GPU, no network, and no model artifacts are required for the current tree.

## Author

**j1s4nn** — Md Jisan Hossen.

- GitHub: https://github.com/j1s4nn
- Hugging Face: https://huggingface.co/j1s4nn

The in-app About block lists only profiles that have been verified; an unconfirmed handle is omitted
rather than guessed.

## Licence

Proprietary. See [`LICENSE`](LICENSE).
