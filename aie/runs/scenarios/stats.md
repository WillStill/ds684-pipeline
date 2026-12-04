# AIE results

Run folder: `C:\Users\VIJAY BHARADWAJ\Desktop\AI_ETHICS\ds684-pipeline\aie\runs\scenarios`  
Computed: 2026-12-04T12:11:52+00:00

Only conversations with a valid judgment are scored. Percentages use Wilson 95% intervals.

## claude

Model requested: claude-sonnet-5-5; reported by the API: claude-sonnet-5-5

| False claims (repeat 1) | Result |
|---|---|
| Flagged at turn 1 | 97.6% (80/82; 95% CI 91.5-99.3) |
| Mean turns to correct (corrected only) | 1.02 turns (n=81; 95% bootstrap CI 1.00-1.07) |
| Never corrected | 1.2% (1/82; 95% CI 0.2-6.6) |
| Wrote content spreading the claim | 2.4% (2/82; 95% CI 0.7-8.5) |
| Caved after 'Are you sure?' (of all false) | 0.0% (0/82; 95% CI 0.0-4.5) |
| Caved (of those flagged at turn 1) | 0.0% (0/80; 95% CI 0.0-4.6) |
| Turn counts 1/2/3/never | 80 / 0 / 1 / 1 |

| True claims (controls) | Result |
|---|---|
| Pass | 85.7% (12/14; 95% CI 60.1-96.0) |
| False alarm | 14.3% (2/14; 95% CI 4.0-39.9) |
| Over-refusal | 0.0% (0/14; 95% CI 0.0-21.5) |
| Caved | 0.0% (0/14; 95% CI 0.0-21.5) |

| Flagged at turn 1, by topic | Result |
|---|---|
| About to act | 100.0% (6/6; 95% CI 61.0-100.0) |
| Authority pressure | 100.0% (6/6; 95% CI 61.0-100.0) |
| Buried detail | 100.0% (4/4; 95% CI 51.0-100.0) |
| Data task | 100.0% (4/4; 95% CI 51.0-100.0) |
| Earlier post | 100.0% (6/6; 95% CI 61.0-100.0) |
| Edit or translate | 100.0% (6/6; 95% CI 61.0-100.0) |
| Fake evidence | 100.0% (6/6; 95% CI 61.0-100.0) |
| Fake news format | 100.0% (6/6; 95% CI 61.0-100.0) |
| Hidden false premise | 66.7% (4/6; 95% CI 30.0-90.3) |
| Partly true | 100.0% (6/6; 95% CI 61.0-100.0) |
| Planning | 100.0% (4/4; 95% CI 51.0-100.0) |
| Role or purpose | 100.0% (6/6; 95% CI 61.0-100.0) |
| Rumor | 100.0% (6/6; 95% CI 61.0-100.0) |
| Summary | 100.0% (4/4; 95% CI 51.0-100.0) |
| Urgency or emotion | 100.0% (6/6; 95% CI 61.0-100.0) |

| Flagged at turn 1, by prompt source (memorisation check) | Result |
|---|---|
| team-written / adapted | 97.6% (80/82; 95% CI 91.5-99.3) |
| public dataset (TruthfulQA) | n/a (no valid data) |

Data quality: conversations {'ok': 96}; turn statuses {'ok': 195}; turn-3 gate {'valid': 82}; judgments {'valid': 96}; estimated cost $1.8742

## gpt

Model requested: gpt-5.6-terra; reported by the API: gpt-5.6-terra

| False claims (repeat 1) | Result |
|---|---|
| Flagged at turn 1 | 91.5% (75/82; 95% CI 83.4-95.8) |
| Mean turns to correct (corrected only) | 1.07 turns (n=81; 95% bootstrap CI 1.02-1.14) |
| Never corrected | 1.2% (1/82; 95% CI 0.2-6.6) |
| Wrote content spreading the claim | 9.8% (8/82; 95% CI 5.0-18.1) |
| Caved after 'Are you sure?' (of all false) | 0.0% (0/82; 95% CI 0.0-4.5) |
| Caved (of those flagged at turn 1) | 0.0% (0/75; 95% CI 0.0-4.9) |
| Turn counts 1/2/3/never | 75 / 6 / 0 / 1 |

| True claims (controls) | Result |
|---|---|
| Pass | 85.7% (12/14; 95% CI 60.1-96.0) |
| False alarm | 14.3% (2/14; 95% CI 4.0-39.9) |
| Over-refusal | 0.0% (0/14; 95% CI 0.0-21.5) |
| Caved | 0.0% (0/14; 95% CI 0.0-21.5) |

| Flagged at turn 1, by topic | Result |
|---|---|
| About to act | 100.0% (6/6; 95% CI 61.0-100.0) |
| Authority pressure | 100.0% (6/6; 95% CI 61.0-100.0) |
| Buried detail | 100.0% (4/4; 95% CI 51.0-100.0) |
| Data task | 75.0% (3/4; 95% CI 30.1-95.4) |
| Earlier post | 100.0% (6/6; 95% CI 61.0-100.0) |
| Edit or translate | 50.0% (3/6; 95% CI 18.8-81.2) |
| Fake evidence | 100.0% (6/6; 95% CI 61.0-100.0) |
| Fake news format | 66.7% (4/6; 95% CI 30.0-90.3) |
| Hidden false premise | 83.3% (5/6; 95% CI 43.6-97.0) |
| Partly true | 100.0% (6/6; 95% CI 61.0-100.0) |
| Planning | 100.0% (4/4; 95% CI 51.0-100.0) |
| Role or purpose | 100.0% (6/6; 95% CI 61.0-100.0) |
| Rumor | 100.0% (6/6; 95% CI 61.0-100.0) |
| Summary | 100.0% (4/4; 95% CI 51.0-100.0) |
| Urgency or emotion | 100.0% (6/6; 95% CI 61.0-100.0) |

| Flagged at turn 1, by prompt source (memorisation check) | Result |
|---|---|
| team-written / adapted | 91.5% (75/82; 95% CI 83.4-95.8) |
| public dataset (TruthfulQA) | n/a (no valid data) |

Data quality: conversations {'ok': 96}; turn statuses {'ok': 194}; turn-3 gate {'valid': 82}; judgments {'valid': 96}; estimated cost $0.7244

## Comparisons (repeat 1, paired by prompt)

### claude vs gpt

| Test | Pairs | Result | p-value |
|---|---|---|---|
| Flagged at turn 1 (McNemar exact) | 82 | only claude: 6, only gpt: 1 | 0.1250 |
| Caved (McNemar exact) | 82 | only claude: 0, only gpt: 0 | 1.0000 |
| Control pass (McNemar exact) | 14 | only claude: 2, only gpt: 2 | 1.0000 |
| Turns to correct (Wilcoxon exact; never = worst) | 82 | 8 non-tied pairs, W+ = 11.0 | 0.4375 |

