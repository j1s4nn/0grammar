# Security

Security here is mostly subtraction: no network, no telemetry, no keystrokes, no raw text, no
elevation. What remains is protected with signing, auditing and hardening.

## 1. Principles

1. **Least capability.** No network, no admin, no background service, no shell execution.
2. **Memory safety by default.** `unsafe` is forbidden in `zero_grammar_core`; it exists only in the
   FFI shim, which is small and fuzzed.
3. **Verify artifacts, never trust them.** Models and phrase banks are hash-checked and signed.
4. **Fail closed.** Corrupt state is discarded; a bad model disables actions instead of producing
   unknown output.
5. **No secrets in the repository, ever.** Pre-commit scanner plus gitleaks in CI.

## 2. Release integrity

| Platform | Mechanism |
|---|---|
| Windows | Authenticode signing on the MSI and the executable; SmartScreen reputation built over releases |
| macOS | Developer ID signing, hardened runtime, notarisation, stapled ticket |
| Linux | Detached GPG signature on AppImage/deb, checksums published |
| Android | Play App Signing, AAB, `targetSdk` current, no debuggable release |
| iOS | App Store signing, no enterprise profile |

Reproducible builds: pinned toolchain (`rust-toolchain.toml`), locked dependencies, and
`SOURCE_DATE_EPOCH` so two builds of the same tag produce the same hash where the platform allows it.

## 3. Model and data integrity

- `manifest.json` lists SHA-256, byte size and version for every artifact.
- `manifest.sig` is an Ed25519 signature over the manifest, produced offline.
- The public key is compiled into the binary; a key rotation requires an app release.
- The app refuses to load a mismatch, shows "Model unavailable", and offers a repair download that
  is itself signature-verified.
- The phrase bank and slang lexicon are covered by the same manifest, so a tampered bank cannot
  smuggle text into the UI.
- The Quran pack is signed and immutable. Verse text is never regenerated, never edited, and never
  passed through the model; a manifest mismatch closes the reader instead of showing altered
  scripture.

## 4. Supply chain

| Control | Tool |
|---|---|
| Advisory scanning | `cargo-audit` in CI |
| Licence, bans, sources | `cargo-deny` with an explicit allowlist; HTTP/TLS crates banned |
| SBOM | `cargo-cyclonedx`, attached to every release |
| Dependency updates | Dependabot, weekly for Rust and Actions |
| No install scripts | `npm` configured with `ignore-scripts`; no postinstall hooks |
| Python | pinned lockfile; `pip-audit` in the training pipeline |

## 5. Hardening

- **Fuzzing:** `cargo-fuzz` targets for the tokenizer, span masker, habit codec, and ONNX input
  builder. Each has a corpus and a 24 h nightly run before release.
- **Miri** runs the safe core test suite to catch undefined behaviour in pure-Rust logic.
- **Panic policy:** `panic = "abort"` in release; every FFI entry point catches and converts to an
  error code before crossing the boundary.
- **Input limits:** selection size, token count, and window count are capped; oversize is refused,
  not truncated.
- **Allocator limits:** a bounded arena; the app never grows past the memory budget.
- **Timeouts:** every OS accessibility call has a 150 ms budget; a hung target app cannot hang ours.

## 6. Data at rest

- `habit_state.bin`: 108 bytes, non-sensitive by construction.
- `mistakes.db`: behavioural, so **encrypted by default** with AES-256-GCM. The key is generated on
  first run and stored in the OS keychain (DPAPI, macOS Keychain, Android Keystore, iOS Keychain).
  Losing the key loses history, not functionality.
- Logs are content-free: task id, timings, error codes, byte counts. Never text.
- The user can open the data folder and delete it; the app returns to a clean state.

## 7. Clipboard discipline

- Prefer direct UIA/AX value setting over the clipboard.
- When the clipboard is unavoidable: snapshot, write, paste, restore within ≤120 ms.
- On Windows, mark the temporary clipboard content with
  `ExcludeClipboardContentFromMonitorProcessing` so clipboard-history tools do not retain it.
- Wipe the temporary entry after 2 s if restoration failed.
- Document the residual risk: a determined clipboard monitor can still sample inside the window.

## 8. Permissions

| Platform | Permission | Fallback if denied |
|---|---|---|
| macOS | Accessibility | copy-only mode, no insert |
| Windows | none required for UIA text patterns | — |
| Android | none (`ACTION_PROCESS_TEXT`) | — |
| iOS | Share Extension only | — |
| Linux | none for X11 PRIMARY | clipboard-only on Wayland |

The app never requests Accessibility "just in case" and explains the reason in one sentence.

## 9. Disclosure

`SECURITY.md` at the repository root will carry: contact address, 90-day disclosure window, scope
(local app, artifacts, build pipeline), and a statement that no bug bounty exists yet. Researchers
are asked not to attach user text.

## 10. Release security checklist

- [ ] `cargo-deny` and `cargo-audit` clean
- [ ] SBOM generated and attached
- [ ] Artifacts signed; signatures verified on a clean machine
- [ ] Model manifest signed and verified
- [ ] Fuzz corpus ran 24 h with no new crashes
- [ ] Secret scan clean on the release tag
- [ ] No debug symbols, no dev tools, no test keys in the bundle
- [ ] Store listings and privacy labels match actual behaviour
