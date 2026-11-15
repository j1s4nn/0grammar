# ONNX and tokenizer contract

Frozen before training starts. Any change requires an ADR and a version bump of both the artifact
manifest and the Rust loader.

## 1. Vocabulary

Total **16,384** ids.

| Range | Contents | Count |
|---|---|---|
| 0–4 | `<pad>` `<bos>` `<eos>` `<unk>` `<sep>` | 5 |
| 5 | `<FIX>` | 1 |
| 6 | `<LEARN>` | 1 |
| 7–13 | `<VIBE:PRO>` `<VIBE:ELEGANT>` `<VIBE:EMOTIONAL>` `<VIBE:FUNNY>` `<VIBE:ENERGETIC>` `<VIBE:CASUAL>` `<VIBE:GENZ>` | 7 |
| 14 | `<VIBE:ISLAMIC>` (eighth register) | 1 |
| 15–18 | `<THINK:1>` … `<THINK:4>` | 4 |
| 19–23 | `<EMOJI:ON>` `<EMOJI:OFF>` `<FULLFORM:OFF>` `<FULLFORM:SMART>` `<FULLFORM:ALWAYS>` | 5 |
| 24–42 | 19 status tones, `<TONE:*>` (catalog in `docs/TONES.md`) | 19 |
| 43 | `<TONE:NAUGHTY>` (adult tone) | 1 |
| 44–127 | reserved (84) | 84 |
| 128–247 | 120 canonical emoji | 120 |
| 248–16383 | byte-level BPE merges | 16,136 |

128 control slots, of which 44 are used. Phrase and Tense were removed from v1, so their tokens are
gone. The table is asserted in `zero_grammar_core::spec`: exactly 128 entries, contiguous ids, unique
names, all < 16,384, all 20 tone names and 8 register vibes present, and the removed phrase/tense
tokens absent.

### 1.1 Normalisation
Input is NFC-normalised. Typographic single quotes (U+2018, U+2019, U+201A, U+201B, U+2032) become
`'`; double quotes (U+201C–U+201F, U+2033) become `"`; horizontal bar, figure dash, en dash, em dash
and minus (U+2010–U+2015, U+2212) become `-`; ellipsis (U+2026) becomes `...`; no-break and other
Unicode spaces become U+0020. Runs of whitespace collapse to one space and the string is trimmed,
**except** inside protected spans (URL, e-mail, inline code), which are copied byte-for-byte. Byte
fallback covers anything outside the merge table, so no character is unrepresentable.

The mapping is implemented once in `training/tokenizer/normalise.py` and tested against the
normalisation suite in `training/tokenizer/verify.py`. Normalisation is applied to model input only;
the user's original string is preserved for output and undo.

### 1.2 Emoji canonicalisation
Order: strip VS16 (U+FE0F), fold skin-tone modifiers to base, map ZWJ sequences to their base entry,
then look up the 120-entry table. An emoji outside the table is tokenised as bytes and is **not**
eligible for insertion. Round-trip test covers VS16, ZWJ, skin tones, and flags.

### 1.3 Added tokens vs merges
The 128 control ids and 120 emoji ids are added tokens: atomic, never produced by merging natural
text. The decoder can only emit an emoji id when the emoji slot is enabled for the active task.

### 1.4 Byte tokens inside the merge block
The 16,136 ids in `[248, 16384)` are the byte-level model, not 16,136 learned merges. They contain
the mandatory 256 single-byte tokens that byte-level BPE starts from, followed by 15,880 learned
merges:

```
248 .. 503    256 byte tokens
504 .. 16383  15,880 learned merges
```

The total is unchanged at 128 + 120 + 16,136 = 16,384. This is an accounting clarification, not a
contract change: no id moved, and the byte tokens are required by the algorithm rather than an
implementation choice. The trained artifact is `assets/tokenizer/zero_grammar_bpe_16384.json`,
with the SHA-256 in `assets/tokenizer/manifest.json` and the P1 audit.

## 2. Graphs

Opset **17**. Dynamic axes: batch `B` and sequence `S` (encoder), plus past length (decoder).
All tensors are named exactly as below; the Rust loader rejects any mismatch.

### 2.1 `encoder.onnx`

