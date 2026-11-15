# Data

## 1. The licensing question, stated first

0grammar is **free and non-commercial**: no price, no ads, no paid tier, no company. That changes the
licence analysis in a useful way — non-commercial corpora become usable with attribution, and
share-alike terms can be honoured by licensing the model and data cards under the same terms.

It does **not** make every corpus fair game. "Research-only" is not the same as "free app". Each
source is recorded with its exact terms, its attribution string, and the clause that permits this
use. Anything that cannot be justified stays out.

## 2. Corpus register

The machine-readable register is `assets/data/corpus_register.json` (reviewed 2026-11-15). It
records, for every source, the task, size, exact licence, source URL, redistribution rule,
attribution string and one of four verdicts: `shipping-eligible`, `eval-only`, `excluded`,
`review`. The table below is the summary; the JSON is the source of truth.

| Verdict | Corpora | Meaning |
|---|---|---|
| shipping-eligible | Wikipedia, WikiText-103, Project Gutenberg, FrequencyWords, words_alpha, US Census names, GeoNames, Unicode emoji data, synthetic sets, slang lexicon | compatible with a free, non-commercial, attributed build |
| eval-only | W&I+LOCNESS, FCE, NUCLE, Lang-8, JFLEG, CoNLL-2014, BEA-2019 dev, EFCAMDAT | no redistribution; evaluation only, never trained on |
| excluded | BookCorpus, One Billion Word, TOEFL11, ICNALE, Pushshift, X/Twitter, OpenSubtitles text | rights, privacy or platform terms cannot be satisfied |
| review | C4, OpenWebText | per-page licence and PII review not done; cannot enter the mixture yet |

Key rulings for P1:

- **W&I+LOCNESS** is released under the Cambridge CEWI licence, not CC BY-NC-SA. Clause 6 allows
  only excerpts under 100 words, so the corpus is eval-only and its text is never committed.
  **JFLEG** is CC BY-NC-SA 4.0 and is also eval-only because it is a test set.
- **FCE, NUCLE, Lang-8 and EFCAMDAT** are research-licensed. They are never redistributed and are
  not in the shipping mixture. If a free build trains on them, the resulting artifact is a build-
  time derivative and is reviewed separately in P6; by default they are evaluation-only.
- **Project Gutenberg** is public domain in the United States and supplies the P1 corpus: 119 books,
  87.7 MB, 80.5 M characters, hashed in `data/raw/gutenberg_manifest.json`.
- **C4 and OpenWebText** remain `review`; no page-level licence review has been done, so they stay
  out even though pre-training wants volume.
- **OpenSubtitles text** is excluded; only the MIT-licensed ranked word statistics from
  FrequencyWords are used, and no subtitle sentence is retained.

If a corpus cannot be justified for free distribution, it stays out. The model ships on synthetic
data plus whatever real corpora clear the register.

## 3. Synthetic generation

**3.1 GEC corruption.** Start from clean sentences and apply controlled noise: determiner
insert/delete, subject–verb agreement, preposition substitution, verb-form change, spelling noise
(edit distance 1–2 from the lexicon), punctuation insertion/deletion, word-order transposition,
and missing-capitalisation. Keep a provenance record per edit type so class balance can be audited.
Round-trip filter: corrupting then correcting with the rules must return the original exactly.

**3.2 LLM-written errorful paraphrases.** 500k samples, generated with a fixed prompt template and
temperature 0, filtered by: same entities and numbers, length ratio 0.9–1.2, and at least one
verifiable error from the taxonomy. Every retained sample stores its generator version.

**3.3 VIBE.** For each clean sentence, generate six register variants. Retain only variants where
(a) bidirectional entailment holds, (b) entities/numbers/negation are identical, (c) length ratio is
within 0.7–1.4. This filter does the heavy lifting; generation volume is 3× the retained target so
attrition is expected.

**3.4 TENSE.** Template-based triples across simple, progressive, perfect, and perfect-progressive,
including modal chains and passive voice. Filter: the only differing tokens must be verbs,
auxiliaries, or copulas. 40k human-checked examples form the eval split.

**3.5 LEARN.** Explanations generated from the fixed taxonomy, then filtered to ≤15 words and to a
category match. No free-form grammar lectures.

**3.6 EMOJI.** Placement pairs derived from VIBE outputs, restricted to the 120 canonical emoji.
Negative examples (inappropriate placement) are half the set.

**3.8 Slang lexicon.** 400 Gen Z terms, curated, versioned, reviewed every 90 days. Each entry
carries senses, offensiveness score (0–3), region, first-seen date, review date, and half-life.
Terms move to `dated` after 24 months and `retired` after 36. Offensiveness ≥ 2 is never eligible
for suggestion, only for explanation in LEARN.

**3.9 Tone data.** 20 tones × 4,000 pairs = 80,000. The catalog was pruned from 36 to 20
(`docs/TONES.md` §5), which cut the corpus by 45 % and removed four tones that could embarrass a
user in the wrong context. Generation is conditioned on the structured style profile, not on
free-form instructions. Every pair passes the standard meaning filter, plus a register check: the
output must score higher on its own tone profile than on the other 19. 100 human-checked samples per
tone form the eval split.

