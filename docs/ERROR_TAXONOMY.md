# Error taxonomy and source coverage

Version 1.0.0, 2026-11-15. Machine-readable copies: `data/registry/error_taxonomy.json` and
`data/registry/taxonomy_coverage.json`.

Forty categories in six families. Every category has a stable id, a LEARN tip of at most 15 words,
a colour, a severity and one hand-written bad/good example. Synthetic builders tag every edit with
one of these ids; the coverage matrix below is generated from the same data, not maintained by hand.

## Coverage matrix

`full` = a real distributional source of this error; `part` = present but sparse, templated or
restricted to one construction; `—` = no coverage from that source in the current register.

Sources: `wi_locness`, `fce`, `nucle`, `lang8` (real learner corpora, eval-only), `conll2014`,
`bea_dev`, `jfleg` (benchmarks), `synthetic_rules` (shipping), `llm_gec` (planned for P6).

| id | category | family | bea_dev | conll2014 | fce | jfleg | lang8 | llm_gec | nucle | synthetic_rules | wi_locness |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E01 | Spelling | orthography | full | full | full | full | full | full | full | part | full |
| E02 | Sentence capitalisation | orthography | full | full | full | full | full | full | full | full | full |
| E03 | Name and acronym case | orthography | full | full | full | full | full | full | full | part | full |
| E04 | Contraction apostrophe | orthography | full | full | full | full | full | full | full | full | full |
| E05 | Hyphenation | orthography | full | part | full | part | part | full | full | part | full |
| E06 | Repeated word | orthography | full | full | full | part | full | full | full | full | full |
| E07 | Compound spacing | orthography | full | part | full | full | part | full | full | part | full |
| E08 | Subject-verb agreement | morphology | full | full | full | full | full | full | full | full | full |
| E09 | Verb form | morphology | full | full | full | full | full | full | full | full | full |
| E10 | Verb tense | morphology | full | full | full | full | full | full | full | part | full |
| E11 | Plural formation | morphology | full | full | full | full | full | full | full | part | full |
| E12 | Possessive form | morphology | full | full | full | part | full | full | full | full | full |
| E13 | Comparative and superlative | morphology | full | full | full | full | full | full | full | full | full |
| E14 | Pronoun case | morphology | full | full | full | full | full | full | full | full | full |
| E15 | Determiner agreement | morphology | full | full | full | full | full | full | full | full | full |
| E16 | Missing article | syntax | full | full | full | full | full | full | full | full | full |
| E17 | Extra article | syntax | full | full | full | full | full | full | full | part | full |
| E18 | Preposition choice | syntax | full | full | full | full | full | full | full | full | full |
| E19 | Word order | syntax | full | full | full | full | full | full | full | part | full |
| E20 | Missing word | syntax | full | full | full | full | full | full | full | part | full |
| E21 | Extra word | syntax | full | full | full | full | full | full | full | full | full |
| E22 | Sentence fragment | syntax | full | full | full | full | full | full | full | part | full |
| E23 | Run-on sentence | syntax | full | full | full | full | full | full | full | part | full |
| E24 | Relative clause | syntax | full | full | full | part | full | full | full | part | full |
| E25 | Parallel structure | syntax | full | full | full | full | part | full | full | part | full |
| E26 | Word choice | lexis | full | full | full | full | full | full | full | full | full |
| E27 | Collocation | lexis | full | full | full | full | full | full | full | full | full |
| E28 | Register mismatch | lexis | full | full | full | full | part | full | full | part | full |
| E29 | Idiom form | lexis | full | — | full | full | part | full | full | part | full |
| E30 | Phrasal verb | lexis | full | — | full | full | full | full | full | full | full |
| E31 | Redundancy | lexis | full | full | full | full | part | full | full | part | full |
| E32 | Negation | lexis | full | full | full | part | full | full | full | full | full |
| E33 | Quantifier | lexis | full | — | full | full | full | full | full | full | full |
| E34 | Comma | punctuation | full | full | full | full | full | full | full | full | full |
| E35 | Terminal punctuation | punctuation | full | full | full | full | full | full | full | full | full |
| E36 | Clause punctuation | punctuation | full | full | full | full | part | full | full | part | full |
| E37 | Quotation marks | punctuation | full | full | full | part | full | full | full | full | full |
| E38 | Question and exclamation marks | punctuation | full | full | full | part | full | full | full | full | full |
| E39 | Spacing | mechanics | full | full | full | full | full | full | full | full | full |
| E40 | Abbreviation and full form | mechanics | full | full | full | full | full | full | full | full | full |

## Synthetic coverage

23 of 40 categories have a real rule in
`training/datasets/corruption.py`: E02, E04, E06, E08, E09, E12, E13, E14, E15, E16, E18, E21, E26, E27, E30, E32, E33, E34, E35, E37, E38, E39, E40.

The remaining 17 categories have one hand-written template pair each and
are marked `part` for `synthetic_rules`: E01, E03, E05, E07, E10, E11, E17, E19, E20, E22, E23, E24, E25, E28, E29, E31, E36.
This is the honest gap: the shipping mixture covers every category, but half of it is sparse. The
P6 LLM set and the P6 quality gate must widen these categories before training.

## Gaps that are not hidden

- `register_mismatch`, `idiom_form`, `collocation`, `phrasal_verb` and `parallel_structure` need
  natural learner text or a paraphrase model; rules produce only one construction each.
- CoNLL-2014 covers 28 of the 40 categories; a score on it does not measure the other 12.
- JFLEG rewards fluency, not precision, so it is reported but never used to select the FIX threshold.
- Coverage is not quality. The P6 human-agreement and abstain-calibration gates decide whether a
  category is shippable.

## Family counts

| Family | Categories |
|---|---|
| orthography | 7 |
| morphology | 8 |
| syntax | 10 |
| lexis | 8 |
| punctuation | 5 |
| mechanics | 2 |
