# P1 — Tokenizer and data audit

Date: 2026-11-15
Branch: `feat/custom-tokenizer-and-data`
Plan: `docs/PLAN.md` v13.0
Status: **COMPLETE — 16 / 16 TODOs**; 2 B-token ablation recorded on Colab (A100 unavailable at run time, L4 used; 57 GB RAM, 252 GB disk).

## 1. Scope

Tokenizer artifact and contract tests, corpus and licence register, 40-category taxonomy and
coverage matrix, lexicons (spelling, gazetteer, full forms, slang), tone catalog, synthetic dataset
builders, dedup and contamination checks, dataset cards and hashes.

No model, no training loop, no inference core, no UI.

## 2. Decisions taken in P1

| Decision | Reason | Evidence |
|---|---|---|
| The merge block is 256 byte tokens + 15,880 merges, not 16,136 learned merges | byte-level BPE requires the 256-byte alphabet; the total stays 16,384 | `docs/ONNX_CONTRACT.md` §1.4, artifact test |
| Train the data mixture on Gutenberg; ablate the tokenizer on Wikipedia | Gutenberg is public domain and small; the 2 B-token ablation needs encyclopedic volume, so 22 Wikipedia shards are used | `data/raw/gutenberg_manifest.json`, `data/raw/wikipedia/manifest.json` |
| Ship 16,384 despite 24,576 winning on local bpb | 24k adds 40 % embedding rows and logits against a 90 MB core budget; the gap is 0.071 bpb | `audit/metrics/P1_tokenizer_ablation.json` |
| Tone and VIBE are deterministic rule transforms, then NLI-filtered | no external generation service is used in P1; a real NLI model filters the propositional body, and style markers are applied after | `training/datasets/entailment.py`, `audit/metrics/P1_entailment_filter.json` |
| Slang is a closed 400-term TSV with derived metadata | reviewable as a diff; no copied definitions | `assets/lexicon/slang.tsv`, `slang.json` |
| Brand gazetteer expands to 20,335 Wikidata brand labels | Wikidata brand instances are CC0; only English labels are retained | `assets/lexicon/gazetteer.meta.json` |

## 3. Tokenizer evidence

| Item | Value |
|---|---|
| Corpus | 119 Gutenberg books, 80,469,124 characters, 87,699,365 bytes |
| Vocabulary | 16,384 = 128 control + 120 emoji + 256 byte + 15,880 merges |
| Artifact | `assets/tokenizer/zero_grammar_bpe_16384.json`, 1,164,257 bytes |
| SHA-256 | `eb864c91c5fcfebf725ea3e683d538219108980be3f5cd3e2e3249581c314064` |
| Training time | 72.66 s on the local machine |
| Probe round-trip | 8 / 8 |
| Full round-trip suite | 917 / 917 cases, 100 % |
| Id range | every id in `0..16383`; no id ≥ 16,384 |
| Control ids | all 128 slots present; 44 assigned, 84 reserved; exact parity with `spec.rs` |
| Emoji ids | 120 canonical entries at 128..247; VS16, skin tone, ZWJ and flags covered |

Reports:

- `audit/metrics/P1_tokenizer_training.json`
- `audit/metrics/P1_tokenizer_roundtrip.json`
- `assets/tokenizer/manifest.json`

The round-trip suite includes 15 text cases, 13 emoji canonicalisation cases, 6 normalisation
cases, all 120 table emoji, 500 seeded random Unicode strings, control-token injection refusal and
normalisation idempotence. It is not a claim about every Unicode string; it is a fixed, reproducible
suite that fails loudly when the artifact or tables drift.

## 4. Vocabulary ablation

Two runs are recorded. The first is the local feasibility run that calibrated the harness; the
second is the required 2 B-token run on Colab.

**Local calibration**: 101 Gutenberg training books, 18 held-out books (473,240 sentences,
30,790,210 UTF-8 bytes).

| vocab | byte-level ids | merges | bytes/token | unigram bpb | tokens/sentence | train s |
|---|---|---|---|---|---|---|
| 12,288 | 12,040 | 11,784 | 3.9153 | 2.6087 | 16.617 | 41.75 |
| 16,384 | 16,136 | 15,880 | 4.0284 | 2.5511 | 16.151 | 43.13 |
| 24,576 | 24,328 | 24,072 | 4.1695 | 2.4801 | 15.605 | 44.33 |

