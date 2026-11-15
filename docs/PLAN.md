# 0grammar — Master Plan v3.1

Date: 2026-11-15. Status: implementation started (P0).
Owner: j1s4nn. Repo: https://github.com/j1s4nn/0grammar (private).
Language scope: **English only**. A separate Chinese project is planned (§0.1).
Companion docs (created during P0): `docs/ARCH.md`, `docs/ONNX_CONTRACT.md`, `docs/MEMORY_FORMAT.md`, `docs/SLO.md`.

---

## 0. Product definition

0grammar is a selection-driven, fully offline English writing assistant for desktop and mobile.
It never runs inference in the background, never captures keystrokes, and never sends text anywhere.
It acts only when the user selects non-empty text and clicks an action.

Three user actions:

| Action | What it does | Cost |
|---|---|---|
| `FIX` | Spelling + grammar + punctuation + capitalization + full-form + name-safe correction | 1 encoder pass, 5–18 ms |
| `VIBE:*` | Tone rewrite preserving meaning, with brief on-device deliberation and 1–2 contextual emoji | 60–150 ms |
| `LEARN` | One-sentence, color-coded grammar tip for the mistakes present | 60–90 ms, lazy |

Non-goals for v1: as-you-type squiggles, autocomplete, passive monitoring, telemetry, cloud inference, chat.

### 0.1 Language scope and the Chinese project

0grammar v1 is **English-only**: English tokenizer, English spelling lexicon, English morphology, English gazetteer, English error taxonomy. No multilingual claims.

A second product — `0grammar-zh` — is planned as a **separate repository and separate model**. The core stays reusable by design:

- tokenizer is a swappable artifact (`tokenizer.json` + special-token map), not hardcoded;
- the model config is declarative (`config.json`: vocab, layers, dims, task heads);
- the error taxonomy is a data file (`taxonomy.json`), not Rust enums baked into logic;
- the ONNX contract is language-agnostic (`input_ids`, `attention_mask`, `task_id`);
- the UI is language-neutral except for locale strings.

That keeps v1 honest and makes the Chinese project a language-pack port, not a rewrite. No Chinese data, tokens, or morphology enter this repo.

---

## 1. Verified environment (2026-11-15)

### Local

| Item | State |
|---|---|
| Workspace | `C:\Users\jisan\OneDrive\Desktop\Extra\0grammar` — empty, not a git repo |
| GitHub | `j1s4nn/0grammar` private, empty, no default branch |
| `gh` | authenticated as `j1s4nn`, HTTPS + PAT in keyring |
| Node / npm | 24.15.0 / 11.12.1 |
| Python (Windows / WSL) | 3.14.6 / 3.12.3 |
| Rust | **not installed** (install rustup 1.90+ in P0) |
| WSL | Ubuntu, v2, workspace mounted at `/mnt/c/...` |
| Secrets | `~/.config/kilo/kilo.jsonc`, `~/.config/kilo/secrets/{colab,github,huggingface,wandb,telegram}.env` |
| SSH keypair | **absent** — generate ed25519 in P0 (Colab CLI does not need it) |

### GPU (probed live, session `a100probe`, then released)

| Property | Value |
|---|---|
| GPU | **1 × NVIDIA A100-SXM4-40GB** (40 GB VRAM, SM 8.0) |
| GPUs per runtime | **1** (Colab does not multi-GPU) |
| Host RAM | 89.6 GB |
| vCPU | 12 |
| Disk | 236 GB free under `/content` |
| Torch / CUDA | 2.14.1+cu130 |
| BF16 | supported |
| Colab CLI | `google-colab-cli` 0.7.4 (0.8.0 available), OAuth2 token valid |
| Compute balance | **250.33 units**, 0 active assignments, no unit burn observed from the probe |
| Auth | token already valid → **no consent link required**; CLI reprints a link automatically only if the token is revoked |

Note on "A100 80 GB": this account allocates **A100 40 GB VRAM** with ~90 GB host RAM. 40 GB is ~4–7× more than this model needs (measured peak 5.8 GB at batch 32 × 512). H100 80 GB may be available on this tier but is unnecessary; it will be probed only if P3 throughput disappoints.

---

## 2. Architecture

