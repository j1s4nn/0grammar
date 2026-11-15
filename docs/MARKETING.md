# Marketing, SEO and launch assets

The product wins on three words: **offline, instant, private**. Every asset says one of them, with a
number attached. No claim appears here that is not measured in `docs/SLO.md` or guaranteed in
`docs/GUARANTEES.md`.

## 1. Positioning

**One line:** The grammar checker that never phones home.

**Elevator:** 0grammar fixes spelling, grammar and tone in about 25 milliseconds, entirely on your
device. No upload, no account, no subscription, no data leaving your machine. 56 MB, works on a plane.

**Who it is for:** people who write in English all day — students, job applicants, support agents,
freelancers, non-native speakers — on laptops and phones that are not powerful and connections that
are not reliable.

**Who it is not for:** people who want long-form AI writing. This corrects and adjusts; it does not
write your essay.

## 2. SEO

### Repository description (≤350 characters)

> Offline grammar, spelling and tone checker that runs in ~25 ms on your device. 50M-parameter model, 56 MB, no cloud, no account, no telemetry. Windows, macOS, Linux, Android, iOS. Rust + ONNX.

### Topics

`grammar-checker` `offline-first` `local-ai` `onnx` `rust` `tauri` `grammatical-error-correction`
`privacy` `no-telemetry` `desktop-app` `android` `ios` `text-editing` `writing-tools` `edge-ai`

### Keywords to use naturally in prose

offline grammar checker, grammar checker without internet, private grammar checker, local AI grammar,
instant grammar fix, on-device NLP, no subscription grammar tool, grammar checker for Windows offline,
Android offline grammar checker, lightweight grammar AI.

Rules: keywords appear in the description, the README's first 200 words, the model card, and the
store listing. No keyword stuffing, no invisible text, no misleading comparisons.

## 3. Honest comparison

| | 0grammar | Cloud grammar tools | Cloud LLMs |
|---|---|---|---|
| Works offline | **Yes** | No | No |
| Text leaves device | **Never** | Yes | Yes |
| Latency | **~25 ms** | 200–800 ms round trip | 1–5 s |
| Cost | **One-time / free tier** | Subscription | Per token |
| Footprint | **56 MB** | Account + app | Browser |
| Recall on complex rewrites | Lower | Higher | Highest |
| Privacy | **Structural** | Policy-based | Policy-based |

The last two rows are the trade, stated openly. Products that hide their weaknesses get found out in
reviews.

## 4. Social preview (GitHub, X, LinkedIn, Product Hunt)

| Spec | Value |
|---|---|
| Size | 1280 × 640 PNG (also 1200 × 630 safe crop) |
| File | `assets/social-preview.png` |
| Generator | `scripts/render_social_preview.ps1` (reproducible, no external assets) |
| Headline | "Grammar fixes in 25 ms." |
| Subhead | "100% offline. Nothing leaves your device." |
| Chips | `Offline` · `25 ms` · `56 MB` · `5 platforms` |
| Visual | a dark glass card with a real red→green correction and an `Insert` button |
| Contrast | white on `#0B1020`–`#1B1F3B` gradient, all text ≥ 7:1 |
| Legibility | headline readable at 320 px wide |

Clickbait is a number and a promise. Professional is restrained type, real UI, no exclamation marks,
no arrows, no emoji.

## 5. README structure (SEO-aware, human-first)

1. One-line value proposition with the number.
2. Badges: platform, size, latency, licence, CI.
3. "Why offline" in three sentences.
4. 30-second demo description (screenshot slots reserved).
5. Benchmarks table with hardware named.
6. Feature list with the honest limits.
7. Install (per platform).
8. How it works (one diagram).
9. Privacy in one paragraph.
10. FAQ: "Does it upload my text?", "Does it work offline?", "Why is recall lower than X?".
11. Documentation index, licence.

## 6. Store listing copy

**Short (80 chars):** Offline grammar and tone fixes in 25 ms. No cloud, no account, no tracking.

**Long (first paragraph):** 0grammar corrects spelling, grammar, punctuation and tone instantly, on
your own device. Select text in any app, tap the trigger, and the fix appears in about 25
milliseconds — without uploading a single character.

**Age rating:** the base product is rated for general use. Adult mode is an optional 18+ feature with
its own confirmation; where it ships enabled in the build, the store listing declares a mature rating
and accurate descriptors. The rating must match what the build actually contains, not what the
marketing prefers.

**Screenshot captions:** "Select. Fix. Done." · "Seven tones, meaning preserved." · "Phrases you
choose, one per sentence." · "See the mistakes you repeat." · "Works with the network off."

## 7. Claims discipline

| Claim | Allowed only with |
|---|---|
| "25 ms" | the p50 measured on H1 at ≤64 tokens |
| "56 MB" | the signed bundle size |
| "offline" | A1 test passing |
| "zero harmful edits" | the published gate with its confidence bound |
| "5 platforms" | a green build for each |

If a measurement regresses, the asset changes. Marketing does not get to keep a number the build no
longer produces.

## 8. Launch checklist

- [ ] Repository public, description and topics set, social preview uploaded
- [ ] README renders correctly on mobile GitHub
- [ ] Model card published on HF and Kaggle with hashes
- [ ] Store listings drafted, privacy labels accurate
- [ ] Demo GIF ≤ 5 s, shows selection → fix → insert, no cuts
- [ ] Benchmarks reproduced on a clean machine
- [ ] Support address and security contact live
- [ ] Launch post written: problem, demo, numbers, limits, link