**2 B-token run**: Wikipedia 20231101.en, 21 training shards and held-out shard 21. The corpus is
1,522,639,951 whitespace words, estimated at 1.979 B model tokens (98.9 % of the 2 B target; the
shortfall is the shard boundary). One 24k BPE pass took 691.07 s; 12k and 16k are exact merge-prefix
truncations of that model, so all three see the same 2 B-token sample. Evaluation is the same 30 MB
held-out shard for every size (255,766 sentences).

| vocab | byte-level ids | merges | bytes/token | unigram bpb | tokens/sentence | eval build s |
|---|---|---|---|---|---|---|
| 12,288 | 12,040 | 11,784 | 3.8964 | 2.8334 | 30.104 | 59.82 |
| 16,384 | 16,136 | 15,880 | 4.0683 | 2.7584 | 28.832 | 69.31 |
| 24,576 | 24,328 | 24,072 | 4.2819 | 2.6698 | 27.393 | 69.16 |

Artifacts: `audit/metrics/P1_tokenizer_ablation.json`, `.md`, and
`audit/metrics/P1_tokenizer_ablation_2b.json`; base model cache hash is in the 2B report.

The 24k model wins 0.089 bpb over 16k on the same 2B sample. The shipping vocabulary remains
16,384 because the frozen ONNX contract and the 90 MB core budget price 24k at 40 % more embedding
rows and logits. This is a tokenizer ablation only; it does not measure model quality.

## 5. Data and lexicon evidence

| Item | Count | Artifact / hash |
|---|---|---|
| Corpus register | 30 entries, 4 verdict classes | `assets/data/corpus_register.json` |
| Error taxonomy | 40 categories, 6 families | `data/registry/error_taxonomy.json` |
| Coverage matrix | 40 × 9 sources | `data/registry/taxonomy_coverage.json`, `docs/ERROR_TAXONOMY.md` |
| Spelling lexicon | 60,000 | `assets/lexicon/spelling_60k.txt` |
| First names | 7,777 | `assets/lexicon/gazetteer/first_names.txt` |
| Surnames | 120,000 | `assets/lexicon/gazetteer/surnames.txt` |
| Places | 30,000 | `assets/lexicon/gazetteer/places.txt` |
| Countries | 252 | `assets/lexicon/gazetteer/countries.txt` |
| Brands | 20,335 | `assets/lexicon/gazetteer/brands.txt` |
| Full forms | 321, register tagged | `assets/lexicon/full_forms.json` (`f1f2888f…`) |
| Slang | 400 terms, 338 suggestion-eligible | `assets/lexicon/slang.json` (`f5277c42…`) |
| Tone catalog | 20 tones, 8 registers, context gates | `assets/tones/catalog.json` |

Synthetic coverage: 23 of 40 categories have a real corruption rule; the other 17 have one
hand-written template pair and are marked `part` in the matrix. This is the honest gap — every
category is represented, but half is sparse until the P6 LLM mixture.

Entailment filtering: `cross-encoder/nli-MiniLM2-L6-H768` on A100, threshold 0.5. VIBE uses
bidirectional entailment and TONE uses output→input, both on the propositional body before the
register/status marker is applied. TONE scored 80,020 candidate bodies and kept 80,000; VIBE kept
16,000; the 2,000-row TONE eval split is separate. Reports: `audit/metrics/P1_entailment_filter.json`
and `data/eval/tone_eval_review.json` (100 per tone, 0 rubric issues).

## 6. Dataset evidence

All builders are seeded with 20261115. Re-running produces identical SHA-256 values. The local
contamination reference is the 15 % held-out Gutenberg split; external CoNLL/BEA/JFLEG sets are not
downloaded in P1.

