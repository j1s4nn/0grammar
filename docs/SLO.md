# Service level objectives and measurement method

Every number here is labelled **measured**, **modeled**, or **assumed**. A modeled number is a
commitment to measure, not a result. Publishing the label prevents the earlier mistake of quoting
extrapolations as facts.

## 1. Hardware matrix

| ID | Device | Class |
|---|---|---|
| H1 | Windows 11, Intel i5-1135G7, 16 GB, 4c/8t, AVX-512 VNNI | mainstream laptop |
| H2 | Windows 11, AMD Ryzen 5 5600U, 16 GB | mainstream laptop |
| H3 | macOS, Apple M1, 8 GB | Apple laptop |
| H4 | Ubuntu 22.04, Intel i7-11800H, 8c/16t | performance laptop |
| H5 | Android, Snapdragon 8 Gen 2 class | flagship phone |
| H6 | iOS, iPhone 13 | phone |
| H7 | Android, mid-range (Helio G99 class) | budget phone |

## 2. Measurement method

- Bench harness in Rust (`cargo bench`), 50 warm-up iterations, then 300 measured iterations.
- Report **median, p95, p99** and standard deviation; never a single run.
- Threads pinned to the documented configuration; AC power; no thermal throttling in the window.
- Inputs sampled from the real distribution, not synthetic uniform text.
- Each result is written to `audit/metrics/<phase>.json` with a machine fingerprint, so a number can
  always be traced to a device and a build.
- **Contention run:** the same suite again with 80 % CPU and 80 % RAM occupied by a background load.
  p95 must stay within 2× the quiet baseline; anything worse is a regression, because the product
  claims to stay fast with other apps open.
- **Soak run:** 8 hours of periodic actions; RSS growth ≤ 5 %, no latency creep > 5 %.
- CI fails a PR when p95 regresses more than 10 % or RSS more than 5 % against the stored baseline.

## 3. Cost model

Encoder FLOPs ≈ `2 × P_nonemb × S`, with `P_nonemb = 41.6 M` (50.0 M total minus the 8.4 M tied
embedding). Effective int8 throughput assumed at **240 GOPS** on H1/H4-class CPUs and **60 GOPS** on
H5/H6. Both assumptions are replaced by measurements in P4.

| Workload | FLOPs | H1 estimate | Phone estimate |
|---|---|---|---|
| S = 32 | 2.7 GFLOP | 11 ms | 45 ms |
| S = 64 | 5.3 GFLOP | 22 ms | 89 ms |
| S = 160 | 13.3 GFLOP | 55 ms | 222 ms |
| 1,000 words (1,300 tok) | 108 GFLOP | 450 ms | 1.8 s |

## 4. Targets

Labelled **modeled** until P4 measures them; P4 rewrites this table with measured values.

| Action | Condition | Desktop p50 / p95 | Mobile p50 |
|---|---|---|---|
| Trigger appears | after selection release | p95 ≤ 30 ms | n/a (OS entry point) |
| FIX | S ≤ 32 | 15 / 25 ms | 45 ms |
| FIX | S = 64 | 25 / 40 ms | 90 ms |
| FIX | S = 160 | 60 / 90 ms | 250 ms |
| FIX | 1,000 words, streaming | 600 / 900 ms | 2,500 ms |
| VIBE | ≤120 words (≤64 generated) | 350 / 600 ms | 900 ms |
| VIBE | 121–200 words, span-edit only | 700 / 1,100 ms | 1,800 ms |
| VIBE Gen Z | same path as VIBE | 350 / 600 ms | 900 ms |
| TONE selection | 20-vector context ranking, no extra decode | 0.1 ms added | 0.2 ms added |
| Creator row | exact handle match over a 6-entry JSON | < 1 ms | < 1 ms |
| Muslim reader: open surah | memory-mapped pack, no inference | < 30 ms | < 80 ms |
| Muslim reader: full-text search | local index over 6,236 verses | < 50 ms | < 120 ms |
| PHRASE | reuses the FIX encoder pass | 30 / 60 ms | 100 ms |
| TENSE | re-render of a shown fix | 60 / 100 ms | 150 ms |
| LEARN | ≤16 generated tokens | 120 / 200 ms | 300 ms |
| LEARN slang line | one lexicon lookup + one short line | 40 / 80 ms | 120 ms |
| Cold start | process start → ready | ≤ 700 ms | ≤ 1,200 ms |
| Idle CPU | nothing selected | ≤ 0.1 % average, zero polling wakeups | ≤ 0.3 % |

