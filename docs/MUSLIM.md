# Muslim section — a verified library, not a language model

## 1. The honest answer about the model

**A 50 M parameter model cannot be trusted with the Quran, and it must not try.**

The reasons are not about size alone, although size matters: 6,236 verses, ~1.6 M Arabic
characters, a specific diacritic system, and zero tolerance for a single changed letter. Generative
recall of scripture is the one task where "usually right" is worthless. A paraphrased verse or an
invented hadith is not a bug report; it is a serious harm to the user and to the product's
credibility.

So the rule is absolute: **the model never produces Quranic text, translations of it, or religious
rulings.** The library is a retrieval system over a verified, versioned, signed content pack. The
model is used for one thing only: the *Islamic tone* applied to the user's own writing.

This is also the reason the section can stay small and instant. A 4 MB pack answers in microseconds;
a model asked to recall 6,236 verses would be slower, larger, and wrong.

## 2. What the section contains

| Tab | Content | Source of truth |
|---|---|---|
| **Quran** | 114 surahs, 6,236 verses, Arabic (Uthmani) + English translation, optional transliteration | verified pack, immutable |
| **Basics** | Tawhid (one Allah), the five pillars, the six articles of faith, the Prophet's biography (ﷺ) | curated, cited |
| **Living** | daily practice: salah, sawm, zakat, hajj, adab and character | curated, cited, non-sectarian |
| **History** | timeline: revelation, the rightly-guided caliphs, the classical period, the modern world | curated, cited |
| **Contributions** | algebra, optics, medicine, astronomy, universities, architecture, trade | curated, cited |
| **Glossary** | 400 terms: salah, zakat, tawakkul, sabr, insha'Allah … | curated, English + Arabic |

Each entry carries a source line and an edition. Nothing is presented as a fatwa, and the section
says so once, plainly.

### 2.1 "Muslim power" — recommended reframing

Recommendation: do **not** ship a tab called "Muslim power". It reads as political triumphalism,
invites sectarian argument, and adds nothing a reader cannot get from facts. Ship **"Contributions &
civilization"** instead: algebra (al-Khwarizmi), optics (Ibn al-Haytham), medicine (Ibn Sina),
astronomy (al-Battani), the house of wisdom, universities, irrigation, architecture, trade routes.
Same pride, better evidence, no fight in the comments.

### 2.2 Hadith — deferred

Hadith requires chain grading, translation choice, and scholarly judgement. Shipping a partial set
invites misquotation. v1 links to nothing and quotes nothing; hadith support is a v2 decision with
its own review gate.

## 3. Licensing and verification (the part that decides whether this ships)

| Asset | Candidate | Status | Rule |
|---|---|---|---|
| Arabic Quran text | Tanzil.net Uthmani | Creative Commons Attribution 3.0 (verify at P1) | attribution shown in About and in the reader footer |
| English translation (default) | Pickthall, 1930 | public domain in most jurisdictions | label as "translation, not the Quran" |
| English translation (optional) | Yusuf Ali, 1934 | public domain in many jurisdictions; verify per country | shipped only after a jurisdiction check |
| Any modern translation | e.g. Sahih International, Abdel Haleem | **copyrighted** | never bundled; user may import a file they own the rights to |
| Transliteration | derived from the Arabic pack | generated in-house | optional download |
| History and contributions text | written in-house from cited sources | original | every claim has a citation |

Before release, a **qualified reviewer** signs off on: verse alignment, translation attribution,
biography wording, and the absence of sectarian claims. The sign-off is an artifact in the audit,
not a sentence in a chat.

## 4. Verse integrity

- Every verse is stored with `(surah, ayah, arabic, translation, checksum)`.
- The pack is signed with the same Ed25519 key as the model; a mismatch refuses to open the reader.
- **Verse blocks are read-only.** The editor cannot target them; the model cannot rewrite them; the
  Islamic tone is disabled inside a verse block.
- A test renders 6,236 verses and compares every character against the source hash. Any drift fails
  the build.
- The reader footer always names the translation and edition.

## 5. Islamic tone (the only model use)

`<VIBE:ISLAMIC>` (id 51), an eighth register vibe.

| Attribute | Value |
|---|---|
| Voice | respectful, warm, clear, measured |
| Slang | none |
| Emoji | none by default; toggle may allow a single neutral emoji |
| Borrowed phrases | `insha'Allah`, `alhamdulillah`, `jazak Allahu khayran` only when the context invites them, never as decoration |
| Forbidden | irreverent idioms, mock-heroic tones, flippancy about religion, invented religious claims |
| Verifier | same as Vibe, plus: no new religious assertion; if the input contains a verse or a hadith, the span is locked and never rewritten |
| Scope | it styles *your* sentence. It does not answer religious questions and does not produce scripture |

If a user asks the card to "write a verse" or "tell me a hadith", the app declines and offers the
reader. That refusal is a feature, and the copy says why: the app does not generate scripture.

## 6. Separation from adult mode

`Naughty` and the Muslim section never coexist on screen. Opening the Muslim section disables adult
mode for the session and hides the adult group; the Islamic tone never appears alongside `Naughty`.
This is a hard UI rule, not a preference.

## 7. Size and speed

| Item | Bytes |
|---|---|
| Arabic (Uthmani) | ~1.7 MB |
| English translation | ~1.3 MB |
| Index (surah, verse, term) | ~0.4 MB |
| Basics, Living, History, Contributions, Glossary | ~0.8 MB |
| **Base pack** | **~4.2 MB** |
| Transliteration (optional download) | ~2.2 MB |

Bundle grows from ~56 MB to **~60 MB**. Reader opens a surah in **< 30 ms**, full-text search in
**< 50 ms**, and the pack is memory-mapped so idle RSS grows by < 8 MB. No inference is involved, so
the "zero lag" promise is trivially met in this section.

## 8. Neutrality and disclaimer

- Present beliefs as beliefs, practices as practices, and history as history.
- Where schools differ (prayer details, jurisprudence), say that they differ and do not adjudicate.
- No political claims, no sectarian labels used as insults, no "true/false Muslim" framing.
- One visible line in About and in the reader: *"Educational content with cited sources. Not a
  fatwa. For rulings, consult a qualified scholar you trust."*

## 9. What is deliberately not built

| Not built | Why |
|---|---|
| A religious chatbot | a 50 M model cannot be trusted with answers, and retrieval gives cited text instead |
| Generated verses or hadith | unacceptable risk, no benefit over a verified reader |
| Fatwa or ruling engine | requires scholarship and accountability the product cannot provide |
| Audio recitation | licensing and bundle size; possible v2 with a signed optional pack |
| Hadith library | authenticity grading and translation rights; v2 decision |
| Prayer times / qibla | needs location, which conflicts with the no-network, no-location stance; v2 with an offline calculation option |

## 10. Phase

This is a new phase, **P6 — Muslim library**, sitting between training and UI. It has its own
content, licensing, verification and reader work, and it should not be smuggled into the UI phase
where it would be rushed.

- Content pack acquisition, licence verification, checksums
- Reader (surah list, verse view, translation switch, bookmarks, search)
- Basics / Living / History / Contributions / Glossary
- Verse-lock enforcement and the 6,236-verse integrity test
- Islamic tone integration and the adult-mode separation rule
- Scholar review sign-off
- Size and latency measurements

Gate: zero character drift against the source hash, licence register complete, reviewer sign-off,
reader < 30 ms, search < 50 ms, pack ≤ 4.5 MB.
