# Memory formats (v2)

Superseded design: the first version counted errors without opportunities and stored an unkeyed hash.
Both are corrected here. Rationale and the full learning model live in
`docs/HABIT_AND_LEARNING.md`; the audit that forced the change is
`audit/2026-11-15_habit_learning_audit.md`.

| File | Size | Written | Read |
|---|---|---|---|
| `habit_state.bin` | 153 bytes (max 512) | after each accepted action, debounced 5 s | every action |
| `mistakes.db` | ≤ 10 MB | batched per action | Insights, reviews |
| `cache/*.bin` | TTL-swept | encoder snapshots | rare |

Both files are sealed with AES-256-GCM using a key in the OS keychain (DPAPI, macOS Keychain,
Android Keystore, iOS Keychain). Losing the key loses history, not functionality.

## 1. Conventions

Little-endian. `f32` is IEEE-754. Timestamps are `u64` Unix seconds, clamped monotonic: a backwards
clock never rewinds state. Every structure carries a version and a checksum; a checksum failure means
**discard**, never repair by guessing.

## 2. `habit_state.bin`

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | magic `0x3047524D` |
| 4 | 1 | version `2` |
| 5 | 1 | flags: bit0 emoji, bit1 smart mode, bits2–3 full form, bit4 learn enabled |
| 6 | 2 | reserved, zero |
| 8 | 8 | created_at |
| 16 | 8 | updated_at |
| 24 | 48 | topic EMA × 12 (`f32`, normalised) |
| 72 | 24 | vibe EMA × 6 (`f32`, normalised) |
| 96 | 8 | error bitmask (bit *i* = category *i* ever seen) |
| 104 | 40 | mastery × 40 (`u8`, 0–255) |
| 144 | 5 | review-due bitmap (40 bits) |
| 149 | 4 | CRC32 (IEEE 802.3, poly `0xEDB88320`) |

149 + 4 = 153 bytes. The mastery bytes let the UI draw the path without opening the database.

EMA update: `ema = 0.8·ema + 0.2·onehot`, renormalised; priors decay 2 %/day toward uniform. Cold
start is a valid zeroed state.

## 3. `mistakes.db`

```sql
PRAGMA journal_mode = OFF;
PRAGMA synchronous = NORMAL;
PRAGMA page_size = 4096;
PRAGMA user_version = 2;

CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE events(
  id            INTEGER PRIMARY KEY,
  cat_id        INTEGER NOT NULL,
  subcat        INTEGER NOT NULL,
  sig           BLOB NOT NULL CHECK(length(sig) = 8),
  first_seen    INTEGER NOT NULL,
  last_seen     INTEGER NOT NULL,
  opportunities INTEGER NOT NULL DEFAULT 0,
  errors        INTEGER NOT NULL DEFAULT 0,
  streak_ok     INTEGER NOT NULL DEFAULT 0,
  resolved      INTEGER NOT NULL DEFAULT 0,
  UNIQUE(cat_id, subcat, sig)
);

CREATE TABLE daily(
  cat_id        INTEGER NOT NULL,
  day           INTEGER NOT NULL,
  opportunities INTEGER NOT NULL,
  errors        INTEGER NOT NULL,
  PRIMARY KEY(cat_id, day)
) WITHOUT ROWID;

CREATE TABLE tips(
  cat_id     INTEGER PRIMARY KEY,
  text       TEXT NOT NULL,
  updated_at INTEGER NOT NULL,
  shown      INTEGER NOT NULL DEFAULT 0,
  helped     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE reviews(
  cat_id       INTEGER PRIMARY KEY,
  due_at       INTEGER NOT NULL,
  interval_idx INTEGER NOT NULL,
  last_result  INTEGER NOT NULL
);

CREATE TABLE bloom(
  id   INTEGER PRIMARY KEY CHECK(id = 0),
  bits BLOB NOT NULL CHECK(length(bits) = 2048)
);
```

`sig` = first 8 bytes of **keyed** BLAKE3 over `(category, corrected_token, left_bigram,
right_bigram)`, keyed with the device key. Unkeyed hashing of this small space is brute-forceable.

## 4. Mastery

```
mastery = 1 - (1 + errors_decayed) / (2 + opportunities_decayed)
```

45-day half-life. Resolution requires **three consecutive error-free opportunities**, not absence.
Reviews are scheduled at 1, 3, 7, 16, 35 days when mastery < 0.8 and the category has ≥ 3 errors in
30 days.

## 5. Retention and eviction

1. Daily aggregates are **never** deleted inside 365 days (they are ~175 KB total).
2. Raw `events` rows idle > 30 days **and** resolved are deleted first.
3. If the file still exceeds 10 MB, delete `events` rows ascending by `count·e^(−age/180d)`.
4. `VACUUM`; budget < 20 ms; runs at launch and every 6 h.

The old policy deleted the year of history it promised. This one never does.

## 6. TTL sweep

`cache/*.bin` older than 259,200 s (72 h) is deleted at launch and every 6 h. Clock skew: if the
clock moves backwards more than 24 h, the sweep is skipped for the session and logged.

## 7. Manual Refresh

1. delete `cache/*`;
2. rewrite `habit_state.bin` cold;
3. reset in-memory priors;
4. ledger untouched without a second confirmation;
5. with confirmation: archive to `mistakes.db.bak.<ts>`, create a fresh schema, clear the Bloom.

The dialog states exactly which of these will happen.

## 8. Privacy invariants

1. No sentence, phrase, or token sequence is ever written.
2. Signatures are keyed and truncated; the key never leaves the keychain.
3. Both stores are sealed; user can delete the data folder.
4. Learn can be disabled: no writes at all, Fix and Vibe keep working.
5. A 10,000-correction test greps the data directory for input fragments and must find zero.
