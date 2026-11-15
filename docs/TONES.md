# Status tones

Two independent layers.

| Layer | Count | Purpose | Visibility |
|---|---|---|---|
| **Register vibes** | 8 | Professional, Elegant, Emotional, Funny, Energetic, Casual, Gen Z, Islamic | always available |
| **Status tones** | 36 | voice of a moment: Busy, Chilling, Studying, Coffee, Do Not Disturb, Naughty … | surfaced by context, never all at once |

A user picks a register when they care about formality. They pick a status tone when they care about
*how they sound right now*. Both feed the same decoder; the verifier does not relax for either.

## 1. Why tones are contextual, not a menu

Thirty-five chips in a floating card is a menu nobody reads. The card shows **at most four** tone
chips chosen from the detected context, plus a `More` button that opens the full grouped sheet.

```
surface = top4( 0.6 * context_match + 0.3 * smart_priors + 0.1 * recency )
```

Hard filters run before ranking:

1. A tone whose `allowed_contexts` do not intersect the detected context is dropped.
2. A tone whose `blocked_contexts` match is dropped, regardless of score.
3. If context confidence < 0.55, no tone chips are shown at all — only the seven register vibes.
4. Sensitive contexts (condolence, legal, medical, complaint, apology) allow only the
   `sensitive_safe` set below.

### 1.1 Pinned row — never disappears

Five chips are always present: **Professional, Gen Z, Energetic, Casual, Funny**. The user can pin
one more (or swap one out) after 20 accepted rewrites, giving a personal "most used" slot.

Pinned tones are **never removed** from the card. In a context where a pinned tone is unsafe (Gen Z
in a condolence message, Casual in a legal notice), the chip stays visible but is **disabled with a
one-line reason**. Visible and selectable are different states; hiding a familiar control is worse
than explaining why it is off.

### 1.2 Recommended row — what changes with context

Below the pinned row, up to four tones are recommended for the current message, excluding anything
already pinned. This is the only part of the tone UI that changes between messages. Everything else
lives behind `More` (36 entries, five groups plus Adult).

## 2. Style profile

Each tone is a structured voice, not a free-form instruction. The profile drives generation and
gives the trainer a compact target:

| Field | Range | Meaning |
|---|---|---|
| `brevity` | 1–5 | 1 = expansive, 5 = telegram |
| `warmth` | 1–5 | 1 = neutral/clinical, 5 = affectionate |
| `formality` | 1–5 | 1 = chat, 5 = written formal |
| `energy` | 1–5 | 1 = still, 5 = high |
| `emoji` | none / low / yes | default emoji policy; the global toggle always wins |
| `caps` | normal / lower | lowercase styling allowed or not |
| `slang` | 0–2 | how much Gen Z lexicon is permitted |

## 3. Catalog

35 tones in five groups. `id` is the frozen token id.

### Feelings

| id | Label | Voice | brevity | warmth | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 48 | Happy | bright, simple, genuine | 3 | 5 | 2 | 4 | low |
| 49 | Broken | quiet, vulnerable, short | 3 | 4 | 1 | 1 | none |
| 50 | Luck Come to Me | hopeful, lightly playful | 3 | 3 | 2 | 3 | low |
| 51 | We Got This | encouraging, steady | 2 | 5 | 2 | 5 | yes |
| 52 | Exhausted | flat, honest, clipped | 2 | 3 | 1 | 1 | none |
| 53 | Zoning Out | distant, minimal | 2 | 2 | 1 | 1 | none |
| 54 | Fighting | tense, direct, no cushioning | 2 | 2 | 2 | 3 | none |
| 55 | Low Mood | soft, understated | 3 | 4 | 2 | 1 | none |
| 56 | Thinking | measured, provisional | 3 | 2 | 3 | 2 | none |
| 57 | Energetic | fast, punchy, forward | 2 | 3 | 2 | 5 | yes |
| 58 | bot | literal, neutral, faintly robotic | 4 | 2 | 4 | 2 | none |

### Work & Study

| id | Label | Voice | brevity | warmth | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 59 | Hardworking | focused, concrete | 3 | 2 | 4 | 4 | none |
| 60 | Studying | quiet, methodical | 3 | 2 | 3 | 2 | none |
| 61 | Busy | clipped, efficient, no small talk | 5 | 2 | 4 | 3 | none |
| 62 | Slackin' | light, self-aware | 2 | 3 | 1 | 3 | low |
| 63 | Work Trip | practical, travel-log | 3 | 3 | 3 | 2 | none |
| 64 | Rushing Home | hurried, immediate | 5 | 3 | 2 | 3 | none |
| 65 | Do Not Disturb | minimal, polite, final | 5 | 1 | 3 | 1 | none |

### Activities

| id | Label | Voice | brevity | warmth | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 31 | Having Fun | loose, upbeat | 2 | 5 | 1 | 5 | yes |
| 32 | Checking-In | brief status update | 2 | 4 | 2 | 4 | low |
| 33 | Workout | physical, short bursts | 2 | 3 | 2 | 4 | low |
| 34 | Coffee | small, warm ritual | 2 | 4 | 1 | 3 | low |
| 35 | Milk Tea | same as Coffee, softer | 2 | 4 | 1 | 3 | low |
| 36 | Eating | casual, present-tense | 2 | 4 | 1 | 3 | low |
| 37 | Super Parent | proud, patient, practical | 2 | 5 | 2 | 4 | low |
| 38 | Saving the World | mock-heroic, dramatic | 2 | 4 | 2 | 5 | yes |
| 39 | Taking Selfie | playful, self-referential | 1 | 4 | 1 | 4 | yes |

### Breaks

