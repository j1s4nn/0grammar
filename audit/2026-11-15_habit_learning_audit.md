# Audit — habit tracking and learning path

Date: 2026-11-15
Scope: how 0grammar records user habits and turns them into a learning path
Verdict: **54 / 100 as originally specified; 89 / 100 after the fixes in
`docs/HABIT_AND_LEARNING.md`.** The remaining 11 points are empirical and cannot be closed by design.

---

## 1. What the original design actually did

```
action → category classifier → events(cat, sig, count, resolved)
                              → daily(cat, day, n)
                              → habit_state: topic EMA, vibe EMA, error bitmask
Learn → top 5 counts + streak + "improving/stuck"
```

It could count. It could not tell the difference between a user who improved and a user who stopped
writing, and it stored a hash that could be reversed by guessing. Those are the two findings that
matter most.

## 2. Findings

| # | Severity | Finding | Impact | Status |
|---|---|---|---|---|
| H1 | **Critical** | No opportunity denominator. Only errors are counted. | A frequent construction looks like a bad habit; a rare one looks mastered. Every "top mistake" number is biased by writing volume and topic. | fixed in design v2 |
| H2 | **Critical** | Signature is plain BLAKE3 over `(category, corrected token, left bigram, right bigram)`. | The space is small enough to brute-force offline: a stolen database can be partially reversed into real word pairs. | fixed: keyed BLAKE3 |
| H3 | **High** | "Resolved" means absence over N texts. | Avoidance, topic change, or not using the app all read as mastery. | fixed: 3 consecutive error-free opportunities |
| H4 | **High** | Eviction deletes rows after 30 idle days, including history the Insights panel promises for a year. | The "one year of progress" claim was false the moment a user took a month off. | fixed: aggregates retained 365 days |
| H5 | **High** | Smart Mode priors rank tones by usage with no exploration and no cap on reinforcement. | Self-reinforcing loop: the tone you used is recommended, so you use it again, so it ranks higher. | fixed: 0.3 cap, ε=0.1, 2 %/day decay |
| H6 | **High** | No spaced review, no review state, no path. | The product measured learning but never scheduled it. "Learning path" was a dashboard. | fixed: 1/3/7/16/35-day schedule |
| H7 | **Medium** | Tips are shown but never evaluated. | No way to know whether an explanation helped; bad tips survive forever. | fixed: `shown`, `helped`, lift measurement |
| H8 | **Medium** | `habit_state.bin` is plaintext while the ledger is encrypted. | Topic and tone priors are behavioural data too; inconsistent protection. | fixed: both sealed |
| H9 | **Medium** | Mastery exists only as a 40-bit "ever happened" mask. | No strength, no trend, no per-category state; the hot file cannot drive the UI. | fixed: 40 × u8 mastery bytes |
| H10 | **Low** | Streaks are presented as progress. | Streaks measure app visits, not improvement, and encourage padding. | removed from Insights |
| H11 | **Low** | No cold-start rules. | The UI could claim "your pattern" after three corrections. | fixed: Cold until 20 actions |
| H12 | **Low** | Clock skew only skipped the sweep. | Backwards clock could resurrect expired state or stall reviews. | fixed: monotonic clamp |
| H13 | **Medium** | No transfer test. | Improvement measured only on the same signature; no evidence it generalises to new sentences. | open: P6 evaluation |
| H14 | **Medium** | No opt-out. | A user who wants grammar help but not behavioural profiling had no switch. | fixed: Learn can be disabled |
| H15 | **Low** | 10 MB cap was asserted without row math. | Cap was probably right, but unproven. | fixed: ~64 B/row, aggregates ≤ 250 KB |

## 3. What was already good

- No raw sentences anywhere, by design.
- Two stores split by access pattern: 108-byte hot state, database for evidence.
- Deterministic eviction, no heuristics that change between runs.
- Local-only, no sync, no account — the strongest possible privacy position for a habit feature.
- The 10 MB cap is real: ~160k rows is far beyond normal use, so it protects against degenerate cases
  rather than punishing real users.

## 4. The corrected model in one page

```
Fix → detect category + opportunity → increment both counters
    → mastery posterior (45-day half-life) → hot byte + daily aggregate
    → if mastery < 0.8 and ≥ 3 errors / 30 d → schedule review (1,3,7,16,35 d)
    → tip shown → next 10 opportunities decide helped
    → Insights: rate, mastery, trend, next review
```

Learning path states: **Cold → Diagnosing → Practicing → Maintaining**, driven by data, never by
streaks. Details in `docs/HABIT_AND_LEARNING.md`.

## 5. What a user actually experiences

| Moment | Before | After |
|---|---|---|
| First day | "Top mistake: articles (3)" | no claims; one generic tip |
| Week 1 | counts only | "Your pattern: articles — 41 opportunities, 9 wrong" |
| Week 3 | "improving" badge with no basis | mastery bar, next review in 3 days |
| Month off | history silently deleted | daily aggregates preserved; path resumes |
| False fix | no feedback channel | rejection captured as false-positive rate |

## 6. Remaining risk after the fixes

1. **Opportunity detection is the hard part.** Counting "an article could go here" requires an
   opportunity head in the model; if it is noisy, every rate inherits the noise. This is measurable
   in P6 and is the one fix that could still fail.
2. **Transfer is unproven.** Mastery can rise on stored signatures without generalising to new
   sentences. The P6 held-out evaluation is the only real answer.
3. **Small samples.** Under ~30 opportunities a rate is noise; the UI must show "not enough data"
   rather than a confident percentage.
4. **Key loss.** Encrypted history dies with the keychain entry. That is the correct trade, but it
   must be stated in the UI, not discovered.

## 7. Required test suite (P5)

| Test | Assertion |
|---|---|
| Opportunity accounting | 10 opportunities, 3 errors → rate 0.3 exactly |
| Decay | 45-day half-life within ±2 % |
| Resolution | 2 clean opportunities do not resolve; 3 do |
| Review schedule | intervals advance 1→3→7→16→35 and reset on failure |
| Keyed signature | same input + different key → different sig; no plaintext recoverable |
| Eviction | raw events capped; daily aggregates survive 365 days |
| Prior cap | recommendation score never exceeds 0.3 prior weight |
| Exploration | ≥ 8 % of 1,000 recommendations ignore priors |
| Tip lift | a tip with negative lift is suppressed after 20 samples |
| Privacy | 10,000 corrections leave zero sentence fragments on disk |
| Corruption | truncated file → cold state, no crash |
| Opt-out | Learn disabled → no writes, Fix and Vibe unaffected |

## 8. Verdict

The original habit design was a **counter with good privacy intentions**, not a learning system. It
would have produced confident numbers that were wrong in predictable ways, and a "year of history"
that evaporated after a holiday.

With the v2 design it becomes a real loop: opportunity-aware rates, decayed mastery, spaced review,
measured tips, and an explicit path from Cold to Maintaining. The remaining work is empirical —
opportunity detection and transfer — and that belongs in P6, not in more documentation.