```
Tauri v2 shell (WebView + TS/Svelte + Tailwind)
        │ typed IPC, batched, <1 ms
crates/zero_grammar_core  ← single implementation for all platforms
  ├ tokenizer       16,384 BPE + 16 control tokens + 120 emoji tokens
  ├ engine/fix      encoder pass → tag/spell/fullform/name heads → Rust constraint solver
  ├ engine/vibe     encoder + 2–4 latent steps + span decoder + verifier ladder
  ├ engine/learn    decoder ≤16 tokens, taxonomy-anchored
  ├ verify          entity/URL/number/negation invariance, NLI, length ratio
  ├ lexicon         SymSpell 60k + gazetteer 100k + full-form table 300
  ├ memory          habit_state.bin (<512 B) + mistakes.db (≤10 MB)
  ├ hygiene         3-day cache TTL, ledger eviction, manual purge
  └ platform        Win UIA / macOS AX / X11 / Android PROCESS_TEXT / iOS extension
        │ ort: CUDA → DirectML → CoreML → NNAPI → CPU
encoder.onnx (~41 MB int8) + decoder_step.onnx (~9 MB int8)
```

---

## 3. FIX — the zero-hallucination engine

Pipeline (single pass unless flagged):

```
1  normalize (Unicode NFC, smart quotes policy, whitespace)
2  protect spans: URL, email, @handle, #hashtag, code, version numbers,
   decimals, emoji, and NAME spans (see 3.3)
3  encoder forward (256-token window; 64 in hot path)
4  heads: edit tags | error probability | spell gate | full-form class | name/case class
5  Rust constraint solver (<0.5 ms) — edits only from allowed sets
6  verifier: protected spans byte-identical, no content-word deletion,
   length ratio 0.9–1.15, confidence ≥ τ
7  emit diff + ledger write; else abstain and return original text
```

### 3.1 Spelling

- Candidates come from a **SymSpell index over a 60k English lexicon** (edit distance ≤ 2, prefix-length 7) plus a Double-Metaphone phonetic index, so a misspelling can never be "corrected" into an unrelated word.
- The encoder's contextual probability re-ranks at most 8 candidates; the solver requires `p(context) ≥ τ_spell` and `edit_distance ≤ 2` and same-leading-letter **or** phonetic match.
- Typical coverage: `recieve→receive`, `definately→definitely`, `seperate→separate`, `alot→a lot`, `teh→the`, `adress→address`, `occured→occurred`.
- Bounded by design: unknown tokens, rare names, and slang are left alone rather than guessed.

### 3.2 Full form (abbreviation / contraction expansion)

- **Contractions are always normalized** when they are errors: `dont→don't`, `im→I'm`, `cant→can't`, `wont→won't`, `its (possessive misuse)→it's` (only with clause context).
- **Abbreviations expand under a three-state toggle** exposed in the card:
  - `Off` — never expand.
  - `Smart` (default) — expand only unambiguous, register-appropriate items: `u→you`, `pls→please`, `thx→thanks`, `tmrw→tomorrow`, `msg→message`, `btw→by the way`, `idk→I don't know`, `asap→as soon as possible`.
  - `Always` — expand every lexicon hit, including `FYI`, `PFA`, `ETA`, `IMO`.
- 300-entry curated table with register tags; **never** expands inside protected spans; never expands an acronym the user wrote twice in the same text (signals intentional usage).

### 3.3 Name and entity protection

Three layers, all local:

1. **Gazetteer** — 100k first names/surnames (global top lists), 30k places, 20k brands/products, compressed to ~1 MB with a DAWG.
2. **Context heuristic** — a capitalized mid-sentence token that is not in the dictionary is treated as a proper noun and frozen. All-caps tokens of length ≤ 6, mixed-case (`iPhone`, `McDonald`, `O'Brien`), and tokens adjacent to titles (`Mr`, `Dr`, `Prof`) are frozen.
3. **Personal lexicon Bloom filter** — 2 KB, 8k bits, in the ledger file. Every frozen token the user keeps is inserted (case-folded). Later tokens matching the filter are frozen automatically. No raw text stored; false positives only cause *fewer* edits, never wrong ones.

