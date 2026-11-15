# ADR 0001 — Parallel edit tagging for FIX, not seq2seq

Date: 2026-11-15
Status: accepted

## Context

FIX must be near-instant on CPU, must not paraphrase, and must abstain rather than guess. A
sequence-to-sequence decoder rewrites the whole sentence and is the classic source of over-correction
and invented wording.

## Decision

FIX is a parallel edit-tagging task over encoder states: `KEEP`, `DELETE`, `REPLACE_CAND`,
`APPEND_CAND`, `MERGE`, `SPLIT`, `TRANSFORM_CASE`, `TRANSFORM_VERB`. Replacement content is chosen by
a Rust solver from closed candidate sets (lexicon, gazetteer, morphology, function-word lists), scored
by the model's hidden state. No free generation occurs in the FIX path.

## Consequences

- One encoder pass, no autoregression: latency scales with sequence length only.
- Copy bias is structural, so unchanged text cannot be rewritten.
- `MERGE` and `SPLIT` must exist to express `alot → a lot`, which an earlier draft omitted.
- Recall on long, fluent rewrites is lower than seq2seq. Accepted: this product optimises precision.
- VIBE still needs a decoder, so the model carries both heads; the decoder is never invoked for FIX.
