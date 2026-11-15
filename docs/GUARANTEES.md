# Guarantees

Three tiers. A statement only reaches Tier A if a build rule or a test makes shipping a violation
impossible. Everything else is measured (Tier B) or explicitly excluded (Tier C).

Short answer to "can you guarantee it": **offline, privacy, determinism, artifact integrity and the
memory ceiling are guaranteed by construction. Latency and accuracy are guaranteed by measurement
against a published hardware matrix, with confidence bounds. 100 % grammatical coverage and every
application on earth are not guaranteed, and no honest engineer will claim they are.**

---

## Tier A — architectural guarantees

| ID | Guarantee | How it cannot ship otherwise |
|---|---|---|
| A1 | **Fully offline.** No network capability exists. | `cargo-deny` bans HTTP/TLS crates; Android manifest has no `INTERNET`; iOS has no network entitlement; e2e suite runs with the network namespace disabled; a firewall-deny run must still pass 100 % of tests |
| A2 | **No telemetry, no analytics.** | Dependency allowlist; the log schema test fails if any field can carry user text |
| A3 | **FIX cannot invent wording.** | Every output token must originate from the input or a closed candidate set; a token-origin verifier runs on 100 % of outputs in the gate suite |
| A4 | **Abstains instead of guessing.** | Confidence gate plus verifier; a unit test feeds low-confidence and adversarial inputs and asserts the original text is returned unchanged |
| A5 | **Deterministic.** Same input, same build, same output. | Greedy decoding, no sampling in production, 1,000-pair reproducibility test |
| A6 | **Artifact authenticity.** A modified model is refused. | SHA-256 manifest plus Ed25519 signature, public key pinned in the binary; corrupted-file test |
| A7 | **Memory ceiling holds.** | Arena cap and input cap; the app refuses oversized input instead of growing; OOM test under a constrained heap |
| A8 | **No raw text on disk.** | After 10,000 synthetic corrections, a privacy test greps the data directory for input fragments and must find zero |
| A9 | **No background inference.** | Inference only on an explicit action; idle-CPU test asserts ≤ 0.1 % average and zero inference wakeups |
| A10 | **No keystroke capture.** | No keyboard hook in the codebase; the only input signals are selection events and mouse-up |

## Tier B — measured guarantees

Measured in P4 on the hardware matrix in `docs/SLO.md`, enforced in CI with regression limits.

| ID | Guarantee | Gate |
|---|---|---|
| B1 | Instant feel on a sentence | FIX ≤ 64 tokens: p50 25 ms, p99 55 ms on H1 |
| B2 | Stays fast with other apps running | under 80 % CPU and 80 % RAM contention, p95 ≤ 2× the quiet baseline |
| B3 | No drift over a session | 8 h soak: RSS growth ≤ 5 %, no latency creep > 5 % |
| B4 | Zero harmful edits | ≤ 3 in 5,000 (95 % CI upper ≤ 0.2 %); engineering target ≤ 0.1 % |
| B5 | Zero critical semantic edits | 0 in 5,000 on the published sample (95 % CI ≤ 0.06 %) |
| B6 | Protected spans untouched | 0 mutations in 5,000 spans |
| B7 | Light | core RSS ≤ 90 MB; bundle ≤ 56 MB; cold start ≤ 700 ms |

"Zero error" is defined as **zero harmful edits on the published gate**: an edit that changes
meaning, introduces a new error, or touches a protected span. It does not mean every error in
English is found — recall is reported honestly, not promised.

## Tier C — what is not guaranteed

| Not guaranteed | Why |
|---|---|
| 100 % grammatical coverage | no GEC system has it; a 50 M on-device model trades recall for precision on purpose |
| Every application | elevated windows, DRM/protected surfaces, some custom-rendered Electron UIs, and Wayland global selection are OS limits |
| Every device | minimum spec below; older hardware degrades or is refused |
| Literal 0 ms | physics; the promise is perceptual instantness at the published p99 |
| Battery or thermals | out of scope for v1 targets |
| Adversarial inputs built to defeat the verifier | the verifier is strong, not omniscient; such inputs are a research problem |

## Minimum specification

| Platform | Minimum |
|---|---|
| Windows | 10 1809+, x86-64 with AVX2, 4 GB RAM |
| macOS | 12+, Apple Silicon or Intel with AVX2, 4 GB RAM |
| Linux | glibc 2.31+, x86-64 with AVX2, 4 GB RAM |
| Android | 8.0+, arm64-v8a, 3 GB RAM |
| iOS | 15+, iPhone 8 or newer |

Below this, the app says so and refuses to install a broken experience.

## "Multiple apps open" — what actually happens

- There is **no polling loop**. Selection events are delivered by the OS; when nothing is selected,
  the process is asleep. Twenty open apps do not make 0grammar work harder.
- Inference runs on a bounded worker pool sized to physical cores − 1, so it cannot starve the
  foreground app.
- The UI thread never runs inference; the card paints immediately and updates when the result lands.
- Every action is cancellable. Switching apps or pressing `Esc` aborts the job and releases its
  buffers.
- The contention test (B2) exists precisely because "fast on an idle machine" is not the claim.

## Why anyone would choose this over a cloud tool

Cloud grammar tools have larger models and higher recall. This product competes on four things that
a cloud tool structurally cannot offer:

1. **Nothing leaves the device.** Not a policy — there is no network path to leak through.
2. **25 ms, not a round trip.** No upload, no queue, no rate limit, no outage.
3. **Works on a plane, in a hospital, behind a corporate firewall, on metered mobile data.**
4. **A fixed 56 MB footprint**, not a growing subscription and a data profile.

The honest trade is recall. The product is built to be silent when unsure rather than clever when
wrong, because a wrong edit in a job application costs more than a missed comma.