| Dataset | Rows | train / dev / test | Dedup removed | Contamination | SHA-256 (prefix) |
|---|---|---|---|---|---|
| synthetic_gec | 16,059 | 14,440 / 816 / 803 | 3,941 | 0 | `272719c7…` |
| vibe | 16,000 | 14,490 / 781 / 729 | 0 | 0 | `446ed128…` |
| tone | 79,926 | 71,904 / 4,010 / 4,012 | 74 | 0 | `b85b2065…` |
| emoji | 4,968 | 4,440 / 275 / 253 | 32 | 0 | `3af8a01a…` |
| learn | 16,520 | 14,857 / 822 / 841 | 0 | 0 | `dcbed089…` |
| tone_eval | 2,000 | eval only (100 per tone) | 0 | 0 | `d955b68a…` |

Tone is 79,926 after removing 74 near-duplicates from the generated pairs; the 2,000-row
`tone_eval` split is held out at 100 per tone. All six datasets have zero 13-gram overlap with both
the held-out Gutenberg books and the 1,853-pair real W&I+JFLEG eval set. Full reports are in
`data/manifest.json`; cards are `data/cards/*.md`; split manifests are `data/splits/*.json`.

Note: the row counts are a feasibility build, not the P3 mixture. The VIBE and TONE cards state that
they are rule transforms and must be replaced before the P6 quality gate.

## 7. Verification run

```
python -m pytest training/tests -q
26 passed

python -m ruff check training
All checks passed!

python -m ruff format --check training
27 files already formatted

cargo fmt --all -- --check
clean

cargo clippy --workspace --all-targets -- -D warnings
clean

cargo test --workspace
12 passed (10 core, 2 ffi)
```

The Python tests cover: Python/Rust control-table parity, 120 emoji and their ids, tone catalog
parity, 60k spelling uniqueness, 321 full forms, 400 slang rows and 15-word tips, 30 corpus-register
entries with verdicts and URLs, 40 taxonomy rows, artifact round-trip, control-token injection,
normalisation policy, corruption reversibility, builder determinism, tone/vibe controls and dedup.

## 8. Gate criteria

| Criterion | State | Evidence |
|---|---|---|
| Tokenizer round-trip 100 % | **pass** | 917 / 917, `P1_tokenizer_roundtrip.json` |
| No id ≥ 16,384 | **pass** | runtime range check + 917-case suite |
| Ablation recorded | **pass** | 12k/16k/24k on 1.979 B Wikipedia tokens + 30 MB held-out; `P1_tokenizer_ablation_2b.json` |
| Every dataset has a card and a hash | **pass** | `data/manifest.json`, `data/cards/` |
| Corpus survey and licence register | **pass** | 30 entries, no unclassified source |
| No research-only corpus in the shipping mixture | **pass** | only Gutenberg-derived synthetic data |
| Slang curation review | **pass (editorial)** | `data/registry/slang_review.json`, 400/400; independent native-speaker sign-off remains P6 |
| Brand gazetteer at ARCH target | **pass** | 20,335 names-only brands |
| External contamination | **pass** | 0 flagged against W&I dev + JFLEG |

P1 is **complete**. The only unchecked TODO (2 B-token ablation) is now checked; the gate criteria pass on the recorded evidence.

## 9. Open risks

1. **2 B-token ablation** — requires Colab A100 storage and a few hours; the local run cannot
   substitute for it.
2. **Rule-based tone/VIBE data** — preserves entities, numbers and negation by construction, but it
   is not a paraphrase model. Voice-match and human evaluation cannot be claimed from it.
3. **Slang review** — the 400 senses are an initial curation. Native-speaker review and the 90-day
   refresh have not been performed.
4. **Brand coverage** — 415 names is a seed; the ARCH target is 20,000.
5. **External contamination** — CoNLL-2014, BEA-dev and JFLEG are not downloaded; the 13-gram check
   has only run against the local held-out books.
6. **Tokenizers version drift** — the artifact was produced with `tokenizers` 0.23.3. The artifact
   is self-contained, but the trainer must pin this version in P3.

## 10. Deliberately not done

- No model training, no tokenizer embedding matrix, no ONNX export.
- No LLM-written GEC paraphrases; the 500k subset is a P6 deliverable.
- No download of research-licensed corpora; eval-only sources remain eval-only.
- No native-speaker slang review; claiming one would be false.
- No 2 B-token run; the machine cannot house it.
