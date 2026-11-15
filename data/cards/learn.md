# learn dataset card

Generated: 2026-11-15
Seed: 20261115
Rows: 16,520
Splits: train 14,857 / dev 822 / test 841
Licence: generated data, project licence (free, non-commercial distribution)

## Method

LEARN targets are taxonomy tips of at most 15 words, anchored to the category of each GEC row, plus 400 slang explanation rows (meaning and register).

## Filters

- Deduplication: minhash-32, 8 bands, 5-word shingles, grouped by source; removed 25,814 rows.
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
