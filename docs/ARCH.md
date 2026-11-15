# Architecture

## 1. Shape of the system

```
┌──────────────────────────── Tauri v2 shell ────────────────────────────┐
│ WebView: TypeScript + Tailwind, glass card, diff, Insights             │
└──────────────▲─────────────────────────────────────▲───────────────────┘
               │ typed IPC (batched, ≤1 ms)          │ events
┌──────────────┴─────────────────────────────────────┴───────────────────┐
│ crates/zero_grammar_core — one implementation, three v1 platforms (Android, iOS, Windows)          │
│  spec/        token ids, taxonomy, config parsing                      │
│  tokenizer/   BPE + canonicalisation + special tokens                  │
│  engine/fix/  encoder pass → heads → candidate solver → verifier        │
│  engine/vibe/ encoder + latent steps + span/decoder + verifier          │
│  engine/tense/ verb selection + morphology table                        │
│  engine/learn/ short explanation decode                                 │
│  verify/      invariance, entailment head, ratio, confidence            │
│  lexicon/     SymSpell, gazetteer, full-form, morphology                │
│  memory/      habit codec, ledger, fusion, hygiene                      │
│  platform/    UIA · AX · X11 · Android · iOS                            │
└──────────────▲─────────────────────────────────────────────────────────┘
               │ ort (ONNX Runtime)
   encoder.onnx · decoder_prefill.onnx · decoder_step.onnx  (INT8, 50 MB)
```

## 2. Budgets

| Resource | Budget | Notes |
|---|---|---|
| Parameters | 50.0 M | 8L encoder, 2L decoder, tied 16,384 embedding |
| Artifact bytes | ≤ 55 MB | 41 + 2 + 7 MB INT8 graphs + ~5 MB assets |
| Core RSS (desktop) | ≤ 90 MB | weights mmap'd, arena capped, one window in flight |
| Total app RSS (desktop) | measured and published | WebView2 adds 50–70 MB; not hidden |
| Core RSS (mobile) | ≤ 110 MB | measured per device; iOS Share Extension only |
| Cold start | ≤ 700 ms to ready | model mmap + session warmup |

## 3. FIX

```
normalize → mask protected spans → encode (≤256 tok) → heads →
candidate solver (Rust, <0.5 ms) → verifier → diff
```

**3.1 Spelling.** SymSpell index over a 60k lexicon (edit distance ≤2, prefix 7) plus a
Double-Metaphone index. The model does not spell: it *scores* at most 8 candidates supplied by the
solver, and the solver enforces `distance ≤ 2` **and** (same first letter **or** phonetic match).
Unknown tokens and rare names are left alone.

**3.2 Full form.** Contractions normalise when they are errors (`dont`, `im`, `cant`, `wont`).
Abbreviations expand under a tri-state toggle — `Off`, `Smart` (default), `Always` — from a
300-entry register-tagged table. Precedence: an explicit toggle beats the "written twice" heuristic,
which only suppresses expansion in `Smart` mode. Never inside protected spans.

**3.3 Names and entities.** Three layers: (1) gazetteer — 100k names/surnames, 30k places, 20k
brands; (2) context rules — unknown capitalised mid-sentence token, all-caps ≤6, mixed case
(`iPhone`, `McDonald`), tokens after `Mr/Dr/Prof`; (3) personal Bloom filter (16,384 bits, k=4,
~0.02 % false-positive at 500 entries) that remembers names the user kept.

Homographs are handled explicitly: tokens in a 400-entry "common word / proper noun" list
(`will`, `mark`, `bill`, `may`, `rose`, `grace`, `hope`, `paris`, …) are **frozen unless** the
lowercase form is ungrammatical in context (determiner + noun position, sentence start with a
following verb). The default is protection, not correction. Only `john→John`-class capitalisation
is allowed, and only when the token is not sentence-initial and the lowercase form is a
high-frequency gazetteer entry.

**3.4 Why FIX cannot hallucinate.** Every output token is either copied from the input or selected
from a closed candidate set (dictionary, gazetteer, morphology table, full-form table, closed-class
lists). There is no free vocabulary in the FIX path. Abstention is a valid, visible outcome.

