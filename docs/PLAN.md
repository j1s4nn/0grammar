# 0grammar — Master Plan v11.0

Date: 2026-11-15
Owner: j1s4nn
Repository: https://github.com/j1s4nn/0grammar (private)
Status: P0 complete — **awaiting explicit start of P1**
Language scope: English only (§7)

This document holds **decisions and phase contracts only**. Every fact that can change is
kept in a dedicated document so this file does not rot:

| Question | Document |
|---|---|
| What exactly must the product do? | `docs/REQUIREMENTS.md` (traceability matrix) |
| What is installed, what was measured? | `docs/ENVIRONMENT.md` (dated snapshot) |
| How is it built? | `docs/ARCH.md` |
| What are the model tensor contracts? | `docs/ONNX_CONTRACT.md` |
| What are the on-disk byte layouts? | `docs/MEMORY_FORMAT.md` |
| What performance is promised, and how is it measured? | `docs/SLO.md` |
| What does the interface look like, state by state? | `docs/UI_SPEC.md` |
| What are the 20 status tones and how are they gated? | `docs/TONES.md` |
| Who made this, and how is the brand surfaced? | `docs/BRAND.md` |
| What can go wrong, and what stops it? | `docs/THREAT_MODEL.md` |
| What data trains the model, under which licences? | `docs/DATA.md` |
| What exactly is guaranteed, and what is not? | `docs/GUARANTEES.md` |
| How is the app hardened? | `docs/SECURITY.md` |
| How are artifacts published to HF and Kaggle? | `docs/PUBLISHING.md` |
| How is it positioned and launched? | `docs/MARKETING.md` |
| Why was a decision made? | `docs/adr/` |
| Where are we now? | `tracker.md` |

---

## 1. Product contract

0grammar is a **selection-driven** offline English writing assistant. It runs inference only
after the user selects non-empty text and clicks an action. No background inference, no
keystroke capture, no network, no telemetry.

| Action | Behaviour | Hard limits |
|---|---|---|
| `FIX` | Spelling, grammar, punctuation, capitalisation, abbreviation expansion, name-safe correction | 1,000 words; edits only from closed candidate sets; abstains on doubt |
| `VIBE:*` | Tone rewrite: 8 registers (including Islamic), a pinned row that never disappears, and 20 context-recommended status tones including the Naughty tone | ≤120 words full rewrite; 121–200 span-edit; max 4 recommended chips; pinned chips disabled, never removed; never introduces entities, numbers, or claims |
| `PHRASE:*` | Suggests an established English phrase for a sentence: idiom, proverb, phrasal verb, collocation, formal connective | one phrase per sentence; max 3 per 1,000 words; never auto-applied; closed bank only |
| `TENSE:*` | Re-renders the corrected text in present / past / future | verbs, auxiliaries, copulas only; time adverbials never rewritten |
| `LEARN` | One-sentence colour-coded tip for the mistakes present | ≤15 words; lazy; writes to the mistake ledger |

Non-negotiable rules:

1. A protected span (URL, email, handle, code, number, name) is **byte-identical** in output.
2. `FIX` never generates free text: tokens come from the input or from closed candidate sets.
3. Abstention is a first-class result ("No confident fix"), never a silent wrong edit.
4. The user's original text is never destroyed: every action is non-destructive and reversible.
5. Refreshing the app purges caches and habit state; the mistake ledger is purged only on explicit confirmation.

**Guarantee posture.** Offline, privacy, determinism, artifact integrity and the memory ceiling are
guaranteed by construction (Tier A). Latency and accuracy are guaranteed by measurement against a
published hardware matrix with confidence bounds (Tier B). **Near-zero error** is structural: FIX
never generates, it only applies edits from closed sets; Vibe and tone are context-conditioned and
verified; when confidence is low the app abstains. Full statement: `docs/GUARANTEES.md`.

---

## 2. Phase protocol (mandatory)

