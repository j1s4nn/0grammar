# tone dataset card

Generated: 2026-11-15
Seed: 20261115
Rows: 79,926
Splits: train 71,904 / dev 4,010 / test 4,012
Licence: generated data, project licence (free, non-commercial distribution)

## Method

20 status tones x 4,000 deterministic rewrites, conditioned on the structured style profile in `assets/tones/catalog.json`. Invariance is checked with entity, number and negation equality; the distilled entailment head lands in P2.

## Filters

- Deduplication: minhash-32, 8 bands, 5-word shingles, grouped by tone; removed 74 rows.
- Contamination: 13-word overlap against the 15 % held-out Gutenberg books; flagged
  0 rows (0.0000%), removed.
- Every row is deterministic from the corpus, seed and builder version in `data/manifest.json`.

## Limitations

- This is a P1 feasibility build, not the final training mixture. Sizes are recorded in the
  manifest; the final mixture is generated in P3 with the same builders at full scale.
- Vibe and tone rows are rule-based style transforms, not model paraphrases. They are useful for
  pipeline validation and as a control set, and must not be treated as the P6 quality gate.
- The entailment filter is an invariance proxy (entities, numbers, negation, length). The distilled
  entailment head is trained in P2 and re-filters this data before training.
- Real learner corpora are used for evaluation only where their licence forbids redistribution;
  see `docs/DATA.md`.
