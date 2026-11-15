# ADR 0003 — iOS ships a Share Extension only; no keyboard in v1

Date: 2026-11-15
Status: accepted

## Context

The desktop product triggers on a text selection through OS accessibility APIs. iOS offers no
equivalent: the two available surfaces are a Share Extension and a custom keyboard. Keyboard
extensions run under a memory limit of roughly 60 MB, while the core model plus runtime is budgeted
at 90 MB. Shipping a keyboard would require a second, smaller model and a second quality bar.

## Decision

v1 ships on iOS as a **Share Extension** (and a paste-based in-app screen). No keyboard extension.
Android uses `ACTION_PROCESS_TEXT`, which needs no accessibility service and no overlay.

## Consequences

- iOS memory budget is realistic (~110 MB extension ceiling, core ≤90 MB).
- No keystroke access on iOS at all, which is also the strongest privacy position.
- Users cannot correct text *inside* another app on iOS; they share it to 0grammar and copy back.
  This limitation is stated in the onboarding, not hidden.
- If a keyboard is ever added, it needs a distinct small model (≈20 M) and its own SLOs.