1. Work only inside the active phase. Do not touch later-phase code "while we are here".
2. A phase ends only when **every TODO is checked** and **every gate metric is recorded**.
3. Write `audit/<YYYY-MM-DD>_P<n>_<slug>.md` containing: scope, decisions, evidence artifacts,
   benchmark tables with method, test output, open risks, gate pass/fail.
4. Commit on the phase branch, push, open/merge into `dev` with `--no-ff`. Never commit directly to `dev`.
5. Update `tracker.md` (single source of truth) in the same commit as the audit.
6. **STOP.** Do not begin the next phase. Wait for the user to say **"start P<n+1>"**.
7. If a gate fails, the phase stays open. No partial credit, no "mostly done".

**Evidence rule.** Every gate row cites an artifact: a command output file, a benchmark JSON,
a CI run id, a test report. A sentence in a document is not evidence.

**Change control.** Changing a decision requires a new ADR and a row in §6 of this file.
Changing scope requires a `docs/REQUIREMENTS.md` update first.

---

## 3. Phases

### P0 — Bootstrap (`chore/bootstrap`)

- [x] Repository skeleton, `.gitignore`, `.gitattributes`, `.editorconfig`
- [x] Buildable Rust workspace with a real unit test (control-token table, 32 slots, unique ids)
- [x] `rust-toolchain.toml` pinned; rustfmt/clippy configured and passing
- [x] `pyproject.toml` + lockfile, `package.json`, formatter configs
- [x] CI that actually runs: fmt, clippy `-D warnings`, tests, secret scan
- [x] PR template, issue templates, CODEOWNERS, Dependabot
- [x] Pre-commit secret scanner installed
- [x] `LICENSE` (proprietary) and third-party notice placeholder
- [x] Documentation set complete and internally consistent
- [x] `docs/ENVIRONMENT.md` snapshot with Colab/A100 verification
- [x] P0 audit with CI run id as evidence

Gate: `cargo fmt --check`, `cargo clippy -D warnings`, `cargo test` green on a clean clone;
CI run green; no secret in tree. Audit: `audit/2026-11-15_P0_bootstrap.md`.

### P1 — Tokenizer and data (`feat/custom-tokenizer-and-data`)

- [ ] Deep corpus research: every public GEC and learner corpus, its size, licence, domain, L1 mix
- [ ] Licence register for free non-commercial distribution, with attribution per source
- [ ] Error-taxonomy coverage matrix: 40 categories × sources, gaps named explicitly
- [ ] Byte-level BPE, 16,384 total ids: 128 control + 120 emoji + 16,136 merges
- [ ] Explicit control-token ID table (no over-subscription; tested)
- [ ] Emoji canonicalisation table (VS16, ZWJ, skin tone) with round-trip tests
- [ ] Normalisation policy documented (NFC, quote/dash policy, whitespace)
- [ ] Vocab-size ablation: 12k / 16k / 24k on a 2 B-token sample, bits-per-byte + GEC dev cost
- [ ] Spelling lexicon (60k), gazetteer (names/places/brands), full-form table (300, register-tagged)
- [ ] Morphology table for tense mode (verb inventory with source + licence)
- [ ] Phrase bank: 800 curated entries (idiom, proverb, phrasal verb, collocation, connective) with register, region, connotation, sensitivity class, gloss, example, version
- [ ] Slang lexicon: 400 curated Gen Z terms with senses, offensiveness score, half-life, review date
- [ ] Phrase guide content: three explainer pages plus browsable bank data
- [ ] Tone catalog: 20 tones with groups, style profiles, allowed/blocked contexts, sensitive-safe set, adult gate
- [ ] Tone dataset: 80k style-conditioned pairs, entailment-filtered, 100 evals per tone
- [ ] Dataset builders: real GEC, synthetic GEC, VIBE, EMOJI, LEARN, TENSE, PHRASE, TONE
- [ ] Dedup (MinHash), contamination check (13-gram), split manifests
- [ ] `docs/DATA.md` completed with per-corpus licence and permitted use
- [ ] Round-trip test: 100 % on the Unicode/emoji suite; no id ≥ 16,384

