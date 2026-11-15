# Publishing — Hugging Face and Kaggle

Artifacts are published to both platforms from one script, from one manifest, with the same hashes.
The app never depends on either at runtime; they exist for distribution, mirrors, and reproducibility.

## 1. Artifacts

| File | Bytes (target) | Contents |
|---|---|---|
| `encoder.onnx` | ~41 MB | INT8 QDQ encoder + heads |
| `decoder_prefill.onnx` | ~2 MB | cross-attention KV prefill |
| `decoder_step.onnx` | ~7 MB | single-token step with self-KV |
| `tokenizer.json` | ~3 MB | 16,384 ids, 64 control, 120 emoji |
| `phrase_bank.i8` | 0.4 MB | 800 × 512 int8 vectors |
| `lexicon/phrase.json` | ~0.6 MB | 800 curated phrases |
| `lexicon/slang.json` | ~0.2 MB | 400 curated terms |
| `quran_pack.ogz` | ~4.2 MB | signed scripture and library pack |
| `manifest.json` | < 8 KB | paths, sizes, SHA-256, versions, git commit |
| `manifest.sig` | 64 B | Ed25519 over the manifest |
| `MODEL_CARD.md` | — | intended use, limits, evals, licences |

Total ≈ 55–56 MB. The app ships the same bytes; the repositories are the distribution and audit trail.

## 2. Naming and versioning

| Item | Value |
|---|---|
| HF model repo | `j1s4nn/0grammar-nano` |
| HF dataset repo | `j1s4nn/0grammar-data` |
| Kaggle dataset | `0grammar-nano` |
| Kaggle dataset | `0grammar-data` |
| Version | semantic: `v1.0.0`, matching the git tag |
| Manifest | contains `git_commit`, `release_tag`, `built_at`, toolchain versions |

## 3. The publish tool

`training/publish.py`:

```bash
python training/publish.py --target both --version v1.0.0 --dry-run
python training/publish.py --target hf  --version v1.0.0
python training/publish.py --target kaggle --version v1.0.0
```

Behaviour:

1. Recompute every SHA-256 and compare with `manifest.json`; abort on any mismatch.
2. Verify `manifest.sig` against the pinned public key.
3. Refuse to publish if any eval gate in the manifest is marked failed.
4. Upload to HF (`huggingface_hub`) and Kaggle (`kaggle` API), private by default.
5. Print the URLs and the artifact table; never print a token.
6. Write `audit/metrics/publish_<version>.json` with sizes, hashes, and timestamps.

Credentials are read from the environment or from `~/.kaggle/kaggle.json`; nothing is embedded and
nothing is committed. Both tokens already exist in the local secret store.

## 4. Repository layout

### Hugging Face

```
j1s4nn/0grammar-nano/
├── README.md            model card
├── config.json          architecture and task heads
├── manifest.json
├── manifest.sig
├── onnx/encoder.onnx
├── onnx/decoder_prefill.onnx
├── onnx/decoder_step.onnx
├── tokenizer/tokenizer.json
├── bank/phrase_bank.i8
└── lexicon/{phrase.json,slang.json}
```

### Kaggle

Kaggle Datasets are flat; the same files are uploaded with a `0grammar/` prefix plus a
`dataset-metadata.json`. A Kaggle Model entry is created where the framework supports ONNX; otherwise
the dataset is the canonical artifact and the model page links to it.

## 5. Model card requirements

1. What it is, in two sentences, including the parameter count and quantisation.
2. Intended use: selection-based correction, desktop and mobile, offline.
3. Out-of-scope: long-form generation, other languages, legal or medical advice.
4. Training data summary with **licence status per corpus**, and an explicit note that research-only
   corpora were not used for the shipping model.
5. Evaluation table with sample sizes and confidence bounds, not single-point scores.
6. Latency and memory table with the hardware named.
7. Known limitations: recall on heavily non-native text, idiom sensitivity, slang decay.
8. Security: hash and signature instructions.
9. Citation block.

## 6. Private first, public at launch

Both repositories start **private**. They are flipped public in P8, after the security review and the
first signed release, so that a half-trained checkpoint never becomes the thing people download.

## 7. Verification after upload

- Download both copies on a clean machine, recompute hashes, verify the signature.
- Load the ONNX files with a stock `onnxruntime` install and run the contract test.
- Confirm the app's repair path can consume the published bundle.
- Record the run ids and hashes in `audit/<date>_P7_release.md`.