Allowed exceptions, high confidence only: `john→John`, `paris→Paris`, `monday→Monday`, `english→English` — applied only when the lowercase form is a high-frequency gazetteer/dictionary entry and the token is not sentence-initial.

Hard rule: a protected span is **byte-identical** in output, verified in stage 6. Gate: 0 modifications on 500 synthetic name/URL/brand texts.

### 3.4 Why this cannot hallucinate

Output tokens are selected from the input vocabulary or from closed candidate sets (dictionary, gazetteer, full-form table). The model ranks; it cannot invent free text in FIX. Abstention is a valid outcome and is shown to the user as "No confident fix".

### 3.5 Length policy — 1,000 words per fix

Hard cap: **1,000 words per FIX action** (~1,300 tokens at 1.3 tokens/word).

Recommendation adopted, with these conditions:

1. **Sentence-aligned windowing, never mid-sentence cuts.** Sentences are packed into 256-token windows with 64-token overlap; an edit that touches a window boundary triggers one re-run of the overlapping window only. Quality is preserved because articles/agreement almost always resolve inside a sentence.
2. **Streaming, not blocking.** The first window renders in <40 ms; remaining windows stream in as they finish, with a thin progress line. The user never waits for the whole document to see the first corrections.
3. **Bounded memory.** One window in flight at a time. Peak RAM is unchanged (~95 MB core) whether the input is 20 words or 1,000 words.
4. **Hard block above the cap.** Selections over 1,000 words are rejected with "Select up to 1,000 words" — never silently truncated, because silent truncation is a correctness bug.
5. **Tiered latency SLO.** ≤64 tokens stays the interactive fast path (p50 ≤10 ms, covers ~95 % of real selections). 1,000 words: p50 ≤250 ms desktop, ≤600 ms mobile, progressive.
6. **VIBE and LEARN are capped lower**: VIBE 300 words (rewriting 1,000 words risks meaning drift and costs seconds), LEARN 1,000 words but only the first 5 distinct error categories are explained.

Why not larger: beyond ~1,300 tokens the per-window merge logic and the false-positive surface both grow faster than user value, and 1,000 words already covers an email, a post, a cover letter paragraph, or a full chat message.

---

## 4. VIBE — brief deliberation, meaning preserved

```
encode → 2–4 silent <THINK:i> steps (≤4 steps, ≤12 ms) → span-edit decode
      → emoji slot selection (whitelist, max 2) → verifier ladder
```

- Deliberation is **latent**: thought tokens are never rendered and never shown as text. A "Thinking · 8 ms" chip is displayed while it runs, per product requirement.
- Decoder may replace phrases, adjust cadence, and reorder clauses; it may not introduce entities, numbers, or claims.
- Verifier ladder on failure: fewer edits → lighter vibe → FIX-only → original.
- Emoji: professional context suppresses emoji unless the toggle is on; casual/energetic allow 1–2; all emoji come from the 120 whitelisted tokens.
- Hard disclosure strings live in onboarding, About, and Settings.

### 4.5 Tense mode (post-fix refinement)

After a FIX is shown, a segmented control appears: **Present | Past | Future**. It re-renders the corrected text in the chosen tense without touching anything else.

- **Control tokens:** `<TENSE:PRESENT>`, `<TENSE:PAST>`, `<TENSE:FUTURE>` (3 of the 16 reserved control slots).
- **Two-part engine:** the model decides *which* verbs and auxiliaries to shift and what aspect to use; a deterministic morphology table (~8k English verbs, irregulars included) produces the surface form. The model never spells a verb — that removes the classic irregular-verb hallucination class.
- **Scope of change:** finite verbs, auxiliaries, and copulas only. Nouns, entities, numbers, names, punctuation, and protected spans remain byte-identical.
- **Temporal adverbials are NOT rewritten.** If the text says "yesterday" and the user selects Future, the app shows a warning chip ("time reference conflicts with Future") and requires confirmation. Silently rewriting "yesterday" to "tomorrow" would change meaning.
- **Original is preserved.** The control is non-destructive: `Esc` or "Original" restores the pre-tense text; the diff view updates live.
- **Latency:** ~40–90 ms (encoder pass reused, ≤24 verb-form decisions, no free generation).
- **Training:** tense-parallel triples synthesized from templates plus LLM generation, filtered so that **the only differences are verb forms** (token-level constraint), with 40k human-checked examples in the eval split.
- **Gates:** verb-form accuracy ≥97 %, non-verb token identity ≥99.5 %, temporal-conflict warning precision ≥95 %.

