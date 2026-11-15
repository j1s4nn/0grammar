# ADR 0002 — Two stores: binary hot state plus SQLite ledger

Date: 2026-11-15
Status: accepted

## Context

The product needs (a) sub-millisecond access to tone/topic priors on every action, and (b) a year of
mistake history with counts, trends, and a 10 MB cap. One structure cannot serve both without
compromise.

## Decision

- `habit_state.bin`: fixed 108-byte little-endian record, CRC32, atomic rewrite. Read into memory at
  startup; never queried on the hot path.
- `mistakes.db`: SQLite through bundled `rusqlite`, WAL off, batched transactions, schema version in
  `user_version`, 10 MB cap with deterministic eviction.

## Consequences

- The hot path touches memory only, so the fusion stays under 0.1 ms.
- The ledger gets real queries, migrations, and crash safety without hand-rolling a B-tree.
- Two formats to version, two failure modes to test; both are covered in P5.
- SQLite adds ~1–2 MB RSS, which is accounted for in the memory budget.