**3.10 Adult data policy.** The tone corpus contains flirtatious and suggestive language, never
graphic sexual content. Sources are synthetic, conditioned on the `Naughty` profile, and filtered
against three absolute exclusions: minors, non-consent, and coercion. No scraped adult corpus is
used, so there is no licence or victim-consent problem to inherit. The eval split for `Naughty` is
reviewed twice — once for tone, once for safety — and a single policy violation blocks the release.

## 4. Splits and contamination

| Split | Purpose | Rule |
|---|---|---|
| train | fitting | never contains eval sentences |
| dev | tuning | 5k, stratified by task and error class |
| test | reporting | sealed; unsealed once per release |

Contamination controls: exact sentence-hash exclusion, 13-gram overlap removal against every eval
set, and a held-out "clean native" set to measure over-correction (false positives on already-correct
text). Over-correction rate is reported alongside F0.5, because precision is this product's priority.

## 5. PII and provenance

- Input text is scrubbed of emails, phone numbers, URLs, handles, and street addresses before
  training.
- No user text from the app ever enters training. There is no upload path.
- Every generated record carries `generator`, `version`, `seed`, and `filter_result`.
- `data/manifest.json` records per-file SHA-256, row count, and the licence key it was allowed under.

## 6. Storage

Raw and derived data live outside git (`data/raw/`, `data/processed/`) and are reproducible from
scripts plus seeds. Only scripts, cards, manifests, and hashes are versioned.

## 7. Size budget

| Stage | Tokens / pairs | Disk |
|---|---|---|
| Pre-train | 2.0 B tokens | ~9 GB tokenised |
| SFT mixtures | ~1.2 M pairs | ~1 GB |
| Eval sets | ~15k items | < 50 MB |

## 8. P1 exit gate

1. Every corpus row has a licence verdict and a recorded source URL. **Pass** — 30 entries in
   `assets/data/corpus_register.json`, four verdict classes, no unclassified corpus.
2. Synthetic generators are deterministic given a seed. **Pass** — every builder is seeded
   (20261115); rebuilding produces identical SHA-256 values.
3. Contamination report is clean against all eval sets. **Pass for the available sets** — 13-word
   overlap is zero for all six datasets against both the 15 % held-out Gutenberg books and the
   real W&I+JFLEG eval sets (`data/manifest.json`, `audit/metrics/P1_contamination_external.json`).
   CoNLL-2014 and the sealed BEA test are not downloadable without separate access; the same check
   is wired and runs in P6.
4. `data/manifest.json` verifies. **Pass** — per-file SHA-256, row counts, split counts, dedup and
   contamination reports.
5. No research-only corpus appears in the shipping mixture. **Pass** — the mixture is generated
   from Gutenberg only; FCE/NUCLE/Lang-8/EFCAMDAT are eval-only.
6. The slang lexicon and brand config each pass a curation review. **Partial** — the 400-entry
   lexicon has no copied definitions, every entry has an offensiveness score, region, first-seen
   date, review date and half-life, and its editorial review is dated 2026-11-15
   (`data/registry/slang_review.json`). Independent native-speaker sign-off remains a P6 release
   gate and is recorded as an audit residual. The gazetteer now meets the ARCH targets:
   127,777 names/surnames, 30,000 places and 20,335 names-only brands.

## 9. P1 build record

| Artifact | Value |
|---|---|
| Corpus (data) | 119 Gutenberg books, 80,469,124 characters, 87,699,365 bytes |
| Corpus (2B ablation) | 22 Wikipedia 20231101.en shards, 9,981,416,586 characters, 1.979B estimated model tokens |
| Tokenizer | 16,384 ids: 128 control, 120 emoji, 256 byte, 15,880 merges |
| Round-trip | 917 / 917 cases, 100 % (`audit/metrics/P1_tokenizer_roundtrip.json`) |
| Ablation | 12,288 / 16,384 / 24,576 on 1.979 B Wikipedia tokens, 30 MB held-out (`audit/metrics/P1_tokenizer_ablation_2b.json`) |
| Spelling lexicon | 60,000 words (`assets/lexicon/spelling_60k.txt`) |
| Gazetteer | 7,777 first names, 120,000 surnames, 30,000 places, 252 countries, 20,335 brands |
| Full forms | 321 register-tagged entries (`assets/lexicon/full_forms.json`) |
| Slang | 400 terms, 338 eligible for suggestion; editorial review passes (`data/registry/slang_review.json`) |
| Tones | 20 tones, machine-readable catalog (`assets/tones/catalog.json`) |
| Synthetic GEC | 16,059 rows |
| VIBE | 16,000 rows, NLI bidirectional on the propositional body |
| TONE | 79,926 rows, NLI directional; 20 × 4,000 target |
| TONE eval | 2,000 rows, 100 per tone |
| EMOJI | 4,968 rows |
| LEARN | 16,520 rows |
| Real GEC eval | 1,853 pairs (W&I dev 350 + JFLEG 1,503), eval-only |

The full-scale targets in §7 (2 B pre-train tokens, 1.2 M SFT pairs) are P3 outputs. P1 proves the
builders, hashes and gates at feasible local scale; it does not claim the final mixture.


