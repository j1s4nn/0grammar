# 0grammar — Status

Snapshot: 2026-11-15 (P0 in progress)
Plan: [`docs/PLAN.md`](docs/PLAN.md) v3.1 · Tracker: [`tracker.md`](tracker.md)

## Current state

| Area | State |
|---|---|
| Planning | DONE — v3.1 saved with date, includes 1,000-word cap, tense mode, color typography, Chinese-project boundary |
| Repository | initialized locally, `main` + `dev` published, private |
| Toolchain | Node 24.15 / npm 11.12 / Python 3.12 (WSL) present; **Rust absent**; **MSVC absent** |
| GPU access | VERIFIED — Colab CLI authenticated, 1× A100-SXM4-40GB, 89.6 GB RAM, 250.33 units |
| Model | not trained; architecture specified only |
| App | no code yet |

## Verified facts (do not re-derive)

- Training throughput measured: **296,019 tok/s** at 39.9 M params, 5.77 GB peak, batch 32×512, BF16.
- Scaled estimate for 50 M: **200–230 k tok/s** → 2–4 h per 2–3 B tokens.
- Colab allocates **one** GPU; A100 is 40 GB VRAM, not 80.
- `colab usage` authenticates without a consent link; token is valid.

## Active work

P0 bootstrap:

- [x] plan v3.1 saved, dated
- [x] tracker.md, status.md
- [x] `.gitignore` (secrets, models, caches, checkpoints)
- [x] repo initialized, `main` + `dev` pushed
- [ ] Rust toolchain installed (rustup + MSVC build tools)
- [ ] SSH key generated (ed25519)
- [ ] HF token verified
- [ ] Colab bootstrap notebook committed
- [ ] `audit/2026-11-15_P0_bootstrap.md`

## Blockers

None hard. MSVC Build Tools install is large (~2–6 GB) and may require a UAC confirmation.

## Next action

Finish P0: install Rust, verify `cargo --version`, generate SSH key, run HF auth check, commit the Colab bootstrap notebook, write the P0 audit, then open P1.

## Honest caveats

- Desktop total RAM <120 MB is at risk from WebView2; core ≤90 MB is the committed number.
- iOS cannot be built on this machine; GitHub Actions macOS runner is the plan.
- Wayland selection capture is degraded by design.
