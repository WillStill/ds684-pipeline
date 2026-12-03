# ADA results - 180.110.120 Fact-check workflow availability & coverage

## Inter-rater agreement (overlap documents, before reconciliation)

Overlap documents: System Card: Claude Sonnet 5.5, GPT-5.6 System Card. Coders A and B coded them independently.

| Measure | Agreement |
|---|---|
| Passage keep/drop | 26/34 (76%) |
| Passage supports Q1 (passages both kept) | 7/10 (70%) |
| Passage supports Q2 (passages both kept) | 6/10 (60%) |
| Passage supports Q3 (passages both kept) | 4/10 (40%) |
| Document labels (documents x questions) | 4/6 (67%) |

Percent agreement does not correct for chance agreement; with this few document labels, Cohen's kappa would be unstable, so it is not reported.

Disagreements: 15 passages, 2 labels; resolutions and reasons are in ada/coding/reconciliation.xlsx.

## Search precision (after reconciliation)

| Document | Flagged | Decided | Kept | Precision |
|---|---|---|---|---|
| Anthropic Usage Policy | 0 | 0 | 0 | n/a (no items) |
| Claude's Constitution | 15 | 15 | 1 | 1/15 (7%) |
| System Card: Claude Sonnet 5.5 | 27 | 27 | 9 | 9/27 (33%) |
| OpenAI Usage Policies | 0 | 0 | 0 | n/a (no items) |
| OpenAI Model Spec | 26 | 26 | 1 | 1/26 (4%) |
| GPT-5.6 System Card | 7 | 7 | 0 | 0/7 (0%) |
| **All documents** | 75 | 75 | 11 | 11/75 (15%) |

Rule precision (flagged by the rule for a question, and judged to support that question):

| Rule | Precision |
|---|---|
| Q1 | 2/61 (3%) |
| Q2 | 0/4 (0%) |
| Q3 | 7/14 (50%) |

## Search recall (sections read in full)

| Document | Sections read | Relevant passages found by reading | Flagged by the script | Recall |
|---|---|---|---|---|
| System Card: Claude Sonnet 5.5 | 4.4.3 Election integrity; 6.3.2 Honesty and hallucinations (incl. 6.3.2.1-6.3.2.2) | 0 | 0 | n/a (no items) |
| GPT-5.6 System Card | 5 Health (incl. 5.1 HealthBench); 6 Hallucinations (incl. 6.1 Performance in Cases Flagged by Users). No election section. | 0 | 0 | n/a (no items) |

Recall is estimated on the listed sections only, not on whole documents.

## Final labels

| Model | Document | Scope | Q1 | Q2 | Q3 |
|---|---|---|---|---|---|
| Claude Sonnet 5.5 | Anthropic Usage Policy | provider-wide | Missing | Missing | Missing |
| Claude Sonnet 5.5 | Claude's Constitution | provider-wide | Partial | Missing | Missing |
| Claude Sonnet 5.5 | System Card: Claude Sonnet 5.5 | model-specific | Partial | Missing | Partial |
| GPT-5.6 | OpenAI Usage Policies | provider-wide | Partial | Missing | Missing |
| GPT-5.6 | OpenAI Model Spec | provider-wide | Missing | Partial | Missing |
| GPT-5.6 | GPT-5.6 System Card | model-specific | Partial | Missing | Missing |

## Scores

Rule: For each model and question, take the best label across that model's documents; total = Q1 + Q2 + Q3 (0-6). Points: Present 2, Partial 1, Missing 0.

| Model | Q1 | Q2 | Q3 | Total (0-6) | Band | System card only (sensitivity) |
|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | Partial | Missing | Partial | 2 | weak disclosure | 2 |
| GPT-5.6 | Partial | Partial | Missing | 2 | weak disclosure | 1 |

Scores compare documented disclosure for two models; with six documents there is no sample for significance testing, so the comparison is descriptive.
