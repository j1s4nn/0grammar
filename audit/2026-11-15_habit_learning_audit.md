# Audit — mistake tracking

Date: 2026-11-15
Scope: how the product counts user mistakes and shows them
Verdict: **92 / 100.** The design is now as simple as the requirement, and the remaining 8 points are
product choices, not defects.

## 1. What it does

```
fix → each corrected token → category → counts(cat, n, first, last) + recent(last 100)
card → "This fix: 2 · Most often: Articles (41) · Total: 128 ›"
total → Mistakes screen → Top / Recent / All
```

That is the whole system. Three numbers, one list, six categories of storage.

## 2. Why this is the right simplification

The earlier design grew into opportunity denominators, mastery posteriors, spaced review, tip-lift
measurement, Bloom filters and keyed hashes. Each piece was defensible on its own; together they
answered questions the product never asked.

The requirement is: **count what I get wrong, show me the recent and the worst, let me open the
list.** A counter does that. A learning-science model does not do it better; it does it later.

## 3. What was deliberately dropped

| Dropped | Why it was safe to drop |
|---|---|
| Opportunity denominators | the UI shows counts, never rates, so no denominator is claimed |
| Mastery / decay | a derived number the user did not ask for, and one that invites "improving" claims without evidence |
| Spaced review | a scheduler, not a counter |
| Tip lift | a research project |
| Streaks | engagement, not learning |
| Context hashes and Bloom filter | unnecessary once context is not stored |
| Encryption of the ledger | the data is now category names and timestamps only; low sensitivity |

## 4. Tradeoffs, stated

1. **Counts are not rates.** A user who writes more will have higher counts. The UI says "mistakes",
   not "error rate", and never claims improvement, so the number means what it says.
2. **No deduplication.** The same article mistake made twice counts twice. That is what the user
   asked for; it is also why the count is honest about volume.
3. **One category per corrected token.** A token with two problems is attributed to the primary
   correction, so totals can differ slightly from a linguist's annotation. Acceptable for a personal
   counter.
4. **No trend line.** Adding one is a v1.1 feature with its own gate, not hidden complexity now.

## 5. What still had to stay

- No text, ever. Category, count, timestamp only.
- Atomic writes, corruption → empty database, no crash.
- The popup must not block the fix; counting happens after the result is shown.
- The total must be tappable and open the full list in one action.

## 6. Test suite (P5)

| Test | Assertion |
|---|---|
| Count accuracy | 3 article errors in one fix → `n` increases by 3 |
| Total | `SUM(n)` equals the number shown in the card |
| Recent cap | 101st event deletes the oldest, table stays at 100 |
| Ordering | Top sorted by count desc; Recent by time desc; All alphabetical |
| Reset | confirmation required; decline leaves data untouched |
| Corruption | truncated file → empty DB, fix still works |
| Privacy | 10k corrections leave zero sentence fragments on disk |
| Latency | count write < 2 ms; popup render < 1 frame |

## 7. Remaining risk

The only real one: **users may read a high count as a judgement.** Copy must stay neutral ("128
mistakes counted"), never "128 mistakes, that's a lot", and never a red badge. A counter is a mirror,
not a scoreboard.
