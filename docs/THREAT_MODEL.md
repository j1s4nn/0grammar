# Threat model

## 1. Assets

| Asset | Why it matters |
|---|---|
| Selected text | potentially private: messages, email drafts, documents |
| Clipboard contents | briefly holds user text during insert; other apps can read it |
| Mistake ledger | behavioural profile, even though it stores no sentences |
| Habit file | tone/topic tendencies |
| Model artifacts | tampering could change output or exfiltrate via crafted inputs |

## 2. Adversaries

| Adversary | Capability |
|---|---|
| Malicious local app | reads clipboard, may expose a hostile accessibility tree |
| Malware with user-level access | reads app data directory |
| Network attacker | irrelevant unless a network path exists; none does |
| Curious coworker | shoulder-surfs the floating card |
| Supply chain | compromised dependency or model artifact |

## 3. Trust boundaries

1. **OS surface** (selection, clipboard, accessibility APIs) — untrusted input and untrusted peers.
2. **App process** — trusted, least privilege, no network capability.
3. **Data directory** — user-private; the ledger is encrypted at rest with an OS-keychain key, the
   habit file is non-sensitive by construction.
4. **Model artifact** — untrusted until hash-verified.

## 4. Threats and mitigations

| ID | Threat | Mitigation | Residual |
|---|---|---|---|
| T1 | Clipboard race: another app reads the text during insert | clipboard hold ≤ 120 ms; snapshot and restore; prefer UIA/AX direct set over clipboard; warn in onboarding | Low. A clipboard monitor can still sample during the window |
| T2 | Malicious accessibility tree returns hostile text or hangs | timeouts on every UIA/AX call (150 ms), size caps, no code execution from returned strings, process isolation | Low |
| T3 | App reads more than the selection | only the selected range is queried; no document-wide pattern access; no keystroke hooks | Low, auditable in code review |
| T4 | Ledger exfiltration | no raw text; only category ids, counts, timestamps, 8-byte hashes; 10 MB cap | Medium: behavioural metadata remains |
| T5 | Model tampering | SHA-256 manifest, refuse to load on mismatch, bundled default | Low |
| T6 | Dependency compromise | pinned lockfiles, Dependabot, `cargo audit`, minimal dependency surface | Medium (ecosystem-wide) |
| T7 | Secrets in repository | `.gitignore`, pre-commit scanner, gitleaks CI, no secrets in code or notebooks | Low |
| T8 | Shoulder surfing | card is compact and dismissible; no history in the card; blur option in Settings | Medium |
| T9 | Elevation mismatch (target app runs elevated) | detect and refuse with an explanation; never silently fail | Low |
| T10 | Denial of service via huge selection | 1,000-word cap, 256-token windows, memory ceiling, timeouts | Low |
| T11 | Malicious model input (adversarial text) | closed candidate sets in FIX; verifier in VIBE; no code paths from text to shell | Low |
| T12 | Update channel hijack | store-signed updates only in v1; no self-updater | Low |
| T13 | Phrase suggestion changes meaning or offends | closed bank, entailment check, sensitivity classes, density cap, per-sentence opt-in | Medium: an idiom can still read oddly to a specific reader |
| T14 | Slang misfires (age, region, workplace) | opt-in with warning, closed lexicon, offensiveness gate, auto-off in professional and sensitive contexts | Medium: slang decays, so a stale term is possible between releases |
| T15 | Swapped model or lexicons with a matching manifest | Ed25519 signature over the manifest, public key pinned in the binary; refusal is explicit | Low |
| T16 | Temporary clipboard entry retained by clipboard-history tools | Windows exclude-from-history flag, 2 s wipe, direct UIA/AX preferred | Low |
| T17 | Ledger read by another local process | AES-256-GCM with an OS-keychain key; no plaintext on disk | Low: a process with keychain access could still decrypt |
| T18 | A playful status tone lands in a serious message | hard context gates, sensitive-safe set, no auto-suggestion for Fighting/Broken, tone guide | Medium: context detection can miss sarcasm or a sensitive thread |
| T19 | Adult mode used on text involving minors, or to produce explicit content | 18+ gate, `Naughty` never auto-recommended, hard refusal on minor/non-consent/coercion signals, no graphic output by design | Low-medium: detection is imperfect, so refusal is the default and the tone is opt-in |
| T20 | A generated verse or hadith is wrong or invented | scripture is never model output; retrieval only; per-verse checksums; signed pack; build-time character comparison | Very low |
| T21 | Sectarian or political framing in the library | neutral wording, cited sources, no "power" framing, qualified reviewer sign-off | Low-medium: interpretation is inherently contested |
| T22 | A link in About leads somewhere unexpected or is swapped | allowlist, `enabled` flag, domain shown on hover, no shorteners, no tracking parameters, no in-app fetch | Low |
| T23 | A user's name is auto-linked to the creator (spam or impersonation) | trigger is the exact handle only, in the palette only, never in text | Low |

## 5. Permission design (optics matter)

- Windows: UI Automation requires no prompt, but the app must not request more than `TextPattern`
  and `ValuePattern`.
- macOS: Accessibility permission is required and intrusive. The app explains exactly why, deep-links
  to System Settings, and works in reduced mode (copy-only, no insert) if denied.
- Android: no accessibility service is used; `ACTION_PROCESS_TEXT` needs no dangerous permission.
- iOS: Share Extension only; no full-access keyboard, hence no network and no keystroke access.

## 6. Data handling rules

1. No network permission in the desktop manifest. Android has no `INTERNET` permission.
2. No analytics SDK, no crash reporter that transmits content. Local crash logs are content-free.
3. Logs never contain selected text, only lengths, task ids, timings, and error codes.
4. The data directory is documented and user-openable; deleting it returns the app to a clean state.

## 7. Out of scope for v1

Multi-user OS account isolation, enterprise policy management, and remote attestation. These are
listed so nobody assumes protection that does not exist.

## 8. See also

`docs/SECURITY.md` for the hardening programme: release signing, SBOM, fuzzing, reproducible builds,
clipboard discipline, encrypted ledger, and the per-release security checklist.
