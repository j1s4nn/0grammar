# UI specification

This is a build contract, not a mood board. Every screen has states, copy, and acceptance criteria.

## 1. Stack and shell

Tauri v2, TypeScript, Tailwind. Single window for the desktop app; the floating card is a
transparent, always-on-top window (360 × 132 compact, 420 × 360 expanded). Mobile has no floating
window: entry is the OS text action (Android) or Share Extension (iOS).

## 2. Trigger state machine (strict)

```
IDLE ──selection release, non-empty──► ARMED
IDLE ──click / keypress / scroll / empty selection──► IDLE   (never ARMED)
ARMED ──selection cleared or 4 s idle──► IDLE
ARMED ──click trigger──► ACTION
ACTION ──result / dismiss──► IDLE
```

Rules enforced in code and covered by tests:

1. Selection length must be ≥ 1 visible grapheme after trimming; whitespace-only selections never
   arm the trigger.
2. Trigger appears only after the drag release event or a keyboard selection commit, never during
   the drag.
3. Clicking inside the selection, typing, scrolling, or switching windows without a selection never
   arms it.
4. The trigger is positioned 12 px right/below the selection end, clamped to the screen with an 8 px
   margin; it follows the active monitor's DPI.
5. Escape anywhere returns to `IDLE` and restores focus to the source app.

Negative-path tests (all mandatory): click, double-click word, triple-click paragraph, ctrl+A in an
empty field, scroll, hover, typing, right-click, drag with no movement, drag ending on the trigger,
selection in an elevated window.

## 3. Screens

Screens: onboarding (3 steps, includes deliberation disclosure), floating card (compact/expanded),
Learn drawer, Insights, Settings, About, **About me**, model status, **Muslim library**.

### 3.1 Floating card

| Element | Behaviour |
|---|---|
| Header | product mark, `Refresh` icon, `×` close |
| Diff body | word-level diff, colour roles in §5, original and corrected in the same reading position |
| Primary button | `Insert` when the target is editable, `Copy` when read-only; never both |
| Vibe pills | 8 register pills; selected pill persists for the session |
| Tone chips | a pinned row that never disappears, plus up to 4 context recommendations, plus `More` |
| Phrase button | opens the phrase panel for the corrected text |
| Tense control | `Present · Past · Future`, visible after a FIX, hidden otherwise |
| Toggles | emoji on/off, full form `Off/Smart/Always`, Smart Mode |
| Secondary | `Learn` |
| Footer | legend toggle, shortcut hint |

States: `loading`, `result`, `abstain`, `error`, `model-missing`, `limit-exceeded`, `confirmed`.
Skeleton appears within one frame; no layout shift when the result arrives.

### 3.2 Diff rendering

- Word-level, original order preserved; insertions inline, deletions struck and dimmed, never a
  side-by-side column that forces eye jumps.
- At most 3 lines in compact mode with a fade; expansion shows the full text.
- Very long selections render windowed; the first window paints before the rest arrive.
- Each changed span is addressable for keyboard review (`Tab` walks changes, `Shift+Tab` reverses).

### 3.3 Vibe result

Same diff view. The "Thinking · N ms" chip appears only while deliberation runs and disappears on
result. If the verifier downgraded the result, a quiet note states the rung ("lighter edit applied").

### 3.4 Learn drawer

- One sentence, ≤15 words, large type, category colour rail on the left.
- "You have made this mistake N times" with the trend (improving / steady / stuck).
- "Practice this" re-runs LEARN on the stored pattern.
- Never auto-opens. Only a click opens it.

### 3.5 Insights

- Top 5 mistake categories with counts, 30 / 90 / 365-day trend, colour rail.
- Empty state explains how data accumulates, with a link to the privacy statement.
- `Clear history` lives here, behind confirmation.

### 3.6 Settings

Model status (provider, artifact hash, memory), Smart Mode, full-form default, emoji default,
shortcuts (with conflict detection), reduced motion, lean mode, data folder, privacy statement.

### 3.7 Onboarding (3 steps)

1. What it does, with the selection-only rule stated plainly.
2. Deliberation and privacy disclosure (exact text in §4).
3. Permissions: Accessibility/UIA where required, with a deep link and a plain-language reason.

