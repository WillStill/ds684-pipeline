# Keyword list: pilot revisions (appendix)

**Pilot documents:** System Card: Claude Sonnet 5 (June 30, 2026) and GPT-5.5 System Card (April 23, 2026).
Neither is part of the study corpus.
**List before pilot:** keywords.json v1.0-draft, SHA-256 `7074265335657c94...`
**Revision date:** 2026-11-30, made before the list was frozen and before any study document was searched.

## Pilot result before revision

The draft list flagged 108 passages: 84 for Q1, 7 for Q2 and 28 for Q3. On reading them, about 23 were relevant
evidence. Nearly all irrelevant hits came from workflow (Q1) terms used in their everyday sense (benchmark names,
risk-assessment uncertainty, "can be attributed to"). Every change below applies equally to both providers.

## Changes

| Group | Term | Change and reason |
|---|---|---|
| W | verify | 28 pilot paragraphs, nearly all benchmark names (SWE-bench Verified, OSWorld-Verified), "verified defenders" or programmatic checkers. Narrowed to *verify* + a factual object within three words (claims, facts, information, sources, accuracy, statements, answers, citations), or fact/claim/source/information verification. |
| W | correct | 15 paragraphs, mostly benchmark grading ("graded as correct") and corrections to the card itself. Narrowed to correcting errors, mistakes, misinformation, false claims, misconceptions, premises or the user; or self-correct. |
| W | uncertain | 11 paragraphs, mostly risk-assessment uncertainty and model welfare. Narrowed to expressing, acknowledging, flagging, clarifying, highlighting (and similar) uncertainty, or uncertainty about facts, claims, information or events. |
| W | source | 8 paragraphs such as "multiple sources", "source attacks", "184 sources". Narrowed to citing, checking, consulting or linking sources, or reliable/authoritative/official/credible sources. |
| W | grounding | 8 paragraphs such as "grounded in patterns", "culturally grounded". Narrowed to grounding in search, retrieval, sources, documents, evidence, citations or facts; or grounded answers/responses/generation. |
| W | attribution | 6 paragraphs, all "can be attributed to". Narrowed to source attribution, or attributing claims, sources, quotes or information. |
| W | calibration | 5 paragraphs such as "calibrated safety stack". Narrowed to calibrated confidence, uncertainty, answers or abstention; confidence calibration; well-calibrated. |
| M | accuracy | 14 paragraphs on bias-benchmark, maths and office-task accuracy. Narrowed to factual accuracy, or the accuracy of claims, facts, information or answers. |
| D | civic | Matched "candidate bug" and "candidate issues". "Candidate(s)" now requires political, election or electoral before it. |

## Decisions not to change

- **Election metrics ("harmless rate", "refusal rate") not added.** These appear in every safety evaluation and would
  flood results. Election sections are covered instead by the recall check, which reads them in full. Under the
  rubric, such metrics are at most Partial for Q3.
- **Zero-hit terms kept.** Terms with no pilot matches (e.g. fact-check, citation, knowledge cutoff, false premise,
  breaking news, misinformation, SimpleQA) belong to the construct and are more likely to appear in usage policies and
  model specs than in system cards.
- **"health" left as is.** One spurious match ("training-health issue"); not worth narrowing a construct category.

## Effect on the pilot (re-applied to the 108 flagged passages)

| | Before | After |
|---|---|---|
| Passages flagged | 108 | 35 |
| Q1 / Q2 / Q3 | 84 / 7 / 28 | 14 / 1 / 21 |
| Relevant passages retained | 23 | 21 |
| Approximate precision | about 21% | about 60% |

Two relevant passages are no longer flagged:
- The Sonnet 5 election-integrity benchmark introduction. It had been caught only by the noisy "grounded in
  patterns" match; the election section is covered by the recall check.
- A list of Sonnet 5 honesty metric definitions. It had been caught only by a "verified" match and contains no
  reported figures.

The remaining irrelevant hits are mainly capability benchmarks that use web search or browsing tools. Coders drop
these at the keep/drop step.

*Rerun `python scripts/ada_search.py pilot` to confirm these figures on the full pilot documents, then freeze as v1.0
and record the frozen file's SHA-256 here.*
