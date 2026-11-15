# Habit tracking and learning path

The product has three surfaces: **Fix** (spelling and grammar), **Vibe** (tones), **Learn** (tips and
progress). This document defines how Learn remembers what a user keeps getting wrong, without storing
a single sentence, and how that memory becomes a path instead of a counter.

## 1. What "habit" means here

A habit is not a raw count. "You missed articles 94 times" is a scoreboard; it does not tell the user
whether they are improving, or whether they simply write more. The unit of tracking is therefore an
**opportunity**, not an error:

```
opportunity = a place where a category could be applied
error       = an opportunity where it was applied wrongly
rate        = errors / opportunities
```

Each category is tracked with both counters, every day. A user who writes twice as much does not look
twice as bad, and a category that never appears does not look mastered.

## 2. What is stored

### 2.1 `habit_state.bin` — hot state, sealed, ~153 bytes

| Field | Size | Notes |
|---|---|---|
| magic, version, flags | 8 B | magic `0x3047524D`, version 2 |
| created_at, updated_at | 16 B | `u64` seconds |
| topic EMA × 12 | 48 B | `f32`, normalised |
| vibe EMA × 6 | 24 B | `f32`, normalised |
| error bitmask | 8 B | bit *i* = category *i* has ever occurred |
| mastery × 40 | 40 B | `u8` per category, 0–255, derived |
| review-due bitmap | 5 B | 40 bits |
| CRC32 | 4 B | IEEE 802.3 |

Sealed with AES-256-GCM using a key in the OS keychain, same as the ledger. The file never contains
text. The derived mastery bytes mean the UI can draw the path without opening the database.

### 2.2 `mistakes.db` — evidence, ≤10 MB

```sql
events(id INTEGER PK, cat_id INT, subcat INT, sig BLOB, first_seen INT, last_seen INT,
       opportunities INT, errors INT, streak_ok INT, resolved INT)
daily(cat_id INT, day INT, opportunities INT, errors INT, PRIMARY KEY(cat_id, day))
tips(cat_id INT, text TEXT, updated_at INT, shown INT, helped INT)
reviews(cat_id INT, due_at INT, interval_idx INT, last_result INT)
bloom(id INTEGER PRIMARY KEY CHECK(id = 0), bits BLOB NOT NULL)

CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
```

- `sig` is the first 8 bytes of **keyed** BLAKE3 over `(category, corrected_token, left_bigram,
  right_bigram)`. Keyed, not plain: a 8-byte hash of a small context space is otherwise
  dictionary-attackable. The key lives in the keychain and never leaves the device.
- `daily` is retained for **365 days**. It is tiny: 40 categories × 365 days × 12 bytes ≈ 175 KB.
- `events` holds distinct signatures, not occurrences, and is the only table that can be evicted.

## 3. How mastery is computed

Per category, a Beta posterior over success:

```
α = 1 + errors_decayed
β = 1 + (opportunities - errors)_decayed
mastery = 1 - α / (α + β)
```

Counts decay with a 45-day half-life, so a mistake from last spring does not brand the user forever
and recent progress actually moves the number. `mastery` is written into the hot file as a byte.

**Resolution** is not "absence". A category is resolved only after **three consecutive opportunities
without an error**. Absence is how avoidance looks, and avoidance is not mastery.

## 4. The learning path

Four states, driven by data, not by streaks:

| State | Trigger | What the user sees |
|---|---|---|
| **Cold** | < 20 actions | no personalisation; one generic tip per fix; no claims about progress |
| **Diagnosing** | 20–50 actions | top 3 categories, with counts and rates, phrased as "your pattern" |
| **Practicing** | top-3 mastery < 0.8 | one review card per session, spaced schedule, progress bars |
| **Maintaining** | all ≥ 0.8 for 14 days | monthly check-in; new categories only if they appear |

Spaced review intervals: **1, 3, 7, 16, 35 days**. A review is one sentence that contains the
category, shown in Learn, never injected into the user's text. Success advances the interval; failure
resets it to 1 and lowers mastery slightly.

The Insights panel shows, per category: rate, mastery bar, trend arrow, last review date, and the
number of opportunities this month. No streak counters: a streak measures app visits, not learning.

## 5. Tip effectiveness

Every tip records `shown`, and the next 10 opportunities for that category decide `helped`:

```
helped = mastery_after - mastery_before > 0.03
```

Tips that consistently fail are suppressed and re-written. Without this, "Learn" is decoration; with
it, the app can say which explanations actually work for this user.

## 6. Smart Mode without a feedback loop

Priors rank tones by recent use. Left alone, that becomes a self-fulfilling loop: the tone you used
gets recommended, so you use it again.

- prior weight is capped at **0.3**;
- **ε = 0.1** exploration: one in ten recommendations ignores priors;
- priors decay **2 % per day** toward uniform;
- a tone is not reinforced unless the user **accepts** the rewrite, not merely views it.

## 7. Privacy invariants

1. No sentence, phrase, or token sequence is ever written to disk.
2. Signatures are keyed and truncated; the key never leaves the OS keychain.
3. Both stores are encrypted at rest; losing the key loses history, not function.
4. The data directory is user-visible and deletable; deleting it returns the app to Cold.
5. There is no sync, no upload, no account. Habit data dies with the install.

## 8. Metrics the audit can check

| Metric | Definition | Target |
|---|---|---|
| Error rate | errors / opportunities per category | falling over 30 days |
| Mastery | Beta posterior | ≥ 0.8 for "maintaining" |
| Tip lift | Δmastery after a tip, next 10 opportunities | > 0 for ≥ 60 % of tips |
| Review retention | share of due reviews completed | ≥ 50 % |
| Recommendation acceptance | accepted / shown | 20–60 % (outside means bad ranking) |
| False-positive feedback | user rejects a fix | < 5 % |
| Storage | bytes on disk | ≤ 10 MB, aggregates ≤ 250 KB |

## 9. Failure modes and guards

| Failure | Guard |
|---|---|
| Counting errors without opportunities | both counters required; schema rejects nulls |
| Mastery inflated by avoidance | resolution needs 3 consecutive opportunities |
| History lost to eviction | daily aggregates are never evicted inside 365 days |
| Hash dictionary attack | keyed BLAKE3 with a device key |
| Prior lock-in | 0.3 cap, ε-exploration, decay |
| Tip theatre | `helped` measurement, suppression |
| Clock skew | monotonic guard; timestamps clamped forward only |
| Corrupt state | CRC + AEAD failure → cold state, no crash |
| Raw text leak | the 10k-correction privacy test greps the data directory |

## 10. Cold start

No priors, no mastery claims, no "your pattern" before 20 actions. The first screen says what will be
tracked and offers an opt-out that disables Learn entirely while leaving Fix and Vibe working. A
learning product that pretends to know you on day one is lying.
