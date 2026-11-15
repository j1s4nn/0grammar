# vibe dataset card

Generated: 2026-11-15
Seed: 20261115
Rows: 16,000
Splits: train 14,490 / dev 781 / test 729
Licence: generated data, project licence (free, non-commercial distribution)

## Method

Eight register rewrites produced by deterministic style transforms (contraction or expansion, register opener, emoji policy). V0 synthetic data: a generated paraphrase model replaces it after the P6 quality gate.

## Filters

- Deduplication: minhash-32, 8 bands, 5-word shingles, grouped by register; removed 0 rows.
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