---

## 5. LEARN + mistake memory

### 5.1 Taxonomy
~40 categories mapped to ERRANT, grouped into 6 color families:
spelling/punctuation (amber), agreement (mint), articles/prepositions (blue), tense (violet), word order/collocation (teal), style/vibe (slate).

### 5.2 Two stores
| File | Size | Purpose |
|---|---|---|
| `habit_state.bin` | <512 B | hot priors: topic/vibe EMA, emoji flag, mistake bitmask, CRC32 |
| `mistakes.db` | ≤10 MB, 365 d | per-category counts, streaks, resolution, daily heatmap, cached tips |

`events.sig` = 8-byte BLAKE3 of `(category, corrected token, left bigram, right bigram)`. No sentences are stored.

### 5.3 Retention and eviction (deterministic)
1. delete `last_seen < now − 30 d` **and** `resolved/count ≥ 0.8`;
2. roll low-value rows into category aggregates;
3. if >10 MB, delete by ascending `count · e^(−age/180d)`;
4. `VACUUM`. Runs at launch and every 6 h, budget <20 ms.

### 5.4 Insights panel
Top-5 recurring mistakes with counts, 30/90/365-day trend, improving/stuck badge, family color, "practice this" (re-runs LEARN on the pattern). This is the user-visible "state record for a year".

### 5.5 Learn output
≤15 words, one sentence, anchored to the taxonomy category so the tip always matches the ledger entry. Cached per category.

---

## 6. Model: `0grammar-Nano`

| Component | Spec | Params |
|---|---|---|
| Vocabulary | 16,384 byte-level BPE (tied embedding), 16 control, 120 emoji | — |
| Encoder | 8 layers, d=512, 8 heads, GQA 4 KV, SwiGLU d_ff=2048, RMSNorm, RoPE, bidirectional | 31.4 M |
| Decoder | 2 layers, same dims, causal, cross-attention, KV cache | 9.4 M |
| Tied embeddings | 16,384 × 512 | 8.4 M |
| Heads | edit-tag, error-prob, spell gate, full-form, name/case, vibe(6), topic(12) | 0.6 M |
| **Total** | | **~50.0 M** |

INT8 ONNX: encoder ≈ 41 MB, decoder ≈ 9 MB, assets ≈ 5 MB → **bundle ≈ 55 MB**.

### Context
| Item | Value |
|---|---|
| Encoder window | 256 tokens (max) |
| Hot-path window | 64 tokens (desktop) / 160 (mobile) |
| Decoder output | ≤96 tokens |
| KV cache | ≈196 KB at 96 tokens (2 layers, 4 KV heads, fp16) |
| Max selection | **1,000 words** (~1,300 tokens), sentence-aligned 256-token windows, stride 64 |
| Effective document handling | unlimited via windowing with overlap merge |

---

## 7. Training plan and measured estimate

Measured on the live A100-SXM4-40GB (session `a100probe`, 2026-11-15): a 39.9 M-parameter encoder-style stack, batch 32 × 512 tokens, BF16, fused AdamW → **296,019 tok/s, 55 ms/step, 5.77 GB peak VRAM**. Scaling to the 50 M target with cross-attention: **~200–230 k tok/s**.

| Stage | Tokens | GPU hours |
|---|---|---|
| Pre-train (MLM + denoising/copy) | 2.0–3.0 B | 2.4–4.2 |
| Multi-task SFT (FIX/VIBE/EMOJI/LEARN) | 250 M | 0.3–0.4 |
| QAT fine-tune | 80 M | 0.1 |
| Quantize + ONNX export + parity + eval | — | 0.5 |
| **Total** | | **~4–6 A100 hours** |

Wall clock: 1–2 days including data build and Colab reconnects. Checkpoint every 500 steps to HF; every run is resumable. At 250 units balance there is ample headroom (the probe consumed no visible units).