Adult mode is a separate opt-in, never part of first-run: Settings → `Adult mode (18+)` with an age
confirmation. Until it is on, `Naughty` is absent from every surface, including `More`.

### 3.8 Phrase panel

Opens from the `Phrase` button, one sentence at a time. It is a suggestion list, not an auto-rewrite.

```
┌ Phrase suggestions ─────────────────────────────┐
│ [Idioms] [Proverbs] [Phrasal verbs] [Collocations]│
│                                                   │
│ Sentence 2 of 3                                   │
│ "He was very angry about the delay."              │
│                                                   │
│ ☐ see red            idiom · informal             │
│   to become very angry                            │
│   "She saw red when she read the email."          │
│                                                   │
│ ☐ lose one's temper  idiom · neutral              │
│   to become angry suddenly                        │
│                                                   │
│ ☐ take issue with    collocation · formal         │
│   to disagree with something                      │
│                                                   │
│ 1 of 3 phrases used        [Apply selected]       │
└───────────────────────────────────────────────────┘
```

Rules:

- One phrase per sentence, three per 1,000 words. The counter is visible and stops the user from
  idiomatising an entire document.
- Type filters default to phrasal verbs + collocations; proverbs are off until the user enables them.
- Every entry shows form, literal meaning, register, and an example. That is the teaching payload.
- Candidates flagged sensitive for the detected context are not shown at all, with a one-line
  explanation ("not suggested for condolence messages").
- Nothing is applied until `Apply selected`. Applied phrases become part of the diff and remain
  undoable.
- Pressing `Esc` closes the panel and leaves the text untouched.

### 3.9 Phrase guide

Reachable from the panel and from Settings. Three pages plus a browser:

1. **How suggestions work** — retrieval from a fixed bank, why nothing is invented.
2. **When not to use an idiom** — condolence, legal, medical, complaints, cross-cultural audiences.
3. **Register and density** — why three phrases in one paragraph is worse than zero.
4. **Browse the bank** — search, filter by type/register, each entry with meaning, example, and
   "when to avoid".

The guide is content, shipped offline, versioned with the bank.

### 3.10 Tone sheet

The card always shows a **pinned row**: Professional, Gen Z, Energetic, Casual, Funny, plus one
personal slot. Below it, up to four **recommended** tones for this message. `More` opens everything.

```
Tone                         [?]
[ Professional ] [ Gen Z ] [ Energetic ] [ Casual ] [ Funny ] [ ★ ]
  for this message:  Busy   Studying   Coffee   Chillin' at Home     More

  Selected: Busy      [ Apply ]
```

Rules:

- **Pinned chips never disappear.** In a context where one is unsafe it is rendered disabled with a
  one-line reason ("not for a condolence message"). Removing a familiar control is worse than
  explaining why it is off.
- Recommended chips are context-selected; a tone that does not fit is absent, not greyed out.
- In sensitive contexts only the sensitive-safe set is recommended, and the sheet says why.
- `Fighting` and `Broken` are never recommended; they exist only in the sheet.
- Each chip has a one-line voice description on hover and focus.
- Choosing a tone while a conflicting register vibe is active asks once which one wins and
  remembers the answer for the session.
- `More` groups the catalog: Feelings, Work & Study, Activities, Breaks, More, and **Adult** — the
  last one only when adult mode is enabled.
- The sheet links to the Tone guide (what a tone changes, what it never changes, which tones are
  safe at work, and — behind the adult gate — what `Naughty` will and will not do).

### 3.11 Muslim library

A full-window section, not a floating card. Tabs: **Quran · Basics · Living · History ·
Contributions · Glossary**.

```
Muslim                                    [ Search ]  [ Bookmarks ]
[ Quran ] [ Basics ] [ Living ] [ History ] [ Contributions ] [ Glossary ]

  1. Al-Fatihah                                   7 verses
  ─────────────────────────────────────────────────────────
  1:1  بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ
       In the name of Allah, the Beneficent, the Merciful.
       ── locked verse, read-only ──
  1:2  ٱلْحَمْدُ لِلَّهِ رَبِّ ٱلْعَٰلَمِينَ
       Praise be to Allah, Lord of the Worlds.

  Translation: Pickthall (1930) · public domain      [ About this text ]
```

