# Status

Snapshot: 2026-11-15. Authoritative progress lives in [`tracker.md`](tracker.md); this page is a
human-readable summary and must never contradict it.

## Now

| Field | Value |
|---|---|
| Active phase | none |
| Last completed | P0 bootstrap |
| Next phase | P1 tokenizer and data |
| Blocking action | user must say **"start P1"** |
| Repository | `j1s4nn/0grammar` (private), branches `main`, `dev`, `chore/bootstrap` |

## What exists today

- Documentation set: plan v5.0, requirements traceability (50 requirements), architecture, ONNX and
  tokenizer contract (64 control slots), memory format, SLO method with worst-case table, UI spec
  (including the phrase panel and guide), threat model, data register (phrase and slang banks),
  environment snapshot, 3 ADRs.
- Buildable Rust workspace: `zero_grammar_core` (frozen 64-slot control-token table, 8 tests),
  `zero_grammar_ffi` (ABI version + vocab size symbols, 2 tests).
- Tooling: pinned toolchain, rustfmt, clippy `-D warnings`, CI (fmt/clippy/test + gitleaks),
  pre-commit secret and size guard, Dependabot, PR and issue templates.
- Colab runbooks with the 8-minute keepalive and 500-step resumable checkpoints.

## Verified facts

| Fact | Evidence |
|---|---|
| A100-SXM4-40GB, 89.6 GB RAM, 12 vCPU | `docs/ENVIRONMENT.md` §3 |
| 296,019 tok/s at 39.9 M, 5.77 GB peak | `docs/ENVIRONMENT.md` §3.2 (single run, caveated) |
| 10 unit tests pass | `cargo test --workspace` |
| fmt and clippy clean | CI job `rust` |

## Known risks

| Risk | Mitigation | Phase |
|---|---|---|
| Desktop total RAM may exceed 120 MB with WebView2 | core ≤ 90 MB committed; total measured; lean mode; native shell fallback | P6 |
| Most GEC corpora are non-commercial | shipping mix is synthetic; licence register in `docs/DATA.md` | P1 |
| Meaning verifier costs parameters | distilled 8 M entailment head inside the bundle | P2 |
| Colab sessions die | 8-minute keepalive, 500-step HF checkpoints | P3 |
| iOS has no global selection hook | Share Extension only, stated in onboarding | P6 |
| Wayland cannot capture selections | documented degradation | P6 |

## Not started

Model, tokenizer, datasets, inference core, memory subsystem, UI, packaging.