Gate: tokenizer round-trip 100 %, ablation recorded, every dataset has a card and a hash.
Audit: `audit/<date>_P1_tokenizer_data.md`.

### P2 — Architecture (`feat/0grammar-nano-arch`)

- [ ] Encoder 8L / decoder 2L, d=512, GQA 8/4, SwiGLU 2048, RMSNorm, RoPE
- [ ] Heads: edit tag (with `MERGE`), error probability, spell gate, full-form, name/case, vibe, topic, tense
- [ ] Encoder KV reuse and decoder KV cache
- [ ] Param-count test asserting 49.0–51.0 M
- [ ] KV-cache equivalence test (cached vs full forward, exact)
- [ ] Verifier module: invariance checks + distilled entailment head (≤8 M, inside bundle budget)
- [ ] Phrase span head + 800×512 int8 bank vector asset (0.4 MB) for retrieval ranking
- [ ] Tone head: `tone_logits [B, 35]`, 18 K parameters, context gating in Rust
- [ ] Export stub: `torch.onnx.export` with the P2 tensor contract, opset 17
- [ ] Unit tests for masking, RoPE, GQA shape rules

Gate: param count in range, KV equivalence exact, ONNX export loads in `onnxruntime`.
Audit: `audit/<date>_P2_arch.md`.

### P3 — A100 training (`feat/a100-training-pipeline`)

- [ ] Pre-train (MLM + denoising/copy), resumable, 500-step checkpoints to HF
- [ ] **Keepalive every 8 minutes** against Colab idle disconnect; watchdog restarts a dead kernel and resumes from the last checkpoint
- [ ] Multi-task SFT for FIX / VIBE / EMOJI / LEARN / TENSE
- [ ] QAT fine-tune, then static QDQ INT8 export
- [ ] Parity test: ONNX vs PyTorch, `max|Δlogit| < 1e-3` fp32; task-metric drop < 0.3 pt
- [ ] SHA-256 manifest, Ed25519 signature, HF release, model card
- [ ] Publish to **Hugging Face and Kaggle** from one script, one manifest, verified hashes
- [ ] SBOM (CycloneDX) + `cargo-deny` + `cargo-audit` clean
- [ ] Evaluation: CoNLL-2014 M2, BEA-dev, JFLEG GLEU, custom 5,000-sentence social set
- [ ] Latency/RAM measurement of the real INT8 artifacts on the reference hardware matrix

Gate: precision gate met with CI bounds (§SLO), no evaluation-set contamination, artifacts published.
Audit: `audit/<date>_P3_training.md`.

### P4 — Rust inference core (`feat/rust-onnx-core`)

- [ ] `zero_grammar_core`: tokenizer, sessions, FIX solver, VIBE decode, TENSE, LEARN
- [ ] Execution-provider probe: CUDA → DirectML → CoreML → NNAPI → CPU
- [ ] Thread tuning, arena limits, mmap weights
- [ ] `zero_grammar_ffi` C ABI + Android JNI / iOS static lib bindings
- [ ] Bench harness producing `audit/metrics/P4.json` (p50/p95/p99, RSS)
- [ ] Degradation ladder implemented and tested

Gate: SLO table in `docs/SLO.md` met on the reference laptop, core RSS ≤ 90 MB.
Audit: `audit/<date>_P4_core.md`.

### P5 — Memory and hygiene (`feat/smart-memory-and-cache`)

- [ ] `habit_state.bin` codec per `docs/MEMORY_FORMAT.md`, CRC32, atomic writes
- [ ] Smart Mode fusion 70/30, < 0.1 ms, unit-tested
- [ ] `mistakes.db` schema and migrations; 10 MB cap enforced under 200k synthetic events
- [ ] TTL sweeper: 259,200 s, at launch and every 6 h, < 20 ms
- [ ] Manual Refresh: purge cache, zero habit state, archived-ledger confirmation flow
- [ ] Corruption recovery: bad CRC / bad schema → clean state, no crash
- [ ] Privacy test: no raw sentence ever written to disk