Data: clean C4/Wikipedia for pre-train (1.2–2.0 B tokens); W&I+LOCNESS, FCE, CoNLL-2014, JFLEG for FIX (Lang-8/NUCLE dev-only); synthesized VIBE/EMOJI with entailment + invariance filtering; taxonomy-anchored LEARN explanations. MinHash dedup, 13-gram contamination check, license manifest per source.

---

## 8. Performance contract

| Metric | Target |
|---|---|
| Trigger appear after mouse-up | p95 ≤ 30 ms |
| FIX, 64 tokens, desktop | p50 ≤ 10 ms, p95 ≤ 25 ms |
| FIX, 160 tokens, mobile | p50 ≤ 45 ms |
| FIX, 1,000 words, desktop | p50 ≤ 250 ms, first window < 40 ms, progressive |
| FIX, 1,000 words, mobile | p50 ≤ 600 ms, progressive |
| Tense shift | p50 ≤ 90 ms |
| VIBE incl. deliberation + verify | p50 ≤ 120 ms, p95 ≤ 220 ms |
| LEARN | p50 ≤ 90 ms |
| Idle CPU | 0.0 % |
| AI core working set | ≤ 90 MB |
| App total desktop | measured and reported; lean mode targets ≤120 MB |
| Cold start to ready | ≤ 700 ms |

Degradation order: GPU→CPU EP, deliberation 4→2→0, multi-round→single, then abstain.

---

## 9. UI

Screens: onboarding (3 steps, includes deliberation disclosure), floating card (compact/expanded), Learn drawer, Insights, Settings, About, model status.
Design: 8 pt grid, 3 elevations, 6 category colors, contrast ≥4.5:1, motion 120–180 ms transform/opacity only, virtualized diff list, auto lean mode when frame time exceeds budget (disables blur/shadows).
Card: diff with red/green + legend, `Insert`/`Copy` primary swapped by read-only detection, 6 vibe pills, emoji toggle, Full-form tri-state, Smart Mode toggle, Refresh in header, Learn secondary, **Tense segmented control (Present/Past/Future)** after a fix.

### 9.1 Color as meaning (color-legible typography)

Color is a first-class part of comprehension, applied to the text itself, not just to decoration:

| Role | Treatment | Token |
|---|---|---|
| Removed / wrong | red-600 text, 1.5 px wavy underline, strikethrough optional | `--c-error` |
| Added / corrected | green-700 text, medium weight, subtle mint background pill | `--c-fix` |
| Protected (names, URLs, handles, numbers) | blue-600, **no underline**, lock glyph on hover | `--c-protected` |
| Unchanged | primary text color, regular weight | `--c-text` |
| Category tip | 6-family color rail on the tip card | `--c-cat-*` |
| Tense-shifted verb | violet-600, dotted underline | `--c-tense` |

Rules that keep it professional and accessible:

- **Never color alone.** Every color role also carries weight, underline style, or an icon, so it survives grayscale and color-vision deficiency.
- Palette derived from Okabe–Ito, contrast ≥4.5:1 against both light and dark surfaces.
- Errors and fixes appear in the same reading position, word-level, so the eye tracks the sentence, not a side list.
- A compact legend sits in the card footer and is expandable; the Insights panel uses the identical colors so learning transfers.
- Dark mode has its own tuned variants (not an inverted palette); high-contrast theme raises rail/underline thickness.
- `prefers-reduced-motion` and 200 % zoom keep all color meaning intact.
Keys: `Alt+Shift+G` fix, `Alt+Shift+1..6` vibes, `Alt+Shift+L`, `Alt+Shift+E`, `Esc`, `Enter`.
Accessibility: keyboard traversal, SR labels for diff, reduced motion, high contrast, 200 % zoom.

---

## 10. Storage layout

```
%APPDATA%/0grammar  (Win) · ~/Library/Application Support/0grammar (macOS)
~/.local/share/0grammar (Linux) · app-private dirs (Android/iOS)
├── habit_state.bin    <512 B
├── mistakes.db        ≤10 MB, 365 d
├── cache/*.bin        3-day TTL
├── models/{encoder.onnx,decoder_step.onnx,tokenizer.json,manifest.sha256}
└── logs/              size-capped, content-free
```

`.gitignore` (first commit): `.env`, `*.jsonc`, `*.bin`, `*.onnx`, `*.pt`, `*.safetensors`, `cache/`, `checkpoints/`, `data/raw/`, `models/`, `gen/` exceptions for signing config only.