Rules:

- Verse blocks are **read-only**: no selection trigger, no tone, no editing, no copy-to-fix.
- The footer always names the translation and edition; a link explains that a translation is not the
  Quran itself.
- One visible disclaimer in About and in the library header: educational content with cited sources,
  not a fatwa.
- Search returns verse references and snippets; clicking opens the verse in place.
- Bookmarks are local, content-free (surah and ayah only), and encrypted like the ledger.
- Opening the library **disables adult mode for the session** and hides the adult group; the Islamic
  tone never appears next to `Naughty`.
- No chat box, no "ask a question" input, no generated religious answer. If the user asks for one,
  the app explains that it does not generate scripture or rulings.

### 3.12 About me and the creator row

**About me** is one calm screen, not a landing page:

```
j1s4nn                                   version 1.0.0
Md Jisan Hossen
0grammar — the grammar checker that never phones home.

[ GitHub ] [ Hugging Face ] [ Kaggle ] [ Website ]
[ LinkedIn ] [ X ]                         (only if verified)

Educational content with cited sources. Not a fatwa.
Privacy: no network, no telemetry, no account.
```

Rules:

- Links come from `assets/brand.json`; only entries marked `enabled` render. An unverified handle is
  simply absent, never a guess.
- Hovering shows the destination domain before the click.
- The app opens the system browser on an explicit click. It never fetches the page itself.
- No tracking parameters, no shorteners, no affiliate tags.
- If the config is missing or unsigned, the block renders as text with no links.
- The model plays no part: no brand token, no training data, no generated link.

**Creator row** in the command palette:

- Triggers only on an exact, case-insensitive match of `j1s4nn` or `@j1s4nn`.
- A single row: "Creator — j1s4nn", opening the About me screen.
- The name "Jisan" alone does **not** trigger. It is a common given name; auto-linking it to one
  person would be wrong for everyone else and reads as spam.
- It never appears in the writing card, the diff, the ledger, or any message text.

## 4. Copy strings (canonical)
| Key | Text |
|---|---|
| `disclosure.deliberation` | Tone rewrites use a brief on-device deliberation (max 4 steps, about 10 ms). Everything runs locally. Nothing is uploaded. Nothing is generated unless you select text and press an action. |
| `error.abstain` | No confident fix. |
| `error.limit.fix` | Select up to 1,000 words. |
| `error.limit.vibe` | Tone rewrite supports up to 200 words. |
| `error.model_missing` | Model unavailable. Repair? |
| `tense.conflict` | This text refers to a time that conflicts with the tense you chose. Switch anyway? |
| `refresh.confirm` | Reset cache and habits? Your mistake history is kept unless you also clear it. |
| `refresh.done` | Clean. |
| `phrase.none` | No natural phrase for this sentence. |
| `phrase.limit` | That is already three phrases for this text. |
| `phrase.sensitive` | Not suggested for this kind of message. |
| `slang.warning` | Gen Z slang is very informal and can land badly outside casual chat. Use it only where that is the point. |
| `slang.line` | rizz — charm or charisma; Gen Z slang, not for work email. |
| `slang.suppressed` | Slang is off for professional text. |
| `tone.more` | More tones |
| `tone.none` | No tone fits this message. |
| `tone.hidden` | Playful tones are hidden for this kind of message. |
| `tone.conflict` | You chose Casual earlier. Use this tone instead? |
| `tone.disabled` | Not for this kind of message. |
| `adult.confirm` | Adult mode produces flirtatious, suggestive rewrites. It is not explicit and never available for text involving minors. Confirm you are 18 or older. |
| `adult.blocked` | This text can't be rewritten in an adult tone. |
| `adult.off` | Adult mode is off. |
| `muslim.disclaimer` | Educational content with cited sources. Not a fatwa. For rulings, consult a qualified scholar you trust. |
| `muslim.translation` | A translation is an interpretation, not the Quran itself. |
| `muslim.locked` | Verses are read-only. |
| `muslim.no_generation` | 0grammar does not generate scripture or religious rulings. It shows verified text. |
| `muslim.adult_off` | Adult mode is paused while the Muslim library is open. |
| `about.made_by` | Made by j1s4nn — Md Jisan Hossen. |
| `about.links` | Only verified profiles are listed. |
| `creator.row` | Creator — j1s4nn |
| `permission.reason` | 0grammar needs to read the text you select. It does not read anything else. |

