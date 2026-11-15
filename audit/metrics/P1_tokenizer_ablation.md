# Vocabulary-size ablation

Local feasibility scale; see `audit/metrics/P1_tokenizer_ablation.json` for method and hashes.

| vocab | merges | bytes/token | unigram bpb | tokens/sentence | train s |
|---|---|---|---|---|---|
| 12,288 | 11,784 | 3.915 | 2.6087 | 16.62 | 41.8 |
| 16,384 | 15,880 | 4.028 | 2.5511 | 16.15 | 43.1 |
| 24,576 | 24,072 | 4.170 | 2.4801 | 15.61 | 44.3 |

Selected shipping vocabulary: **16,384** (frozen contract). 24k wins 0.071 bpb locally but costs 40% more embedding rows and logits, which the 90 MB core budget does not fund.
