# Status tones

Two layers.

| Layer | Count | Purpose | Visibility |
|---|---|---|---|
| **Register vibes** | 8 | Professional, Elegant, Emotional, Funny, Energetic, Casual, Gen Z, Islamic | always available |
| **Status tones** | 20 | voice of a moment: Busy, Studying, Chilling, Coffee, Do Not Disturb, Naughty … | pinned row + context recommendations |

The catalog was pruned from 36 to 20. A tone earns its place only if it (a) changes sentence-level
style measurably, (b) is usable in a real message, and (c) does not duplicate another tone or a
register. Everything else was a status emoji pretending to be a writing style.

## 1. Pinned row — never disappears

Five chips are always present: **Professional, Gen Z, Energetic, Casual, Funny**. The user can pin
one more after 20 accepted rewrites, giving a personal slot.

Pinned tones are never removed. In an unsafe context a pinned chip is **disabled with a one-line
reason**, not hidden.

## 2. Recommended row — what changes with context

Up to four tones, ranked by

```
surface = top4( 0.6 * context_match + 0.3 * smart_priors + 0.1 * recency )
```

Hard filters run first: tones whose allowed contexts do not match are dropped; blocked contexts are
dropped; below 0.55 context confidence no recommendations appear at all. The rest of the catalog
lives behind `More` (20 entries, five groups).

## 3. Style profile

| Field | Range | Meaning |
|---|---|---|
| `brevity` | 1–5 | 1 = expansive, 5 = telegram |
| `warmth` | 1–5 | 1 = neutral, 5 = affectionate |
| `formality` | 1–5 | 1 = chat, 5 = written formal |
| `energy` | 1–5 | 1 = still, 5 = high |
| `emoji` | none / low / yes | default policy; the global toggle always wins |
| `caps` | normal / lower | lowercase styling allowed or not |
| `slang` | 0–2 | how much Gen Z lexicon is permitted |

## 4. Catalog — 20 tones

### Feelings (5)

| id | Label | Voice | brev | warm | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 31 | Happy | bright, simple, genuine | 3 | 5 | 2 | 4 | low |
| 32 | We Got This | encouraging, steady | 2 | 5 | 2 | 5 | yes |
| 33 | Exhausted | flat, honest, clipped | 2 | 3 | 1 | 1 | none |
| 34 | Low Mood | soft, understated | 3 | 4 | 2 | 1 | none |
| 35 | Thinking | measured, provisional | 3 | 2 | 3 | 2 | none |

### Work & Study (4)

| id | Label | Voice | brev | warm | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 36 | Hardworking | focused, concrete | 3 | 2 | 4 | 4 | none |
| 37 | Studying | quiet, methodical | 3 | 2 | 3 | 2 | none |
| 38 | Busy | clipped, efficient, no small talk | 5 | 2 | 4 | 3 | none |
| 39 | Do Not Disturb | minimal, polite, final | 5 | 1 | 3 | 1 | none |

### Activities (5)

| id | Label | Voice | brev | warm | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 40 | Having Fun | loose, upbeat | 2 | 5 | 1 | 5 | yes |
| 41 | Checking-In | brief status update | 2 | 4 | 2 | 4 | low |
| 42 | Workout | physical, short bursts | 2 | 3 | 2 | 4 | low |
| 43 | Coffee | small, warm ritual | 2 | 4 | 1 | 3 | low |
| 44 | Super Parent | proud, patient, practical | 2 | 5 | 2 | 4 | low |

### Breaks (5)

| id | Label | Voice | brev | warm | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 45 | Meditating | slow, even, spacious | 3 | 3 | 2 | 1 | none |
| 46 | Chillin' at Home | relaxed, lowercase-friendly | 2 | 4 | 1 | 2 | low |
| 47 | Sleeping | minimal, winding down | 2 | 2 | 1 | 1 | none |
| 48 | Gaming | brisk, in-group | 2 | 3 | 1 | 4 | low |
| 49 | Music | ambient, sensory | 2 | 3 | 2 | 3 | low |

### Adult (1)

| id | Label | Voice | brev | warm | formal | energy | emoji |
|---|---|---|---|---|---|---|---|
| 50 | Naughty | playful, flirtatious, suggestive but never explicit | 2 | 5 | 1 | 4 | low |

## 5. Pruned from the catalog (16)