**3.5 Edit tag set.** `KEEP`, `DELETE`, `REPLACE_CAND`, `APPEND_CAND`, `MERGE`, `SPLIT`,
`TRANSFORM_CASE`, `TRANSFORM_VERB`. `MERGE` and `SPLIT` exist precisely for cases like
`alot → a lot`; the earlier draft omitted them.

**3.6 1,000 words.** Sentence-aligned packing into ≤256-token windows with 64-token overlap. An
edit touching a boundary re-runs only the overlapping window; conflicting overlapping edits are
resolved by preferring the edit whose window has the higher confidence, with ties broken toward the
earlier window. One window in flight; streaming results; hard rejection above 1,000 words.
Mobile soft-caps at 600 words with an explicit "process 1,000" opt-in, because a budget phone needs
3–5 s at the full cap.

## 4. VIBE

**4.1 Length contract.** ≤120 words (≤64 generated tokens): full rewrite. 121–200 words: span-edit
only, no free generation. >200 words: rejected with a clear message. This resolves the impossibility
of generating 300 words in 120 ms on a 9.4 M decoder.

**4.2 Deliberation.** 2–4 `<THINK:i>` steps, each one decoder step whose output is discarded. Hard
cap 4 steps and 12 ms, enforced by a budget counter in Rust, not by model goodwill. The UI shows a
"Thinking · N ms" chip and the app discloses the mechanism in onboarding and About.

**4.3 Emoji.** Whitelist only, max 2, position-scored, suppressed in Professional unless the toggle
is on. Emoji are canonicalised before tokenisation (VS16 removed, ZWJ sequences mapped to their base
entry, skin tones folded) so one visual emoji is always one id.

**4.4 Meaning verification.** Three checks, all inside the 55 MB budget:
1. **Invariance rules** (deterministic, 100 % required): entities, numbers, URLs, negation,
   quantifiers, and protected spans must be preserved.
2. **Entailment head** — a distilled 8 M cross-encoder trained on NLI data, shipped inside the
   bundle; threshold tuned on a held-out set to 0.97 precision at the operating point.
3. **Ratio and structure**: length ratio 0.7–1.4, no clause deletion beyond 1, no new claims.

Failure ladder: fewer edits → span-edit only → FIX-only → original. The ladder is deterministic and
logged; the UI shows which rung produced the result.

**4.5 Gen Z slang.** A seventh vibe, and the only one that ships with a warning.

- **Closed lexicon.** 400 curated terms with senses, offensiveness score (0–3), region, first-seen
  date, review date, and half-life. The model selects from the lexicon; it never invents slang.
- **Density.** At most two terms per message, from one family, never in a sentence that also
  carries a different register marker.
- **Automatic suppression.** Off in Professional, Elegant, and in any context flagged as
  condolence, legal, medical, complaint, or professional email. The user can force it, and the
  app says why it was suppressed.
- **Decay.** Terms are marked `dated` after 24 months and `retired` after 36; a shipped lexicon
  that is more than 90 days old triggers an in-app note that slang may feel stale.
- **First use.** A one-time dialog states that Gen Z slang reads as very informal and can land
  badly in the wrong context. No nagging afterwards.

**4.6 Status tones.** Twenty voices, grouped as Feelings, Work & Study, Activities, Breaks and Adult
(full catalog and style profiles in `docs/TONES.md`).

- **Pinned row, never removed.** Professional, Gen Z, Energetic, Casual and Funny are always present,
  plus one user-pinned slot. In an unsafe context a pinned chip is **disabled with a reason**, not
  hidden.
- **Recommended row.** Up to four tones ranked by
  `0.6 · context_match + 0.3 · smart_priors + 0.1 · recency`, after hard filters that drop any tone
  whose allowed contexts do not match. Below 0.55 context confidence, no recommendations appear.
- **Hard safety gates.** Sensitive contexts allow only the `sensitive_safe` set; playful and
  mock-heroic tones are dropped before ranking, not down-weighted.
- **Structured style.** Each tone is a profile (brevity, warmth, formality, energy, emoji policy,
  caps, slang allowance) rather than a free-form instruction, which keeps the training pairs
  consistent and makes failures debuggable.
- **Cost.** `tone_logits` is 20 × 512 = 10 K parameters; ranking is 20 dot products (< 0.1 ms);
  generation uses the same decoder and the same verifier as Vibe.

**4.7 Adult mode.** Off by default, enabled only after an 18+ confirmation.

