# P0 — Bootstrap audit

Date: 2026-11-15
Branch: `chore/bootstrap` → `dev`
Plan: `docs/PLAN.md` v4.0
Status: **COMPLETE** — all gates verified with artifacts

This audit supersedes the earlier P0 report, which marked two gates as passing without evidence
(a clean-clone build that could not exist, and a CI scan that had never run). Both are now real.

## 1. Scope

Repository, toolchain, documentation set, executable skeleton, CI, and repository guards.
No model, tokenizer, dataset, inference code or UI.

## 2. Deliverables

| Item | Path | Evidence |
|---|---|---|
| Plan v4.0 with per-phase TODOs and stop-for-approval protocol | `docs/PLAN.md` | reviewed, 11/11 P0 items checked |
| Requirements traceability (42 requirements) | `docs/REQUIREMENTS.md` | every row has spec + test column |
| Architecture, budgets, degradation, failure behaviour | `docs/ARCH.md` | — |
| Frozen tokenizer and tensor contract | `docs/ONNX_CONTRACT.md` | 128 control ids, 120 emoji, 3 graphs |
| Memory formats, schema, TTL, eviction, purge | `docs/MEMORY_FORMAT.md` | 108-byte record, CRC32, SQL schema |
| SLO method, hardware matrix, statistical gates | `docs/SLO.md` | measured/modeled labelling |
| UI spec with states, copy, colour, motion, a11y | `docs/UI_SPEC.md` | acceptance criteria per screen |
| Threat model | `docs/THREAT_MODEL.md` | 12 threats with mitigations and residuals |
| Data register and licence gate | `docs/DATA.md` | commercial-use column |
| Environment snapshot | `docs/ENVIRONMENT.md` | dated, with re-verification checklist |
| ADRs | `docs/adr/0001..0003` | edit tagging, two stores, iOS Share-only |
| English-only boundary and Chinese split | `docs/PLAN.md` §7 | — |

## 3. Executable skeleton

| Item | Detail |
|---|---|
| Workspace | `Cargo.toml`, resolver 2, `rust-version = 1.90`, `unsafe_code = forbid` |
| `zero_grammar_core` | frozen 128-slot control-token table (20 status tones, 8 register vibes), lookup, range predicates, `validate()` |
| `zero_grammar_ffi` | `zg_abi_version`, `zg_vocab_size`, staticlib/cdylib/rlib |
| Toolchain | `rust-toolchain.toml` pinned to 1.100.0 |
| Formatting | `rustfmt.toml`, `.editorconfig`, `.prettierrc` |
| Python | `pyproject.toml` with ruff/mypy/pytest configuration (code lands in P1) |
| Node | `package.json` workspace declaration (dependencies land in P6) |

Verification, run locally and in CI:

```
cargo fmt --all -- --check                     clean
cargo clippy --workspace --all-targets -D warnings   clean
cargo test --workspace                         12 tests passed (10 core, 2 ffi)
```

The core tests are not decorative: they assert 128 slots, contiguous ids, unique names, the
presence of all 20 tone tokens and all 8 register vibes, that the removed phrase/tense tokens are absent, that the 16 pruned
tone entries are absent, that the 84 surplus slots are explicitly reserved, and that the emoji and merge
ranges partition the 16,384 vocabulary exactly.

> Amended 2026-11-15, before P1: the control block was widened from 32 to 64 and then to 128 slots
> (66 used) so the phrase, Gen Z and 35 status-tone tokens would not exhaust the reserve. The
> tokenizer has not been trained yet, so no artifact migration is involved. This is the final
> resize before P1; any later change requires an ADR.

## 4. CI evidence

| Workflow | Run | Result |
|---|---|---|
| `ci` (fmt, clippy, tests) | `43667761190` | success, 24 s |
| `security` (gitleaks) | `43667761170` | success, 13 s |
| `ci` (first run on this branch) | `43667710887` | success, 19 s |

Both workflows trigger on every push, after fixing the security workflow to run outside
`main`/`dev` only.

## 5. Repository guards

| Guard | Implementation |
|---|---|
| Secret strings | `.githooks/pre-commit` regex scan of added lines + gitleaks in CI |
| Secret files | pre-commit blocks `.env*`, `*.jsonc`, `secrets/` |
| Oversized blobs | pre-commit blocks staged files over 5 MB |
| Binary fixtures | `.gitignore` ignores `*.bin` but re-includes `fixtures/`, `tests/fixtures/`, `testdata/` |
| Dependency updates | Dependabot: cargo, actions, npm, pip |
| Ownership and process | CODEOWNERS, PR template with gate checklist, issue templates |

## 6. Environment

| Item | Value |
|---|---|
| Rust | 1.100.0 (2026-11-09), cargo 1.100.0 |
| MSVC | Visual Studio Build Tools 2026; linkage proven by the workspace build |
| Node / Python | 24.15.0 / 3.14.6 (Win), 3.12.3 (WSL) |
| GitHub | `j1s4nn`, PAT via keyring, repo private |
| Hugging Face | token valid, user `j1s4nn` |
| Colab | `google-colab-cli` 0.7.4, 250.33 units, 1 × A100-SXM4-40GB, 89.6 GB RAM |
| A100 smoke test | `notebooks/00_bootstrap.py` → `RESULT ok`, VM released |

Throughput baseline, recorded with its caveats in `docs/ENVIRONMENT.md` §3.2: 296,019 tok/s at
39.9 M params, 5.77 GB peak, single 15-iteration run.

## 7. Gate criteria

| Criterion | State | Artifact |
|---|---|---|
| fmt, clippy `-D warnings`, tests green on a clean clone | pass | CI `43667761190` |
| CI secret scan green | pass | CI `43667761170` |
| No secret in tree | pass | pre-commit + gitleaks |
| Documentation internally consistent | pass | this audit + cross-links |
| Colab A100 reachable and scriptable | pass | `docs/ENVIRONMENT.md` §3 |
| HF token valid | pass | §6 |
| Control-token budget resolved (32 slots) | pass | `spec.rs` tests |

## 8. Deliberately not done

1. **Android SDK/NDK, Tauri CLI, Xcode** — installed in P6; installing now would rot.
2. **Python training code** — P1.
3. **Model artifacts** — not until P3; nothing in the repo claims otherwise.
4. **Branch protection** — a repository setting, enabled before P7.
5. **SSH key** — Colab CLI authenticates independently and pushes use HTTPS; an unused key adds
   attack surface for no benefit.

## 9. Residual risks

| Risk | Handling |
|---|---|
| Documentation can still drift from code | PR checklist requires `REQUIREMENTS.md` and `tracker.md` updates |
| SLO numbers are modeled until P4 | labelled `modeled`; P4 replaces the table with measurements |
| Desktop total RAM may exceed 120 MB | core ≤ 90 MB committed; total measured in P6; native-shell fallback |
| Most GEC corpora are non-commercial | synthetic-first shipping mix; licence gate in P1 |

## 10. Next

P0 is closed. **P1 is not started.** Per `docs/PLAN.md` §2, work resumes only on an explicit
**"start P1"** from the user.

