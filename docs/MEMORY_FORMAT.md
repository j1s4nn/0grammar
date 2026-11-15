# Memory formats

Two stores, both deliberately small. The habit file holds tone priors; the database counts mistakes.
Neither contains text.

| File | Size | Written | Read |
|---|---|---|---|
| `habit_state.bin` | 108 bytes | after each accepted action, debounced 5 s | every action |
| `mistakes.db` | a few KB, capped at 1 MB | batched per action | card popup, Mistakes screen |
| `cache/*.bin` | TTL-swept | encoder snapshots | rare |

## 1. Conventions

Little-endian. `f32` is IEEE-754. Timestamps are `u64` Unix seconds. Every structure carries a
version and a checksum; a checksum failure means discard, never repair by guessing.

## 2. `habit_state.bin`

| Offset | Size | Field |
|---|---|---|
| 0 | 4 | magic `0x3047524D` |
| 4 | 1 | version `1` |
| 5 | 1 | flags: bit0 emoji, bit1 smart mode, bits2–3 full form |
| 6 | 2 | reserved, zero |
| 8 | 8 | created_at |
| 16 | 8 | updated_at |
| 24 | 48 | topic EMA × 12 (`f32`, normalised) |
| 72 | 24 | vibe EMA × 6 (`f32`, normalised) |
| 96 | 8 | mistake bitmask (bit *i* = category *i* ever seen) |
| 104 | 4 | CRC32 (IEEE 802.3, poly `0xEDB88320`) |

108 bytes. EMA update: `ema = 0.8·ema + 0.2·onehot`, renormalised; priors decay 2 %/day toward
uniform. Cold start is a zeroed file.

## 3. `mistakes.db`

```sql
PRAGMA journal_mode = OFF;
PRAGMA synchronous = NORMAL;
PRAGMA page_size = 4096;
PRAGMA user_version = 1;

CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE counts(
  cat_id     INTEGER PRIMARY KEY,
  n          INTEGER NOT NULL DEFAULT 0,
  first_seen INTEGER NOT NULL,
  last_seen  INTEGER NOT NULL
);

CREATE TABLE recent(
  id     INTEGER PRIMARY KEY AUTOINCREMENT,
  cat_id INTEGER NOT NULL,
  at     INTEGER NOT NULL
);
```

- One row per category; `recent` is capped at 100 rows.
- `total = SUM(counts.n)`.
- **No text, no context, no hash, no per-event category sequences.**
- The file stays in the low kilobytes; a 1 MB cap is a safety net, not a design target.

## 4. Updates

One transaction per accepted fix:

```sql
INSERT INTO counts(cat_id, n, first_seen, last_seen) VALUES (?, 1, ?, ?)
ON CONFLICT(cat_id) DO UPDATE SET n = n + 1, last_seen = excluded.last_seen;

INSERT INTO recent(cat_id, at) VALUES (?, ?);
DELETE FROM recent WHERE id <= (SELECT MAX(id) - 100 FROM recent);
```

Budget: < 2 ms.

## 5. Retention and reset

- Counts persist until reset; they are a few kilobytes, so there is nothing to evict.
- `recent` keeps the last 100 rows.
- `Refresh` clears the cache and zeroes the tone priors. Mistake counts are cleared only with a
  second, explicit confirmation, and the dialog says so.
- Corrupt or missing database → recreated empty, no crash.

## 6. TTL sweep

`cache/*.bin` older than 259,200 s (72 h) is deleted at launch and every 6 h. Clock skew: if the
clock moves backwards more than 24 h, the sweep is skipped for the session and logged.

## 7. Privacy invariant

The database contains category names, counts and timestamps. A 10,000-correction test greps the data
directory for input fragments and must find zero, because no fragment is ever written.

Deleting the data folder returns the app to a clean state.
