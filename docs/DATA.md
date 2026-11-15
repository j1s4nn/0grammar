# Data

## 1. The licensing problem, stated first

Most public GEC corpora are **research-only or non-commercial**. W&I+LOCNESS, FCE, NUCLE, Lang-8 and
JFLEG all carry restrictions that would block a commercial release. Treating them as freely usable
would create a legal problem discovered at launch, after the model was trained.

Rule: **no corpus enters the shipping mixture until its licence has a recorded commercial-use
grant.** The table below is therefore a licence register as much as a data plan.

## 2. Corpus register

| Corpus | Task | Size | Licence status (verify in P1) | Shipping use |
|---|---|---|---|---|
| W&I+LOCNESS | GEC | ~34k train | CC BY-NC-SA 4.0 (non-commercial) | **dev only** unless a commercial grant is obtained |
| FCE | GEC | ~28k | Cambridge, research | **dev only** |
| NUCLE | GEC | ~57k | NUS, research | excluded |
| Lang-8 | GEC | ~1.0 M | research | excluded |
| JFLEG | fluency | ~1.5k | CC BY-NC-SA | **eval only** |
| CoNLL-2014 test | benchmark | 1,312 | eval only | **eval only, never trained on** |
| BEA-2019 dev | benchmark | 4.4k | eval | **eval only** |
| C4 sample | pre-train | 1.5 B tokens | Common Crawl ToU review | pending review |
| Wikipedia dump | pre-train | 0.5 B tokens | CC BY-SA | attribution in notices |
| Synthetic GEC | GEC | 2.5 M pairs | generated | **primary shipping source** |
| Synthetic VIBE | tone | 800k | generated | shipping |
| Synthetic EMOJI | emoji placement | 300k | generated | shipping |
| Synthetic LEARN | tips | 250k | generated | shipping |
| Synthetic TENSE | tense triples | 400k | generated | shipping |
| Synthetic TONE | 20 status-tone rewrites | 80k | generated | shipping |
| Phrase bank | idioms, proverbs, phrasal verbs, collocations, connectives | 800 entries | original curation; proverbs public domain, definitions written in-house | shipping |
| Slang lexicon | Gen Z terms | 400 entries | original curation | shipping |
| Quran pack (Arabic) | Uthmani text | 6,236 verses | Tanzil.net, CC BY 3.0 — verify in P1 | shipping, attributed |
| Quran translation | English | 6,236 verses | Pickthall 1930, public domain | shipping, attributed |

If P1 concludes that no licensed human GEC corpus is available for shipping, the model ships on
synthetic data plus evaluation on research benchmarks. That is a legitimate, defensible position:
benchmarks are for measuring, not for training.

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

**3.7 Phrase bank.** 800 entries, curated in-house. Proverbs themselves are folk material, but
collections are often copyrighted, so every definition, gloss and example is written by us; nothing
is copied from a dictionary. Each entry carries: canonical form, variants, type, register, region,
connotation, sensitivity class, literal gloss, one example, version, and review date. Entries must
clear a usage check on the 5,000-sentence social corpus, otherwise they are dropped.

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

**3.11 Quran pack.** 114 surahs, 6,236 verses. Arabic from Tanzil.net (CC BY 3.0, attribution shown
in-app; verify the current terms at P1). English default is Pickthall (1930, public domain in most
jurisdictions). Modern translations such as Sahih International or Abdel Haleem are copyrighted and
are **never bundled**; the app may import a file the user has rights to. Every verse is stored with
a checksum, the pack is Ed25519-signed, and a build-time test compares all 6,236 verses against the
source hash. Hadith is out of scope for v1: authenticity grading and translation rights deserve
their own review.

Both banks are shipped offline and versioned with the app; there is no live fetch, so a stale bank
is visible and honest rather than silently wrong.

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

1. Every corpus row has a licence verdict and a recorded source URL.
2. Synthetic generators are deterministic given a seed.
3. Contamination report is clean against all eval sets.
4. `data/manifest.json` verifies.
5. No research-only corpus appears in the shipping mixture.
6. The phrase bank and slang lexicon each pass a curation review: no copied definitions, every entry
   has a register and (for slang) an offensiveness score, and no entry is older than its review date.
