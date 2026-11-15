# Memory formats

Two stores with different jobs. The hot file must be readable in microseconds and fits in one
page; the ledger is a database and is capped.

| File | Size | Written | Read |
|---|---|---|---|
| `habit_state.bin` | 108 bytes (max 512 by contract) | after every accepted action, debounced 5 s | on every action |
| `mistakes.db` | ≤10 MB | batched per card action | Insights panel, LEARN cache |
| `cache/*.bin` | unbounded, TTL-swept | encoder snapshots, temp buffers | rare |

## 1. Conventions

All integers little-endian. Floats IEEE-754 binary32. Timestamps are `u64` Unix seconds (UTC).
Strings are UTF-8. Every structure carries a version and a checksum; a checksum failure means
**discard**, never "repair by guessing".

## 2. `habit_state.bin`

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 4 | `magic` | `0x3047524D` little-endian (`"MRG0"` on disk) |
| 4 | 1 | `version` | currently `1` |
| 5 | 1 | `flags` | bit0 emoji on, bit1 smart mode, bits2–3 full form (0 off, 1 smart, 2 always) |
| 6 | 2 | `reserved` | must be zero |
| 8 | 8 | `created_at` | `u64` |
| 16 | 8 | `updated_at` | `u64` |
| 24 | 48 | `topic_ema[12]` | `f32`, sum normalised to 1.0 |
| 72 | 24 | `vibe_ema[6]` | `f32`, sum normalised to 1.0 |
| 96 | 8 | `mistake_bitmask` | bit *i* set = category *i* has occurred |
| 104 | 4 | `crc32` | IEEE 802.3, poly `0xEDB88320`, over bytes 0..103 |

Total 108 bytes. Contract maximum 512, so five future fields fit without a version bump.

EMA update: `ema = 0.8 · ema + 0.2 · onehot`, then renormalise; cold start uniform. A zeroed file
(all bytes zero after the header) is a valid cold state.

Migration: unknown `version` → move to `habit_state.bin.v<N>.bak`, create a cold file, log once.
Never attempt to interpret a newer file with older code.

Crash safety: write `habit_state.bin.tmp`, `fsync`, atomic rename over the target. A torn write
therefore leaves the previous valid file.

## 3. `mistakes.db` (SQLite, `rusqlite` bundled)

```sql
PRAGMA journal_mode = OFF;      -- single writer, batch transactions
PRAGMA synchronous = NORMAL;
PRAGMA page_size = 4096;
PRAGMA user_version = 1;

CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE events(
  id         INTEGER PRIMARY KEY,
  cat_id     INTEGER NOT NULL,          -- 0..39 taxonomy category
  subcat     INTEGER NOT NULL,
  sig        BLOB NOT NULL CHECK(length(sig) = 8),
  first_seen INTEGER NOT NULL,
  last_seen  INTEGER NOT NULL,
  count      INTEGER NOT NULL DEFAULT 1,
  resolved   INTEGER NOT NULL DEFAULT 0,
  streak     INTEGER NOT NULL DEFAULT 0,
  UNIQUE(cat_id, subcat, sig)
);

CREATE TABLE daily(
  cat_id INTEGER NOT NULL,
  day    INTEGER NOT NULL,              -- Unix day number
  n      INTEGER NOT NULL,
  PRIMARY KEY(cat_id, day)
) WITHOUT ROWID;

CREATE TABLE tips(
  cat_id     INTEGER PRIMARY KEY,
  text       TEXT NOT NULL,
  updated_at INTEGER NOT NULL
);

CREATE TABLE bloom(
  id   INTEGER PRIMARY KEY CHECK(id = 0),
  bits BLOB NOT NULL CHECK(length(bits) = 2048)
);
```

`sig` = first 8 bytes of BLAKE3 over `(category, corrected_token, left_bigram, right_bigram)`.
It deduplicates repeats and is not reversible. **No raw sentence, no token sequence, no context
window is ever stored.**

## 4. Retention

Events live 365 days (`last_seen` based), which is what the Insights panel promises. A dated sweep
keeps the year window honest even if the app is used sporadically.

## 5. Eviction (deterministic, in this order)

1. Delete rows with `last_seen < now − 30 days` **and** `resolved / count ≥ 0.8` (you stopped making
   that mistake).
2. Roll survivors older than 90 days into category-level daily aggregates (counts only).
3. If the file exceeds 10 MB, delete rows ascending by `score = count · e^(−age/180d)` until the
   projected size is ≤ 9 MB (headroom prevents thrash).
4. `VACUUM`, then checkpoint. Budget: < 20 ms; runs at launch and every 6 h (21,600 s).

## 6. TTL sweep

`cache/*.bin` and temp buffers carry `last_updated`. Anything older than **259,200 s (72 h)** is
deleted at launch and every 6 h. Sweep is skipped if the previous sweep ran < 5 minutes ago, to avoid
loop churn.

Clock skew: if `now` moves backwards by more than 24 h, the sweep is skipped for that session and a
log entry is written; expiry never resurrects data by accident.

## 7. Manual Refresh

Exact semantics, all atomic from the UI's point of view:

1. delete every file in `cache/`;
2. rewrite `habit_state.bin` as a cold file with fresh timestamps;
3. in-memory priors reset to uniform;
4. the ledger is **not** touched without a second confirmation;
5. with confirmation: `mistakes.db` → `mistakes.db.bak.<ts>`, fresh schema created, Bloom cleared.

The confirmation dialog states exactly which of these will happen. No silent data loss.

## 8. Size accounting

A ledger row costs roughly 64 bytes plus index overhead. 10 MB therefore holds ~120k distinct
signatures, orders of magnitude more than a normal user accumulates. The cap exists for hostile or
degenerate cases, not for ordinary use.

## 9. Privacy invariant

There is a unit test that runs 10,000 synthetic corrections, then greps the entire data directory for
any input sentence fragment. Zero matches is a hard gate in P5.