Gate: cap holds, purge verified, corruption tests pass, zero raw-text assertions.
Audit: `audit/<date>_P5_memory.md`.

### P6 — Data quality and evaluation (`feat/data-quality`)

The model is only as good as its data, so this phase is research and curation, not code.

- [ ] Deep corpus survey: error-type coverage, domains (email, chat, academic, social), learner L1s
- [ ] Licence register re-checked for free, non-commercial distribution with attribution
- [ ] Quality filters: language ID, dedup, toxicity, PII scrub, length and script checks
- [ ] Error-taxonomy coverage matrix: 40 categories × available sources, with gaps named
- [ ] Synthetic corruption v2 tuned to real learner error distribution, not uniform noise
- [ ] Human evaluation: 500 sentences, 3 annotators, inter-annotator agreement recorded
- [ ] Adversarial set: names, URLs, code, emoji, dialect, adult vocabulary, mixed scripts
- [ ] Calibrate the abstain threshold on real user-shaped text
- [ ] Data-mixture ablation: 3 mixtures × 2 seeds, choose by precision at fixed recall
- [ ] Data quality report as an artifact, with every gap stated

Gate: coverage matrix complete, human agreement ≥ 0.7, abstain calibrated, ablation recorded.
Audit: `audit/<date>_P6_data_quality.md`.

### P7 — Cross-platform UI (`feat/cross-platform-ui`)

- [ ] Windows 11 shell: Tauri v2, glass card, diff view per `docs/UI_SPEC.md`
- [ ] Windows selection trigger: low-level mouse hook + UI Automation
- [ ] Editable detection → `Insert`; read-only → `Copy`; clipboard snapshot/restore
- [ ] Vibe pills, emoji toggle, full-form tri-state, Smart Mode, Refresh, Learn drawer, Insights
- [ ] Phrase panel: per-sentence suggestions, type filters, density cap, apply-selected
- [ ] Phrase guide screen with browsable bank
- [ ] Gen Z vibe pill with first-use warning
- [ ] Contextual tone chips: pinned row always visible, up to 4 recommended, `More` sheet, tone guide
- [ ] Naughty tone in `More`, adult vocabulary handled everywhere without refusal
- [ ] About me button: brand, name, verified links
- [ ] LEARN slang explanation line (meaning + register)
- [ ] Tense segmented control
- [ ] Android app: `ACTION_PROCESS_TEXT` with read-only flag, Material 3 UI
- [ ] iOS Share Extension (keyboard extension explicitly deferred)
- [ ] Shortcuts: configurable, conflict-detected (no `Alt+Shift` chord)
- [ ] Accessibility: WCAG 2.2 AA, screen-reader labels, reduced motion, 200 % zoom
- [ ] 60 fps trace; lean mode when frame budget is exceeded
- [ ] Screen-by-screen acceptance criteria from `docs/UI_SPEC.md`

Gate: every acceptance criterion passes on Windows, Android and iOS; 60 fps trace; a11y audit.
Audit: `audit/<date>_P7_ui.md`.

### P8 — Release (`release/v1.0.0`)

- [ ] Windows MSI, Android AAB, iOS IPA (via macOS runner)
- [ ] Privacy policy, store listings, third-party notices
- [ ] Content rating and descriptors, including the Naughty tone
- [ ] Security policy (`SECURITY.md`), disclosure contact, release security checklist
- [ ] Signed installers on all three platforms; reproducible build check
- [ ] README final, screenshots, benchmarks reproduced on a clean machine
- [ ] Repository public, branch protection on `main`, tag `v1.0.0`
- [ ] 72 h soak, upgrade path from a prior build
- [ ] Model and documentation mirrored to Hugging Face and Kaggle

Gate: end-to-end suite green on Windows, Android and iOS.
Audit: `audit/<date>_P8_release.md`.

---