| Dir | Name | Type | Shape |
|---|---|---|---|
| in | `input_ids` | int64 | `[B, S]` |
| in | `attention_mask` | int64 | `[B, S]` |
| in | `task_id` | int64 | `[B]` (0 FIX, 1 VIBE, 2 LEARN, 3 TENSE) |
| out | `hidden` | float32 | `[B, S, 512]` |
| out | `pooled` | float32 | `[B, 512]` |
| out | `edit_logits` | float32 | `[B, S, 8]` |
| out | `err_prob` | float32 | `[B, S, 1]` |
| out | `spell_logits` | float32 | `[B, S, 2]` |
| out | `fullform_logits` | float32 | `[B, S, 3]` |
| out | `namecase_logits` | float32 | `[B, S, 2]` |
| out | `vibe_logits` | float32 | `[B, 6]` |
| out | `topic_logits` | float32 | `[B, 12]` |
| out | `tense_logits` | float32 | `[B, S, 3]` |
| out | `phrase_logits` | float32 | `[B, S, 2]` |
| out | `tone_logits` | float32 | `[B, 20]` |

`edit_logits` index order is fixed: `0 KEEP, 1 DELETE, 2 REPLACE_CAND, 3 APPEND_CAND, 4 MERGE,
5 SPLIT, 6 TRANSFORM_CASE, 7 TRANSFORM_VERB`. Replacement *content* is never predicted here: it is
scored by the rust solver against closed candidate lists using `hidden`.

### 2.2 `decoder_prefill.onnx`

| Dir | Name | Type | Shape |
|---|---|---|---|
| in | `encoder_hidden` | float32 | `[B, S, 512]` |
| in | `encoder_mask` | int64 | `[B, S]` |
| out | `cross_k` | float16 | `[2, B, 4, S, 64]` |
| out | `cross_v` | float16 | `[2, B, 4, S, 64]` |

### 2.3 `decoder_step.onnx`

| Dir | Name | Type | Shape |
|---|---|---|---|
| in | `input_ids` | int64 | `[B, 1]` |
| in | `self_k` | float16 | `[2, B, 4, P, 64]` |
| in | `self_v` | float16 | `[2, B, 4, P, 64]` |
| in | `cross_k` | float16 | `[2, B, 4, S, 64]` |
| in | `cross_v` | float16 | `[2, B, 4, S, 64]` |
| in | `position` | int64 | `[B, 1]` |
| out | `logits` | float32 | `[B, 1, 16384]` |
| out | `self_k_out` | float16 | `[2, B, 4, P+1, 64]` |
| out | `self_v_out` | float16 | `[2, B, 4, P+1, 64]` |

KV axis order is `[kv_kind, batch, kv_head, seq, head_dim]` with `kv_kind ∈ {K, V}`. This layout is
asserted by a loader test; a transposed cache produces plausible but wrong text, so it is checked
explicitly.

### 2.4 `phrase_bank.i8` (asset, not a graph)

800 × 512 int8 vectors, row-normalised, 0.4 MB. Retrieval runs in Rust as a cosine dot product
against mean-pooled `hidden` slices flagged by `phrase_logits`. The bank is derived from encoder
outputs, so it adds no trained parameters and can be rebuilt from the bank text without retraining.

## 3. Quantisation

| Setting | Value | Reason |
|---|---|---|
| Format | QDQ (static) | ORT CPU kernels are tuned for QDQ |
| Activations | QUInt8 | x86 default; QInt8 on ARM |
| Weights | QInt8 | symmetric, per-tensor |
| `per_channel` | false | throughput |
| `reduce_range` | auto: true on non-VNNI x86, false elsewhere | avoids saturation |
| Calibration | 2,000 samples per task, real tokenised inputs | matches inference distribution |
| `quant_pre_process` | mandatory before quantising | shape inference and cleanup |

Validated by loading the artifact in `onnxruntime` immediately after writing it, before any metric
run. Export success is not evidence.

## 4. Decoding

| Task | Policy |
|---|---|
| FIX | deterministic tag argmax + solver; no decoder |
| TENSE | deterministic tag argmax + morphology; no decoder |
| LEARN | greedy, ≤16 tokens, stop at `<eos>` |
| VIBE | greedy with constrained candidates; emoji ids permitted only in emoji slots |
| VIBE + tone | same as VIBE, conditioned on one `<TONE:*>` token; context gating happens in Rust before decoding |

Randomness is disabled in production. Evaluation may enable sampling with a fixed seed, recorded in
the artifact manifest.

## 5. Manifest

`models/manifest.json` lists, for every artifact: filename, sha256, bytes, opset, tokenizer hash,
quantisation settings, training step, and eval summary. The app refuses to load a file whose hash
does not match.