| id | Label | Voice | brevity | warmth | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 40 | Meditating | slow, even, spacious | 3 | 3 | 2 | 1 | none |
| 41 | Chillin' at Home | relaxed, lowercase-friendly | 2 | 4 | 1 | 2 | low |
| 42 | Sleeping | minimal, winding down | 2 | 2 | 1 | 1 | none |
| 43 | Playing with a Cat | affectionate, distracted | 2 | 5 | 1 | 3 | yes |
| 44 | Walking a Dog | easy, outdoorsy | 2 | 4 | 1 | 3 | low |
| 45 | Gaming | brisk, in-group | 2 | 3 | 1 | 4 | low |
| 46 | Music | ambient, sensory | 2 | 3 | 2 | 3 | low |

### More

| id | Label | Voice | brevity | warmth | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 47 | (Mysterious) | coy, withheld, short | 4 | 1 | 2 | 2 | none |

### Adult (18+, opt-in)

| id | Label | Voice | brevity | warmth | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 66 | Naughty | playful, flirtatious, cheeky, suggestive but never explicit | 2 | 5 | 1 | 4 | low |

## 4. Context gating

| Context | Allowed groups | Blocked tones |
|---|---|---|
| professional email, application, report | Work & Study, Thinking | Having Fun, Saving the World, Taking Selfie, Slackin', Gaming, Fighting, Broken |
| casual chat | all | none |
| condolence, apology | sensitive set only | playful and mock-heroic tones |
| legal, medical, complaint | Thinking, Busy, Do Not Disturb | everything playful |
| food or drink | Coffee, Milk Tea, Eating, Chilling | Fighting, DND |
| fitness | Workout, Energetic, We Got This | Sleeping, Zoning Out |
| late night | Sleeping, Low Mood, Chilling, Music | Workout, Hardworking |

Adult mode, when enabled, adds one rule: `Naughty` is available only in private/casual contexts and
only when the minor-reference and non-consent checks both pass. It is never recommended automatically;
it lives in `More → Adult`.

`sensitive_safe` = Happy, We Got This, Low Mood, Exhausted, Thinking, Busy, Do Not Disturb.

## 5. Safety and quality rules

1. A tone never changes facts, entities, numbers, or negation. Same verifier as Vibe; failure falls
   back to the closest register vibe, never to a degraded tone.
2. A tone never adds emoji beyond its policy and the global toggle.
3. `Fighting` and `Broken` are never auto-suggested; the user must open `More`.
4. `bot` must read as deliberately flat, not as broken English. If it fails the fluency check, it is
   withdrawn.
5. Tone + register never conflict silently: choosing Casual while a Work tone is active asks which
   one wins, once, and remembers the answer for the session.
6. Every chip has a one-line voice description on hover/focus. No cryptic labels.

### 5.7 Adult mode and the Naughty tone

The product is used by adults writing real messages, some of them flirtatious. It does not
moralise, and it does not break when the text is adult. It also does not become an explicit-content
generator.

- **Opt-in, off by default.** Onboarding asks for an 18+ confirmation once. Until then `Naughty` is
  absent from every surface and adult vocabulary is never suggested.
- **Suggestive, not explicit.** `Naughty` rewrites toward playful, flirtatious, cheeky. It does not
  produce graphic sexual content. If a request would require it, the result falls back to the
  nearest safe tone and says so.
- **Hard blocks, no partial output.** Any reference to minors, non-consent, coercion, or incest makes
  adult tones unavailable and the rewrite refuses outright. Ambiguity resolves to refusal, not to a
  best guess.
- **Never recommended.** `Naughty` appears only under `More → Adult`; it is never auto-surfaced, even
  with Smart Mode priors.
- **Professional and sensitive contexts.** Suppressed, like every other playful tone.
- **Adult text is handled normally otherwise.** FIX preserves profanity and adult wording instead of
  censoring it. Silently sanitising a user's message is a correctness bug, not politeness.
- **Local only.** Adult content never leaves the device and is never stored, like all other text.
- **Store rating.** The release ships with a mature rating and accurate content descriptors where
  adult mode is included.

### 5.8 Islamic register

`<VIBE:ISLAMIC>` (id 67) is a register, not a status tone, and not a religious authority.

| Attribute | Value |
|---|---|
| Voice | respectful, warm, clear, measured |
| Slang | none |
| Emoji | none by default; one neutral emoji only if the toggle is on |
| Borrowed phrases | `insha'Allah`, `alhamdulillah`, `jazak Allahu khayran` only where the sentence invites them |
| Forbidden | irreverence about religion, invented religious claims, mock-heroic or flirtatious registers |
| Verse lock | if the selection contains a Quranic verse or a hadith, that span is never rewritten |
| Adult mode | mutually exclusive; opening the Muslim section disables adult mode for the session |

It styles the user's own sentence. It does not answer religious questions, quote scripture, or issue
rulings. Those live in the Muslim library, as cited text.

## 6. Training and cost

| Item | Value |
|---|---|
| Data | 36 tones × 4,000 pairs = 144,000, style-profile-conditioned, entailment-filtered |
| Eval | 100 human-checked samples per tone (Naughty reviewed twice, for tone and for safety) |
| Gate | meaning preservation ≥ 0.97; voice-match ≥ 0.90 by blind pairwise rating |
| Params | `tone_logits` head, 35 × 512 = 18 K (negligible) |
| Runtime cost | ranking 35 vectors < 0.2 ms; generation identical to Vibe |
| UI cost | at most 4 chips inline; full sheet behind `More` |

## 7. Tone guide (in-app)

The `More` sheet links to a short guide: what a tone changes, what it never changes, which tones are
safe at work, why "Saving the World" is not for a resignation letter, and — behind the adult gate —
what `Naughty` will and will not do. Same educative posture as the phrase guide, because the
product's job is to teach, not to decorate.