| Removed | Why |
|---|---|
| Milk Tea | identical profile to Coffee; pure duplication |
| Eating | an activity, not a writing voice |
| Taking Selfie | an action; no sentence-level style |
| Playing with a Cat | an activity; no distinct voice |
| Walking a Dog | an activity; no distinct voice |
| Broken | overlaps Low Mood, and sits dangerously close to grief contexts |
| Zoning Out | overlaps Exhausted |
| Luck Come to Me | no distinct style; superstitious framing |
| Fighting | confrontational voice, almost never the right suggestion |
| Saving the World | mock-heroic; high embarrassment risk |
| Mysterious | a gimmick, not a voice |
| bot | gimmick, and it produces deliberately poor English — wrong for a learning product |
| Energetic | already a register vibe; duplication |
| Slackin' | overlaps Chillin' |
| Work Trip | situational, no voice |
| Rushing Home | overlaps Busy |

Pruning cut the tone dataset from 144k to 80k pairs, shrank the `More` sheet by half, and removed
four tones that could embarrass a user in the wrong context. Speed and safety improved at the same
time, which is the only reason to do it.

## 6. Context gating

| Context | Allowed groups | Blocked tones |
|---|---|---|
| professional email, application, report | Work & Study, Thinking | Having Fun, Super Parent, Gaming |
| casual chat | all | none |
| condolence, apology | sensitive set | playful tones |
| legal, medical, complaint | Thinking, Busy, Do Not Disturb | everything playful |
| food or drink | Coffee, Chilling | Do Not Disturb |
| fitness | Workout, We Got This, Energetic (register) | Sleeping |
| late night | Sleeping, Low Mood, Chilling, Music | Workout, Hardworking |

`sensitive_safe` = Happy, We Got This, Low Mood, Exhausted, Thinking, Busy, Do Not Disturb.

## 7. Safety and quality rules

1. A tone never changes facts, entities, numbers, or negation. Same verifier as Vibe; failure falls
   back to the closest register, never to a degraded tone.
2. A tone never adds emoji beyond its policy and the global toggle.
3. `Naughty` is never auto-suggested; it lives behind `More → Adult`.
4. Tone + register never conflict silently: choosing Casual while a Work tone is active asks once
   which one wins and remembers the answer for the session.
5. Every chip has a one-line voice description on hover/focus.

### 7.1 Adult language and the Naughty tone

Adult vocabulary is **handled by default, everywhere**. If someone writes to a partner or a friend
group about their body, their relationship, or their night, FIX corrects the grammar like any other
text. It does not refuse, censor, flag, or moralise. A writing tool that goes quiet when the topic
gets human is a broken writing tool.

`Naughty` is a tone, not a filter. When the text already carries adult or flirty language, it makes
the phrasing more playful and flirtatious. It does not inject new explicit content, and it never
invents sexual material the user did not write.

Hard limits, narrow and absolute: any reference to minors, non-consent, coercion, or incest disables
the tone and the rewrite refuses with no partial output. Everything else is fair game.

`Naughty` sits under `More`, is never auto-recommended, and is never combined with the Islamic
register or a professional context. There is no age gate on grammar correction; a one-time note
explains what the tone does.

### 7.2 Islamic register

`<VIBE:ISLAMIC>` (id 51) is a register, not a status tone, and not a religious authority.

| Attribute | Value |
|---|---|
| Voice | respectful, warm, clear, measured |
| Slang | none |
| Emoji | none by default |
| Borrowed phrases | `insha'Allah`, `alhamdulillah`, `jazak Allahu khayran` only where the sentence invites them |
| Forbidden | irreverence, invented religious claims, mock-heroic or flirtatious registers |
| Verse lock | Quran and hadith spans are never rewritten |
| Adult mode | mutually exclusive |

It styles the user's sentence. It does not answer religious questions or quote scripture; that is the
library's job, with citations.

## 8. Training and cost

| Item | Value |
|---|---|
| Data | 20 tones × 4,000 pairs = 80,000, style-conditioned, entailment-filtered |
| Eval | 100 human-checked samples per tone |
| Gate | meaning preservation ≥ 0.97; voice match ≥ 0.90 by blind pairwise rating |
| Params | `tone_logits`, 20 × 512 = 10 K |
| Runtime | ranking 20 vectors < 0.1 ms; generation identical to Vibe |
| UI | pinned row + max 4 recommendations; full sheet behind `More` |

## 9. Tone guide

The `More` sheet links to a short guide: what a tone changes, what it never changes, which tones are
safe at work, and — behind the adult gate — what `Naughty` will and will not do.