The 64-token FIX target is 25 ms, not 10 ms. The earlier 10 ms figure implied ~580 GFLOPS effective,
which no mainstream laptop sustains at batch 1. The product promise "feels instant" is met at
25 ms; the document no longer claims physics it cannot deliver.

### 4.1 Worst case, stated plainly

Averages hide the cases users complain about. These are the p99 numbers and the hard ceilings the
UI enforces; when a ceiling is hit the action is cancelled with a message, never left spinning.

| Case | Desktop p99 | Flagship phone p99 | Budget phone p99 | Hard ceiling |
|---|---|---|---|---|
| FIX, ≤64 tokens | 55 ms | 200 ms | 380 ms | 1 s |
| FIX, 160 tokens | 120 ms | 450 ms | 800 ms | 2 s |
| FIX, 600 words | 800 ms | 2.8 s | 5.2 s | 6 s |
| FIX, 1,000 words (opt-in on mobile) | 1.2 s | 4.5 s | 7.5 s | 8 s |
| VIBE, ≤120 words | 800 ms | 1.8 s | 3.6 s | 5 s |
| VIBE, 121–200 words | 1.4 s | 3.2 s | 6 s | 8 s |
| PHRASE | 90 ms | 250 ms | 450 ms | 1 s |
| TENSE | 150 ms | 300 ms | 550 ms | 1 s |
| LEARN | 300 ms | 600 ms | 1.1 s | 2 s |

Read the first row as the product promise: **instant** means ≤64 tokens, ≤55 ms at p99 on desktop
and ≤200 ms on a flagship phone. Everything larger is progressive and explicitly a "short wait",
not instant. Mobile soft-caps FIX at 600 words; 1,000 words requires an explicit opt-in.

## 5. Memory

| Scope | Target | How measured |
|---|---|---|
| Core RSS, desktop | ≤ 90 MB | OS working set after 100 actions |
| Total app RSS, desktop | measured, published | includes WebView2 (50–70 MB) |
| Core RSS, Android | ≤ 110 MB | `dumpsys meminfo` |
| iOS Share Extension | ≤ 110 MB | Xcode memory gauge; extension limit is ~120 MB |
| Idle RSS | ≤ 60 MB | model mmap not resident |

The `<120 MB` product requirement is interpreted as: **core ≤ 90 MB**, total desktop footprint
measured and published, lean mode available. This interpretation is recorded in the decision log
because it is a deliberate narrowing, not a silent one. If total ≤ 120 MB is mandatory, the fallback
is a native shell instead of a WebView, decided before P6.

## 6. Statistical quality gates

Zero observed failures does not prove zero risk. Gates therefore use confidence bounds on a fixed
sample size.

| Gate | Sample | Rule | Interpretation |
|---|---|---|---|
| Harmful edits | 5,000 sentences | ≤ 3 failures, and 95 % CI upper bound ≤ 0.2 % | ≤ 0.2 % with evidence; engineering target ≤ 0.1 % |
| Critical semantic edits | 5,000 sentences | 0 failures (95 % CI ≤ 0.06 %) | published as a bound, not "zero" |
| Protected spans | 5,000 spans | 0 mutations | hard |
| Spelling precision | 5,000 typos | ≥ 0.98 point estimate, CI lower bound ≥ 0.97 | hard |
| Full-form precision | 2,000 cases | ≥ 0.97 | hard |
| VIBE entailment | 1,200 samples (200/vibe) | ≥ 0.97 both directions | hard |
| Emoji precision | 1,000 outputs | ≥ 0.90 | hard |
| LEARN length | 1,000 tips | ≥ 99.5 % ≤ 15 words | hard |
| Tense verb accuracy | 2,000 sentences | ≥ 0.97; non-verb identity ≥ 0.995 | hard |

## 7. What is not promised

Battery life, thermal behaviour under sustained load, and GPU-provider latency are out of scope for
v1 targets. GPU is an optimisation, never a requirement: every SLO must pass on CPU alone.
