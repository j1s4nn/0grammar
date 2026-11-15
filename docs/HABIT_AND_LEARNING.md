# Mistake tracking

Simple on purpose. Every fix counts what was wrong, the card shows the recent, the most frequent and
the total, and the total opens the full list. No mastery curves, no spaced repetition, no rates.

## 1. What counts

A **mistake** is a token the fix changed, classified into one category:

| Group | Examples |
|---|---|
| Capitalisation | sentence start, proper noun |
| Punctuation | missing comma, wrong apostrophe |
| Spelling | `recieve`, `definately` |
| Agreement | subject–verb, pronoun |
| Article | missing or wrong `a/an/the` |
| Preposition | wrong or missing |
| Tense | wrong verb form for time |
| Word form (POS) | noun used as verb, adjective form |
| Word order | misplaced modifier, inversion |
| Other | the remaining taxonomy entries |

Each corrected token increments its category once. A sentence with three article errors adds three —
the count reflects the work done, not the number of sentences.

## 2. What is stored

```sql
CREATE TABLE counts(
  cat_id     INTEGER PRIMARY KEY,
  n          INTEGER NOT NULL,
  first_seen INTEGER NOT NULL,
  last_seen  INTEGER NOT NULL
);

CREATE TABLE recent(
  id     INTEGER PRIMARY KEY AUTOINCREMENT,
  cat_id INTEGER NOT NULL,
  at     INTEGER NOT NULL
);
```

- `counts` holds one row per category: how many times, first seen, last seen.
- `recent` holds the last **100** mistakes for the "Recent" tab; older rows are deleted.
- `total` = `SUM(counts.n)`.
- **No text, no context, no hash.** A row says "articles, 41, last seen Tuesday". Nothing else.

The file stays in the low kilobytes. There is no bloom filter, no signature, no per-event context,
because none of it is needed to answer "what do I get wrong, and how often".

## 3. Where it appears

**In the card**, directly under the diff:

```
This fix: 2 mistakes
Most often: Articles (41)
Total: 128 mistakes   ›
```

**Clicking the total** opens the Mistakes section:

```
Mistakes                                   128 total
[ Top ] [ Recent ] [ All ]

Articles            41   last: today
Tense               22   last: yesterday
Prepositions        18   last: 3 days ago
Capitalisation      15   last: today
Spelling            12   last: 1 week ago
...
```

- **Top** sorts by count, descending.
- **Recent** lists the last 100 in order, newest first.
- **All** is the alphabetical list.
- Each row can be tapped to show one example of the correction type (a generic example, not the
  user's sentence), so the list teaches something.

## 4. Lifecycle

- Counts accumulate from the first fix. No cold-start rules, no thresholds, no "your pattern" claims.
- Counts persist until the user resets them. `Refresh` clears cache and tone priors; the mistake
  counts are cleared only with an explicit second confirmation.
- If the database is corrupt or missing, it is recreated empty. No crash, no loss of the writing
  features.

## 5. Privacy

The database contains category names, numbers and timestamps. There is no sentence, no word, no
context hash, and no way to reconstruct what the user wrote. Deleting the data folder resets
everything to zero.

This is why tracking can stay simple: the moment you store context, you need keyed hashes, retention
rules, and a privacy story. Storing a count needs none of that.

## 6. What was removed and why

| Removed | Reason |
|---|---|
| Opportunity denominators | only counts are displayed; there is no rate, so no denominator is claimed |
| Mastery and decay | a number the user did not ask for, and one that invited wrong "improving" claims |
| Spaced review | a scheduling system, not a mistake counter |
| Tip lift | measuring explanations is a separate research project |
| Streaks | engagement, not learning |
| Bloom filter and context hashes | unnecessary once context is not stored |

If any of it returns later, it returns as a separate feature with its own gate, not as hidden
complexity inside a counter.
