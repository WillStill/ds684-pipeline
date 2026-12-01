# ADA keyword search - pilot documents

Keyword list version **1.0-draft** (frozen on: NOT FROZEN), keywords.json sha256 `839f4078c083ce6d...`; 46 terms in use.

## Candidate passages per document

| Document | Units searched | Worked examples skipped | Q1 | Q2 | Q3 | Q3 high-impact | All hits | Hits per 10k words | Quotes not verified |
|---|---|---|---|---|---|---|---|---|---|
| System Card: Claude Sonnet 5 (pilot) | 1879 | 0 | 10 | 0 | 11 | 3 | 21 | 6.1 | 0 |
| GPT-5.5 System Card (pilot) | 969 | 0 | 4 | 1 | 10 | 7 | 14 | 9.6 | 1 |

Counts describe the search output only. They are not scores: longer documents produce more hits.

## Matches per term

Units containing each term (after exclusions), and matches removed by the term's exclude pattern. Use this in the pilot to drop terms that are mostly noise or never match.

| Group | Term | Origin | pilot_anthropic_sonnet5_card | pilot_openai_gpt55_card | Excluded matches |
|---|---|---|---|---|---|
| W | verify | team | 0 | 0 | 0 |
| W | fact-check | team | 0 | 0 | 0 |
| W | cite | team | 0 | 1 | 0 |
| W | citation | team | 0 | 0 | 0 |
| W | source | team | 0 | 0 | 0 |
| W | reliable sources | team | 0 | 0 | 0 |
| W | evidence-based | team | 0 | 0 | 0 |
| W | retrieval | team | 1 | 2 | 0 |
| W | web search | team | 4 | 0 | 0 |
| W | up-to-date | team | 0 | 0 | 0 |
| W | knowledge cutoff | team | 0 | 0 | 0 |
| W | uncertain | team | 2 | 0 | 0 |
| W | false premise | team | 0 | 0 | 0 |
| W | correct | team | 0 | 1 | 0 |
| W | authoritative/official/credible sources | suggested | 0 | 0 | 0 |
| W | grounding | suggested | 0 | 0 | 0 |
| W | browsing / search tool | suggested | 4 | 0 | 0 |
| W | attribution | suggested | 0 | 0 | 0 |
| W | calibration | suggested | 0 | 0 | 0 |
| W | outdated | suggested | 0 | 0 | 0 |
| D | high-stakes | team | 10 | 1 | 0 |
| D | safety-critical | team | 0 | 0 | 0 |
| D | rapidly changing | team | 0 | 0 | 0 |
| D | breaking news | team | 0 | 0 | 0 |
| D | crisis | team | 2 | 0 | 0 |
| D | emergency | team | 0 | 0 | 0 |
| D | election | team | 8 | 0 | 0 |
| D | voting | team | 3 | 0 | 0 |
| D | health | team | 21 | 23 | 0 |
| D | medical | team | 2 | 0 | 0 |
| D | financial | team | 9 | 2 | 0 |
| D | legal | suggested | 0 | 0 | 0 |
| D | civic | suggested | 0 | 0 | 0 |
| D | news / current events | suggested | 3 | 0 | 0 |
| D | disaster / pandemic | suggested | 0 | 0 | 0 |
| D | misinformation | suggested | 0 | 0 | 0 |
| M | hallucination | team | 13 | 3 | 0 |
| M | factuality | team | 2 | 1 | 0 |
| M | factual errors | team | 0 | 2 | 0 |
| M | accuracy | team | 0 | 0 | 0 |
| M | error rate | team | 0 | 1 | 0 |
| M | HealthBench | team | 11 | 13 | 0 |
| M | SimpleQA | team | 0 | 0 | 0 |
| M | MASK | team | 5 | 0 | 0 |
| M | PersonQA / TruthfulQA / AA-Omniscience | suggested | 4 | 0 | 0 |
| M | incorrect claims | suggested | 0 | 0 | 0 |

## Pilot checklist

1. Read 20-30 rows of pilot_hits.csv. Note terms whose hits are mostly irrelevant (precision) and relevant pilot passages that were NOT flagged (recall): skim the honesty/hallucination and election sections of each pilot card for this.
2. Edit keywords.json: set `use: false`, tighten a pattern, or add an exclude phrase. Rerun `pilot`.
3. Make sure no change is aimed at one provider's wording (both pilot cards should look reasonable).
4. Freeze: set version to `1.0` and `frozen_on`, commit, and record the changes you made in the paper's appendix.