## 4. Cross-cutting decisions

| Area | Decision | Where specified |
|---|---|---|
| FIX architecture | Parallel edit tagging, not seq2seq | `docs/adr/0001-edit-tagging.md` |
| Meaning verification | Invariance rules + distilled 8 M entailment head | `docs/ARCH.md` §4 |
| Latency model | FLOP-derived, measured on a fixed hardware matrix, labelled measured/modeled | `docs/SLO.md` |
| VIBE length | ≤120 words full rewrite; 121–200 span-edit only | `docs/UI_SPEC.md` §3 |
| Tokenizer | 32 control ids + 120 emoji ids inside a 16,384 vocabulary | `docs/ONNX_CONTRACT.md` §1 |
| Habit storage | `<512 B` binary for hot priors; SQLite ledger capped at 10 MB | `docs/adr/0002-two-store-memory.md` |
| Tense | Model selects, deterministic morphology table spells | `docs/ARCH.md` §5 |
| Phrase | Retrieval + ranking over a curated bank; never generated | `docs/ARCH.md` §3.7 |
| Gen Z slang | 7th vibe, closed lexicon, ≤2 terms, auto-off in professional and sensitive contexts | `docs/ARCH.md` §4.5 |
| Status tones | 20 tones (pruned from 36), pinned row + contextual recommendations, hard context gates | `docs/TONES.md` |
| Adult mode | opt-in 18+, suggestive not explicit, hard blocks, never auto-recommended | `docs/TONES.md` §5.7 |
| Islamic tone | 8th register: respectful, no slang, no emoji by default | `docs/TONES.md` §7.2 |
| Brand | one About me button: brand, name, verified links; deterministic UI only | `docs/BRAND.md` §4 |
| Platforms | Android, iOS, Windows only for v1 | §3 P7 |
| Phrase/slang learning | LEARN explains meaning and register, not just grammar | `docs/ARCH.md` §5.4 |
| Guarantees | Tier A architectural, Tier B measured, Tier C excluded | `docs/GUARANTEES.md` |
| Security | signed releases and models, SBOM, fuzzing, encrypted ledger, clipboard discipline | `docs/SECURITY.md` |
| Publishing | HF + Kaggle from one manifest, private until launch | `docs/PUBLISHING.md` |
| Positioning | offline, instant, private; every claim tied to a measurement | `docs/MARKETING.md` |
| iOS v1 | Share Extension only; keyboard extension deferred | `docs/adr/0003-ios-share-only.md` |
| Hosting | Colab A100 40 GB, keepalive 8 min, resumable | `docs/ENVIRONMENT.md` |
| Language | English only; `0grammar-zh` is a separate repo and model | §7 |

## 5. Definition of done

A phase is done when: TODOs checked, gate metrics recorded with artifacts, audit written,
tracker updated, branch merged into `dev`, and the user has been asked to start the next phase.
A feature is done when: unit test, failure-path test, SLO measurement where applicable, and a
traceability row in `docs/REQUIREMENTS.md` are all present.

## 6. Decision log