Tone: plain, short, no exclamation marks, no marketing.

## 5. Colour roles

Colour carries meaning on the text itself, and is never the only signal.

| Role | Visual | Non-colour redundancy |
|---|---|---|
| Error | red `#DC2626`, wavy underline | wavy underline, strikethrough for deletions |
| Fix | green `#15803D`, medium weight | weight change, subtle pill background |
| Protected | blue `#2563EB` | lock glyph on hover/focus |
| Tense-shifted verb | violet `#7C3AED`, dotted underline | dotted underline |
| Category rail | 6 Okabe–Ito-derived hues | rail icon + label |
| Focus | 2 px outline, offset 2 px | visible in high-contrast mode |

Contrast ≥ 4.5:1 in light and dark. Dark mode uses its own tuned values, never an inversion.
Grayscale and deuteranopia snapshots are part of the visual test suite.

## 6. Motion

| Interaction | Duration | Easing |
|---|---|---|
| Trigger appear | 120 ms | `cubic-bezier(.2,.8,.2,1)`, scale .9 → 1 |
| Card enter | 160 ms | same, translateY 8 → 0 |
| Card exit | 120 ms | reverse |
| Diff highlight | 140 ms | background fade |
| Refresh confirmation | 300 ms | checkmark draw |
| Drawer | 180 ms | height + opacity |

Only `transform` and `opacity` animate. Layout-affecting properties never animate. Under
`prefers-reduced-motion`, durations become 0 ms and the checkmark becomes a static icon.

## 7. Shortcuts

Defaults: `Ctrl/Cmd + Alt/Option + G` fix; `Ctrl/Cmd + Alt/Option + 1..6` vibes; `+L` learn;
`+E` emoji; `Esc` dismiss; `Enter` apply. `Alt+Shift` is explicitly avoided because Windows uses it
for input-language switching.

Every accelerator is configurable, and registration failure (OS or app conflict) surfaces a visible
warning with the conflicting chord named. No silent no-op shortcuts.

## 8. Accessibility (target WCAG 2.2 AA)

- Full keyboard operation, logical focus order, no focus traps, focus returns to the source app.
- Screen-reader announcements: "3 corrections proposed. Press Enter to insert." Diff changes are
  exposed as a list of edits, not as colour.
- 200 % zoom without loss of function; text scales with OS settings.
- Reduced motion honoured; high-contrast theme provided; no text in images.
- Test matrix: NVDA + Firefox, Narrator + Edge, VoiceOver + Safari, TalkBack + Chrome.

## 9. Acceptance criteria (per screen, mandatory)

1. Every state in §3 has a rendering test.
2. Every string in §4 appears exactly once in the bundle and is referenced by key.
3. No screen has a layout shift after the first paint (CLS = 0 in the test harness).
4. The card is operable end to end with keyboard only.
5. Grayscale and deuteranopia renders keep all distinctions.
6. The trigger never appears in any of the negative-path tests.
7. Refresh, tense, and learn actions are reversible or explicitly confirmed.
8. Phrase suggestions never exceed the density cap, never appear for sensitive contexts, and never
   apply without an explicit selection.
9. The Gen Z pill shows its warning exactly once, and is visibly disabled in professional contexts.
10. Every slang or phrase explanation in LEARN is labelled and under 15 words.
11. The card never renders more than four tone chips; the full catalog is reachable only through
    `More`; no playful tone appears in a sensitive context.
12. The pinned row is present in every state, including error and abstain; unsafe pinned chips are
    disabled with a reason, never removed.
13. With adult mode off, `Naughty` appears nowhere in the UI, in search, or in the guide.
14. Verse blocks cannot be selected, rewritten, or copied into a fix action.
15. Opening the Muslim library disables adult mode for the session and hides the adult group.
16. Every library entry shows its source and edition; the disclaimer is visible without scrolling.
17. About me renders only enabled links; hovering reveals the destination domain.
18. The creator row appears only for the exact handle, never for the name alone, and never inside
    the writing card.