---

## 11. Quality gates

- Harmful-edit rate ≤ 0.5 %; **critical semantic edits = 0** on 2,000-sentence held-out set.
- Protected-span modifications = 0 (URL, email, handle, code, numbers, names).
- Spelling precision ≥ 0.98 on a 5k typo benchmark; recall reported, not gated.
- Full-form precision ≥ 0.97; zero expansions inside protected spans.
- CoNLL-2014 M2 + BEA-dev + JFLEG GLEU published per release.
- VIBE: bidirectional NLI entailment ≥ 0.97; invariance suite 100 %.
- Emoji precision ≥ 0.9; LEARN ≤15 words ≥ 99.5 %.
- Fuzz: ZWJ emoji, combining marks, RTL, CJK, 5k-token selections, clipboard races, corrupt DB, disk full, clock skew.
- CI: build, unit, golden, bench (fail on >15 % regression), memory ceiling, secret scan.

---

## 12. Repo layout

```
0grammar/
├── crates/zero_grammar_core/     # engine, memory, hygiene, platform
├── crates/zero_grammar_ffi/      # C ABI for mobile
├── apps/desktop/                 # Tauri v2 + TS/Svelte + Tailwind
├── apps/mobile/                  # Tauri v2 android/ios targets
├── training/                     # tokenizer, data, model, train, export, eval
├── notebooks/                    # Colab bootstrap + runbooks
├── docs/                         # PLAN, ARCH, ONNX_CONTRACT, MEMORY_FORMAT, SLO
├── audit/                        # YYYY-MM-DD_P<n>_<slug>.md + metrics/P<n>.json
└── .github/workflows/            # ci, bench, android, ios(macos runner)
```

---

## 13. Phases and audits

| Phase | Branch | Deliverable | Gate |
|---|---|---|---|
| P0 | `chore/bootstrap` → `dev` | repo, ignores, secret scan, toolchain, SSH key, Colab/HF connectivity, docs | clean clone builds |
| P1 | `feat/custom-tokenizer-and-data` | tokenizer, lexicon/gazetteer, dataset builders, cards | round-trip 100 % incl. emoji; data stats |
| P2 | `feat/0grammar-nano-arch` | PyTorch model + tests | 49–51 M params; KV-cache exact |
| P3 | `feat/a100-training-pipeline` | checkpoints, INT8 ONNX, manifest, HF release | precision gate; ONNX parity <1e-3 |
| P4 | `feat/rust-onnx-core` | core, FFI, bench harness | FIX p95 ≤25 ms; core RSS ≤90 MB |
| P5 | `feat/smart-memory-and-cache` | habit codec, ledger, fusion, TTL, purge | 10 MB cap holds at 200k events |
| P6 | `feat/cross-platform-ui` | desktop + Android/iOS | acceptance criteria, 60 fps, a11y |
| P7 | `release/v1.0.0` | installers, README, tag | e2e green, 72 h soak |

Each phase writes `audit/<date>_P<n>_<slug>.md` (scope, decisions, evidence, benchmarks, tests, risks, gate) and `audit/metrics/P<n>.json` before the next phase starts.

---

## 14. Risks

1. Desktop total RAM <120 MB is at risk from WebView2 (40–70 MB). Core ≤90 MB is committed; total is measured per release; lean mode available; native shell fallback if absolute.
2. Wayland blocks global selection capture; documented degradation.
3. iOS requires macOS/Xcode → GitHub Actions macOS runner.
4. "Zero error" is enforced as "zero harmful edits + abstain on doubt", with published metrics.
5. Vibe rewriting is the top hallucination risk; span-edit + NLI + invariance ladder mitigates it.
6. Colab sessions are ephemeral; training is chunked, resumable, HF-checkpointed.

---

## 15. Defaults (unless overridden)

1. RAM: core ≤90 MB, total reported honestly.
2. Ledger: SQLite (`rusqlite`, bundled).
3. iOS builds: GitHub Actions macOS.
4. Mistake retention: 365 days.
5. Vibe data: LLM-generated + entailment filter; keys from local config only.
6. Shipping model trains on permissive corpora only.
7. Full-form default: `Smart`.