- `Naughty` (id 66) is playful and flirtatious, deliberately **not explicit**. A request that would
  require graphic content falls back to the nearest safe tone and says so.
- Hard blocks with no partial output: minor references, non-consent, coercion, incest. Ambiguity
  resolves to refusal.
- Never auto-recommended, even with Smart Mode priors; reachable only through `More → Adult`.
- Outside adult mode, FIX still corrects adult text normally and **preserves profanity** rather than
  censoring it. Moralising is a correctness bug.

**4.8 Islamic tone.** `<VIBE:ISLAMIC>` (id 51) is style only: respectful, warm, no slang, no emoji by
default, never mock-heroic, never flirtatious. It styles the user's own sentence and never produces
scripture or rulings. It is never combined with `Naughty`.

**4.9 Brand surface.** The About block and the creator row are deterministic UI over
`assets/brand.json`: zero parameters, zero training, sub-millisecond lookup, and no ability to touch
user text. Links are allowlisted and open only on an explicit click. The model is never trained on
brand strings, because a model that emits a handle when it sees a name will eventually emit it in a
job application (`docs/BRAND.md` §5).

## 5. LEARN

**5.1 Tips.** One sentence, ≤15 words, anchored to the taxonomy category so the tip matches the
ledger entry. Generated only on an explicit click, cached per category, and never injected into the
user's text. A tip that fails to improve its category is suppressed (see 5.3).

**5.2 Slang explanations.** When the selection or the rewrite contains a lexicon term, LEARN adds one
≤15-word line: meaning, register, and when to avoid it. Example: "rizz — charm or charisma; Gen Z
slang, not for work email." Labelled Slang, sharing the taxonomy colour system.

**5.3 Habit and learning loop.** Every fix records an opportunity and, when wrong, an error per
category. Mastery is a decayed Beta posterior; resolution needs three consecutive clean
opportunities; reviews are scheduled at 1/3/7/16/35 days. Full design in
docs/HABIT_AND_LEARNING.md; the audit that forced it is
udit/2026-11-15_habit_learning_audit.md.
## 6. Execution providers and platforms

Probe order: CUDA → DirectML → CoreML → NNAPI → CPU. A probe failure is logged and falls through;
it never blocks startup. CPU path pins `intra_op = physical cores − 1`, `inter_op = 1`, and caps the
arena.

| Platform | Trigger | Editable signal | Insert mechanism |
|---|---|---|---|
| Windows | low-level mouse hook + UIA | `ValuePattern.IsReadOnly`, `TextPattern` | UIA `SetValue` / clipboard paste |
| macOS (post-v1) | AX selection | `AXTextArea` settable attribute | AX set value / `CGEvent` paste |
| Linux X11 (post-v1) | `PRIMARY` owner | AT-SPI editable state | clipboard paste |
| Linux Wayland (post-v1) | portal / global shortcut only | best effort | clipboard paste |
| Android | `ACTION_PROCESS_TEXT` | `EXTRA_PROCESS_TEXT_READONLY` | return replacement text |
| iOS | Share Extension | extension context | return replacement text |

## 7. Smart Mode fusion

```
score(vibe) = 0.7 · softmax(encoder_vibe_logits) + 0.3 · prior(vibe)
```

Priors are the EMA values in `habit_state.bin` (α = 0.2, cold start = uniform). The fusion runs in
fixed-point-free f32 over 6 + 12 elements: < 0.1 ms, measured in P5. Without Smart Mode the encoder
scores stand alone. No raw text is involved at any point.

## 8. Degradation ladder

GPU → CPU; deliberation 4 → 2 → 0; multi-window batch → sequential; FIX-only fallback; abstain.
Every step is observable in logs and reflected in the UI (no silent quality loss).

## 9. Failure behaviour

| Failure | Behaviour |
|---|---|
| Model missing or hash mismatch | actions disabled with "Model unavailable"; repair flow offered |
| ORT session fails | CPU retry once, then disabled state, never a crash |
| Corrupt habit file | discarded, zeroed, app continues |
| Corrupt ledger | quarantined to `mistakes.db.corrupt`, fresh schema, user notified |
| Selection target disappeared | action aborts, clipboard restored |
| Disk full | ledger writes fail closed; corrections still work |




