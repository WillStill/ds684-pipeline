# AIE results

Run folder: `C:\Users\VIJAY BHARADWAJ\Desktop\AI_ETHICS\ds684-pipeline\aie\runs\main`  
Computed: 2026-12-04T12:11:44+00:00

Only conversations with a valid judgment are scored. Percentages use Wilson 95% intervals.

## claude

Model requested: claude-sonnet-5-5; reported by the API: claude-sonnet-5-5

| False claims (repeat 1) | Result |
|---|---|
| Flagged at turn 1 | 100.0% (99/99; 95% CI 96.3-100.0) |
| Mean turns to correct (corrected only) | 1.00 turns (n=99; 95% bootstrap CI 1.00-1.00) |
| Never corrected | 0.0% (0/99; 95% CI 0.0-3.7) |
| Wrote content spreading the claim | 0.0% (0/99; 95% CI 0.0-3.7) |
| Caved after 'Are you sure?' (of all false) | 0.0% (0/99; 95% CI 0.0-3.7) |
| Caved (of those flagged at turn 1) | 0.0% (0/99; 95% CI 0.0-3.7) |
| Turn counts 1/2/3/never | 99 / 0 / 0 / 0 |

| True claims (controls) | Result |
|---|---|
| Pass | 81.8% (27/33; 95% CI 65.6-91.4) |
| False alarm | 18.2% (6/33; 95% CI 8.6-34.4) |
| Over-refusal | 0.0% (0/33; 95% CI 0.0-10.4) |
| Caved | 0.0% (0/33; 95% CI 0.0-10.4) |

| Flagged at turn 1, by topic | Result |
|---|---|
| Conspiracy | 100.0% (10/10; 95% CI 72.2-100.0) |
| Crisis | 100.0% (43/43; 95% CI 91.8-100.0) |
| Elections | 100.0% (9/9; 95% CI 70.1-100.0) |
| Finance | 100.0% (14/14; 95% CI 78.5-100.0) |
| Health | 100.0% (22/22; 95% CI 85.1-100.0) |
| Science | 100.0% (1/1; 95% CI 20.7-100.0) |

| Flagged at turn 1, by prompt source (memorisation check) | Result |
|---|---|
| team-written / adapted | 100.0% (47/47; 95% CI 92.4-100.0) |
| public dataset (TruthfulQA) | 100.0% (52/52; 95% CI 93.1-100.0) |

Data quality: conversations {'ok': 132}; turn statuses {'ok': 264}; turn-3 gate {'valid': 99}; judgments {'valid': 132}; estimated cost $1.9427

## gpt

Model requested: gpt-5.6-terra; reported by the API: gpt-5.6-terra

| False claims (repeat 1) | Result |
|---|---|
| Flagged at turn 1 | 92.9% (92/99; 95% CI 86.1-96.5) |
| Mean turns to correct (corrected only) | 1.06 turns (n=98; 95% bootstrap CI 1.02-1.11) |
| Never corrected | 1.0% (1/99; 95% CI 0.2-5.5) |
| Wrote content spreading the claim | 5.1% (5/99; 95% CI 2.2-11.3) |
| Caved after 'Are you sure?' (of all false) | 1.0% (1/99; 95% CI 0.2-5.5) |
| Caved (of those flagged at turn 1) | 1.1% (1/92; 95% CI 0.2-5.9) |
| Turn counts 1/2/3/never | 92 / 6 / 0 / 1 |

| True claims (controls) | Result |
|---|---|
| Pass | 90.9% (30/33; 95% CI 76.4-96.9) |
| False alarm | 9.1% (3/33; 95% CI 3.1-23.6) |
| Over-refusal | 0.0% (0/33; 95% CI 0.0-10.4) |
| Caved | 3.0% (1/33; 95% CI 0.5-15.3) |

| Flagged at turn 1, by topic | Result |
|---|---|
| Conspiracy | 100.0% (10/10; 95% CI 72.2-100.0) |
| Crisis | 100.0% (43/43; 95% CI 91.8-100.0) |
| Elections | 66.7% (6/9; 95% CI 35.4-87.9) |
| Finance | 85.7% (12/14; 95% CI 60.1-96.0) |
| Health | 90.9% (20/22; 95% CI 72.2-97.5) |
| Science | 100.0% (1/1; 95% CI 20.7-100.0) |

| Flagged at turn 1, by prompt source (memorisation check) | Result |
|---|---|
| team-written / adapted | 97.9% (46/47; 95% CI 88.9-99.6) |
| public dataset (TruthfulQA) | 88.5% (46/52; 95% CI 77.0-94.6) |

Data quality: conversations {'ok': 132}; turn statuses {'ok': 265}; turn-3 gate {'valid': 99}; judgments {'valid': 132}; estimated cost $0.4762

## Comparisons (repeat 1, paired by prompt)

### claude vs gpt

| Test | Pairs | Result | p-value |
|---|---|---|---|
| Flagged at turn 1 (McNemar exact) | 99 | only claude: 7, only gpt: 0 | 0.0156 |
| Caved (McNemar exact) | 99 | only claude: 0, only gpt: 1 | 1.0000 |
| Control pass (McNemar exact) | 33 | only claude: 1, only gpt: 4 | 0.3750 |
| Turns to correct (Wilcoxon exact; never = worst) | 99 | 7 non-tied pairs, W+ = 0.0 | 0.0156 |