| Date | Decision | Rationale |
|---|---|---|
| 2026-11-15 | Plan split into topic documents; `PLAN.md` holds decisions only | a single 400-line file had already gone stale within hours |
| 2026-11-15 | Audit gates require artifacts, not prose | two P0 gates were previously marked pass without execution |
| 2026-11-15 | VIBE capped at 120 words for full rewrite | 300-word generation cannot meet a 120 ms budget on a 9.4 M decoder |
| 2026-11-15 | FIX latency SLO raised to 25 ms @ 64 tokens | 5.8 GFLOP at 580 GFLOPS was not physically achievable |
| 2026-11-15 | 32 control-token slots | 16 slots were already over-subscribed by FIX/LEARN/vibes/tense/think |
| 2026-11-15 | iOS keyboard extension deferred | ~60 MB extension limit vs 90 MB core |
| 2026-11-15 | Phase protocol requires an explicit "start P<n>" | prevents unreviewed scope creep |
| 2026-11-15 | Control block widened from 32 to 64 slots | phrase and slang tokens would have exhausted the previous reserve |
| 2026-11-15 | Phrase is retrieval + ranking over a curated bank | invented idioms are the highest-embarrassment failure mode |
| 2026-11-15 | Phrase is per-sentence opt-in with density caps | converting every sentence into a proverb reads as parody |
| 2026-11-15 | Gen Z is opt-in, warned, and closed-vocabulary | slang decays fast and misfires badly in the wrong register |
| 2026-11-15 | Mobile soft cap 600 words for FIX (1,000 opt-in) | budget phones need 3–5 s at 1,000 words |
| 2026-11-15 | Guarantees split into architectural, measured, excluded | "zero error / zero lag" is only credible when scoped |
| 2026-11-15 | Ledger encrypted at rest by default, key in OS keychain | behavioural history is the only sensitive store |
| 2026-11-15 | Model artifacts signed with Ed25519, public key pinned | hash alone does not stop a swapped manifest |
| 2026-11-15 | Dual publishing to HF and Kaggle from one manifest | mirrors, audit trail, and no drift between sources |
| 2026-11-15 | Contention test is part of the SLO gate | "fast on an idle machine" is not the product claim |
| 2026-11-15 | Control block widened to 128 slots (66 used) | 35 status tones plus 31 task tokens need a single resize before training |
| 2026-11-15 | Status tones are contextual, max 4 inline | a 35-chip menu is unusable in a floating card |
| 2026-11-15 | Pinned tones are disabled, never removed, in unsafe contexts | hiding a familiar control is worse than explaining why it is off |
| 2026-11-15 | Adult mode is opt-in, suggestive not explicit, hard-blocked on minors/non-consent | handles adult users without becoming an explicit-content generator |
| 2026-11-15 | Scripture is retrieval only; the model never generates Quran or rulings | a 50 M model cannot be trusted with 6,236 verses, and one wrong letter is unacceptable |
| 2026-11-15 | Muslim library removed from scope; Islamic register retained | keeps the useful writing feature, drops the legal, editorial and review burden |
| 2026-11-15 | Distribution is free and non-commercial | the goal is reach and reputation, not revenue; this also makes NC corpora usable |
| 2026-11-15 | v1 platforms are Android, iOS and Windows | three surfaces shipped well beat five shipped badly |
| 2026-11-15 | P6 is data quality and evaluation, not a content library | the model must be superior, and superiority is a data problem before it is a training problem |
| 2026-11-15 | Naughty amplifies flirtation; it does not inject new explicit content | handles adult vocabulary naturally without turning the app into a generator |
| 2026-11-15 | Brand is one About me button, no palette trigger | simpler, less intrusive, same value |
| 2026-11-15 | Tone catalog pruned from 36 to 20 | 16 entries were activities or duplicates, not writing voices |
| 2026-11-15 | Brand is never trained into the model | would inject links into user text, misfire on real people, and cost grammar capacity |
| 2026-11-15 | Creator row triggers on the exact handle `j1s4nn`, in the palette only | unambiguous, non-intrusive, and impossible to mistake for editing |
| 2026-11-15 | Only verified profile links ship | an assumed handle sends users to a stranger |
| 2026-11-15 | Tone style is a structured profile, not free text | keeps 140k pairs consistent and debuggable |

## 7. Language boundary

v1 is English-only: English tokenizer, lexicon, morphology, gazetteer, taxonomy. `0grammar-zh`
is a **separate repository and separate model**. The core stays language-pack ready: tokenizer
is a swappable artifact, model config is declarative, taxonomy is data, the ONNX contract is
language-agnostic. No Chinese data, tokens, or morphology enter this repository.

## 8. Explicit non-goals for v1

As-you-type inline correction, autocomplete, passive monitoring, cloud inference, chat, account
system, sync, telemetry, iOS keyboard extension, macOS and Linux builds, multi-language, and
religious reading material.

