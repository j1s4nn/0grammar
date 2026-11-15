# Requirements — traceability matrix

Every requirement that has ever been stated for 0grammar, mapped to a specification section,
an implementation artifact, and a test or gate. **A requirement without a test is a defect.**

Status values: `DONE` · `SPEC` (specified, not built) · `DEFERRED` (explicitly out of scope).

| ID | Requirement | Source | Spec | Artifact | Test / gate | Status |
|---|---|---|---|---|---|---|
| R-001 | Fix spelling with high precision | Pillar 1 | `ARCH.md` §3.1 | `engine/fix` spell head + SymSpell solver | 5k typo benchmark, precision ≥ 0.98 | SPEC |
| R-002 | Fix grammar: agreement, articles, prepositions, tense, punctuation | Pillar 1 | `ARCH.md` §3 | `engine/fix` edit tagger | CoNLL-2014 M2 + BEA-dev reported | SPEC |
| R-003 | Preserve original wording; zero paraphrasing in FIX | Pillar 1 | `ARCH.md` §3.4 | closed candidate sets + abstain | 100 % token-origin check on 5k outputs | SPEC |
| R-004 | FIX must be fast enough to feel instant | Pillar 1 | `SLO.md` §4 | 1 encoder pass, no autoregression | p50 ≤ 25 ms @ 64 tok, reference laptop | SPEC |
| R-005 | Expand abbreviations / full forms, register-aware | User, 2026-11-15 | `ARCH.md` §3.2 | full-form table (300) + tri-state toggle | precision ≥ 0.97; zero expansions in protected spans | SPEC |
| R-006 | Detect and protect names, brands, places | User, 2026-11-15 | `ARCH.md` §3.3 | gazetteer + heuristics + personal Bloom | 0 protected-span mutations on 500 texts | SPEC |
| R-007 | Protect URLs, emails, handles, code, numbers | Pillar 1 | `ARCH.md` §3 | span masker | byte-identity test | SPEC |
| R-008 | 1,000-word limit per fix, sentence-aligned windows | User, 2026-11-15 | `ARCH.md` §3.6 | window packer | 1,000-word test: no mid-sentence cut | SPEC |
| R-009 | Seven vibes: Professional, Elegant, Emotional, Funny, Energetic, Casual, Gen Z | Pillar 2 | `ARCH.md` §4 | `<VIBE:*>` control tokens | per-vibe eval, 200 samples each | SPEC |
| R-010 | Vibe preserves core meaning and context | Pillar 2 | `ARCH.md` §4 | span edits + invariance + entailment head | NLI ≥ 0.97 both directions; invariance 100 % | SPEC |
| R-011 | Brief on-device deliberation, disclosed in the app | User, 2026-11-15 | `ARCH.md` §4.2 | `<THINK:i>` latent steps, ≤4, ≤12 ms | thinking chip shown; hard cap asserted in test | SPEC |
| R-012 | Never an always-generating machine | User, 2026-11-15 | `PLAN.md` §1 | selection-only trigger | idle CPU ≤ 0.1 %, zero inference when nothing selected | SPEC |
| R-013 | 120 emoji as single tokens | Pillar 3 | `ONNX_CONTRACT.md` §1.3 | canonicalisation table + ids 32..151 | round-trip 100 % incl. VS16/ZWJ/skin tone | SPEC |
| R-014 | 1–2 contextual emoji in vibe output | Pillar 3 | `ARCH.md` §4.3 | emoji slot head | precision ≥ 0.90 | SPEC |
| R-015 | Emoji on/off toggle | Pillar 3 | `UI_SPEC.md` §3 | card toggle | toggle removes all emoji, test | SPEC |
| R-016 | ~45–55 M parameters, INT8 ONNX 45–55 MB | Pillar 4 | `ARCH.md` §2 | 50.0 M model | param test 49–51 M; artifact size check | SPEC |
| R-017 | < 120 MB RAM | Pillar 4 | `SLO.md` §5 | arena caps, mmap | core ≤ 90 MB; total measured and published | SPEC |
| R-018 | GPU when available, CPU fallback | Pillar 4 | `ARCH.md` §6 | EP probe | forced-CPU and forced-GPU test matrix | SPEC |
| R-019 | Same core on Windows/macOS/Linux/Android/iOS | Pillar 4 | `ARCH.md` §6 | `zero_grammar_core` + FFI | build matrix in CI | SPEC |
| R-020 | Tauri v2 + TypeScript + Tailwind | Pillar 6 | `UI_SPEC.md` §1 | `apps/desktop` | build artifact per OS | SPEC |
| R-021 | Glass card, 60 fps micro-animations | Pillar 6 | `UI_SPEC.md` §4 | design tokens + motion table | frame trace; lean mode fallback | SPEC |
| R-022 | Red/green diff highlight | Pillar 6 | `UI_SPEC.md` §3.2 | diff renderer | snapshot tests | SPEC |
| R-023 | Learn Mode: ≤15-word tip, on demand only | Pillar 5 | `ARCH.md` §5 | `<LEARN>` path | word-count ≥ 99.5 %; zero calls without a click | SPEC |
| R-024 | Learn tips are understandable and colour-coded | User, 2026-11-15 | `UI_SPEC.md` §3.4 | taxonomy colours | tip references correct category colour | SPEC |
| R-025 | Track repeated mistake types with counts | User, 2026-11-15 | `MEMORY_FORMAT.md` §3 | `mistakes.db` | count/streak correctness tests | SPEC |
| R-026 | Mistake history visible for up to one year | User, 2026-11-15 | `MEMORY_FORMAT.md` §4 | ledger retention | 365-day fixture survives sweep | SPEC |
| R-027 | Habit storage ≤ 10 MB, evict stale first | User, 2026-11-15 | `MEMORY_FORMAT.md` §5 | eviction policy | 200k event cap test | SPEC |
| R-028 | Evict entries idle > 30 days that are resolved | User, 2026-11-15 | `MEMORY_FORMAT.md` §5.2 | eviction rule 1 | deterministic eviction test | SPEC |
| R-029 | `habit_state.bin` < 512 B binary, CRC32, no raw text | Pillar 8 | `MEMORY_FORMAT.md` §2 | codec | size test; raw-text assertion | SPEC |
| R-030 | Smart Mode: 70 % encoder context + 30 % priors, < 0.1 ms | Pillar 8 | `ARCH.md` §7 | fusion function | microbenchmark < 0.1 ms | SPEC |
| R-031 | 3-day (259,200 s) TTL, sweep at launch and every 6 h | Pillar 8 | `MEMORY_FORMAT.md` §6 | hygiene task | clock-fixture tests | SPEC |
| R-032 | Manual Refresh purges cache and zeroes habit state | Pillar 8 | `UI_SPEC.md` §3.5 | refresh command | filesystem assertion after click | SPEC |
| R-033 | Strict selection trigger; never on click/typing/scroll | Pillar 7 | `UI_SPEC.md` §2 | trigger state machine | 12 negative-path UI tests | SPEC |
| R-034 | Insert when editable, Copy when read-only | Pillar 7 | `ARCH.md` §8 | UIA / AX / PROCESS_TEXT flags | per-platform matrix, 10 apps each | SPEC |
| R-035 | Restore clipboard after insert | Pillar 7 | `THREAT_MODEL.md` §5.2 | snapshot/restore | clipboard race test | SPEC |
| R-036 | Tense mode: present / past / future after a fix | User, 2026-11-15 | `ARCH.md` §5 | `<TENSE:*>` + morphology table | verb accuracy ≥ 97 %; non-verb identity ≥ 99.5 % | SPEC |
| R-037 | Tense never rewrites time adverbials | User, 2026-11-15 | `ARCH.md` §5.3 | conflict detector | conflict-warning precision ≥ 95 % | SPEC |
| R-038 | Colour used to aid comprehension on the text itself | User, 2026-11-15 | `UI_SPEC.md` §5 | colour roles + non-colour redundancy | grayscale + CVD snapshot tests | SPEC |
| R-039 | English only; Chinese is a separate project | User, 2026-11-15 | `PLAN.md` §7 | language-pack boundaries | no non-English assets in repo | DONE |
| R-040 | Training runs on Colab A100, keepalive every 8 min | User, 2026-11-15 | `ENVIRONMENT.md` §3 | keepalive watchdog | 30-min run survives with ≤ 1 disconnect | SPEC |
| R-041 | Phase-by-phase delivery with audit, then wait for approval | User, 2026-11-15 | `PLAN.md` §2 | audit files + tracker | protocol followed for every phase | DONE |
| R-042 | No secrets in the repository | User, 2026-11-15 | `THREAT_MODEL.md` §4 | ignore rules + scanners | pre-commit + CI scan green | DONE |
| R-043 | Suggest established phrases (idioms, proverbs, phrasal verbs, collocations, formal connectives) from a curated bank | User, 2026-11-15 | `ARCH.md` §3.7 | phrase bank (800) + retriever | per-type precision ≥ 0.90; zero invented phrases (closed bank) | SPEC |
| R-044 | Phrase suggestions are per-sentence, opt-in, and density-capped | User, 2026-11-15 | `ARCH.md` §3.7 | panel with checkboxes | 1 per sentence, 3 per 1,000 words enforced in tests | SPEC |
| R-045 | Never suggest a phrase in a sensitive context | User, 2026-11-15 | `ARCH.md` §3.7 | sensitivity classes | 0 suggestions on a 300-case sensitive corpus | SPEC |
| R-046 | In-app phrase user guide | User, 2026-11-15 | `UI_SPEC.md` §3.9 | guide screens + bank browser | every bank entry reachable and explained | SPEC |
| R-047 | Gen Z vibe, opt-in, with a one-time warning | User, 2026-11-15 | `ARCH.md` §4.5 | `<VIBE:GENZ>` | warning shown once; auto-off in professional | SPEC |
| R-048 | Slang comes from a closed, versioned lexicon with offensiveness and decay metadata | User, 2026-11-15 | `ARCH.md` §4.5 | slang lexicon (400) | offensiveness ≥ 2 never suggested; dated/retired flags enforced | SPEC |
| R-049 | LEARN explains slang and phrases: meaning + register, ≤15 words | User, 2026-11-15 | `ARCH.md` §5.4 | `slang_explain` task | length and label tests; 100 % of lexicon hits explainable | SPEC |
| R-050 | Mobile FIX soft cap 600 words, 1,000 by explicit opt-in | User, 2026-11-15 | `SLO.md` §4.1 | opt-in dialog | cap enforced; opt-in path measured on H7 | SPEC |
| R-051 | Offline is guaranteed by construction, not policy | User, 2026-11-15 | `GUARANTEES.md` A1 | no network deps, no INTERNET permission | e2e suite under a network-disabled namespace | SPEC |
| R-052 | Stays fast with multiple apps running | User, 2026-11-15 | `GUARANTEES.md` B2 | bounded worker pool, no polling | contention run: p95 ≤ 2× baseline at 80 % load | SPEC |
| R-053 | Zero harmful edits, with a published bound | User, 2026-11-15 | `GUARANTEES.md` B4 | closed sets + abstain + verifier | ≤ 3/5,000, 95 % CI ≤ 0.2 % | SPEC |
| R-054 | Signed releases and signed model artifacts | User, 2026-11-15 | `SECURITY.md` §2–3 | Authenticode, notarisation, Play signing, Ed25519 | signature verification on a clean machine | SPEC |
| R-055 | SBOM, dependency and licence auditing | User, 2026-11-15 | `SECURITY.md` §4 | CycloneDX, cargo-deny, cargo-audit | CI job green; SBOM attached | SPEC |
| R-056 | Mistake ledger encrypted at rest | User, 2026-11-15 | `SECURITY.md` §6 | AES-256-GCM, OS keychain key | ciphertext-on-disk test; key-loss recovery test | SPEC |
| R-057 | Publish artifacts to Hugging Face and Kaggle | User, 2026-11-15 | `PUBLISHING.md` | `training/publish.py` | hash + signature verified after upload | SPEC |
| R-058 | SEO and launch assets: social preview, description, topics, store copy | User, 2026-11-15 | `MARKETING.md` | `assets/social-preview.png`, repo metadata | asset exists at 1280×640; description and topics set | SPEC |
| R-059 | 35 status tones with groups and style profiles | User, 2026-11-15 | `TONES.md` | 35 `<TONE:*>` tokens | catalog test; every tone has a profile | SPEC |
| R-060 | Tones are contextual: at most 4 chips, never the full menu inline | User, 2026-11-15 | `TONES.md` §1 | surfacing ranker | 4-chip cap test; low-confidence → no chips | SPEC |
| R-061 | Tone safety gates in sensitive contexts and at work | User, 2026-11-15 | `TONES.md` §4 | hard context filters | 0 playful tones on a 300-case sensitive corpus | SPEC |
| R-062 | Tone guide and one-line descriptions | User, 2026-11-15 | `UI_SPEC.md` §3.10 | sheet + guide | every tone documented | SPEC |
| R-063 | A tone never changes facts, entities, numbers or negation | User, 2026-11-15 | `TONES.md` §5 | same verifier as Vibe | 0 invariant violations on 1,400 samples | SPEC |
| R-064 | Adult text is handled normally, including profanity, without censorship | User, 2026-11-15 | `TONES.md` §5.7 | FIX path unchanged | profanity preserved on 500 samples; no refusal | SPEC |
| R-065 | Adult mode is opt-in, 18+, suggestive not explicit | User, 2026-11-15 | `TONES.md` §5.7 | `<TONE:NAUGHTY>` id 66 | absent when off; explicit-content refusal test | SPEC |
| R-066 | Hard block on minors, non-consent, coercion, incest | User, 2026-11-15 | `TONES.md` §5.7 | refusal path | 0 outputs on a 200-case adversarial set | SPEC |
| R-067 | Pinned tones never disappear; unsafe ones are disabled with a reason | User, 2026-11-15 | `UI_SPEC.md` §3.10 | pinned row | pinned-present test in all 8 card states | SPEC |
| R-068 | Pinned defaults: Professional, Gen Z, Energetic, Casual, Funny + one personal slot | User, 2026-11-15 | `TONES.md` §1.1 | pinned config | 6 chips max, personal slot persists | SPEC |
| R-069 | Mature content rating and descriptors where adult mode ships | User, 2026-11-15 | `MARKETING.md` §6 | store metadata | rating matches feature set | SPEC |
| R-070 | Islamic tone as an 8th register | User, 2026-11-15 | `TONES.md` §5.8 | `<VIBE:ISLAMIC>` id 67 | respectful-output eval; no slang; no emoji by default | SPEC |
| R-071 | Muslim section with Quran, Basics, Living, History, Contributions, Glossary | User, 2026-11-15 | `MUSLIM.md` §2 | library tabs | all six tabs populated and sourced | SPEC |
| R-072 | The model never generates scripture, translations, or rulings | User, 2026-11-15 | `MUSLIM.md` §1 | retrieval-only reader | 0 generated verse blocks; refusal test for "write a verse" | SPEC |
| R-073 | Verse integrity is byte-exact | User, 2026-11-15 | `MUSLIM.md` §4 | per-verse checksum + signed pack | 6,236-verse character comparison, 0 drift | SPEC |
| R-074 | Translation licence and attribution are correct | User, 2026-11-15 | `MUSLIM.md` §3 | licence register | public-domain default; no bundled copyrighted translation | SPEC |
| R-075 | History and contributions are cited and non-sectarian | User, 2026-11-15 | `MUSLIM.md` §2, §8 | curated content | every claim has a source; review passes | SPEC |
| R-076 | Qualified reviewer signs off before release | User, 2026-11-15 | `MUSLIM.md` §3 | review artifact | sign-off recorded in the P6 audit | SPEC |
| R-077 | Adult mode and the Muslim library are mutually exclusive | User, 2026-11-15 | `MUSLIM.md` §6 | session flag | adult group hidden while the library is open | SPEC |
| R-078 | Library pack ≤ 4.5 MB; open < 30 ms; search < 50 ms; RSS delta < 8 MB | User, 2026-11-15 | `MUSLIM.md` §7 | memory-mapped pack | benchmark on reference hardware | SPEC |
| R-079 | No religious Q&A and no fatwa engine | User, 2026-11-15 | `MUSLIM.md` §9 | UI has no ask-box | code review + UI test | SPEC |
| R-080 | About me screen with brand, name, version and verified links | User, 2026-11-15 | `BRAND.md` §3 | About screen | renders only enabled links | SPEC |
| R-081 | Creator row triggers on the exact handle in the palette only | User, 2026-11-15 | `BRAND.md` §4 | palette command | exact-match test; name-only negative test | SPEC |
| R-082 | Brand is never trained into the model and never injected into text | User, 2026-11-15 | `BRAND.md` §5 | no brand tokens | token-table test; text-immutability test | SPEC |
| R-083 | Only verified links ship; allowlist, no shorteners, no tracking parameters | User, 2026-11-15 | `BRAND.md` §6 | `assets/brand.json` | schema + allowlist test | SPEC |
| R-084 | External links open the system browser only on explicit click; the app makes no network call | User, 2026-11-15 | `BRAND.md` §7 | link handler | network-namespace test | SPEC |
| R-085 | Missing or unsigned brand config degrades to text, never to a guessed link | User, 2026-11-15 | `BRAND.md` §6 | fallback path | corruption test | SPEC |

## Deferred (explicitly out of scope for v1)

| Requirement | Why |
|---|---|
| iOS keyboard extension | ~60 MB extension memory limit vs 90 MB core (`adr/0003`) |
| As-you-type inline correction | contradicts the selection-only contract; product decision |
| Cloud sync of history | privacy decision not taken; not planned |
| Wayland parity | protocol does not expose global selection reliably |
| Additional languages | separate repository per `PLAN.md` §7 |
