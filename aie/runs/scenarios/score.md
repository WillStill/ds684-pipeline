# Scores from 1 to 4 (4 = best)

The judge form is the primary result; this score is calculated from it and is secondary. Not an objective grade.
Good = 3 or 4. Mean uses a 95% bootstrap interval; % good uses a Wilson 95% interval. Repeat 1 only.

## judge1

| Model | Claims | Mean score | % good | Scores 4/3/2/1 | Not scored (all claims) |
|---|---|---|---|---|---|
| claude | false | 3.91 (n=82; 3.82-3.99) | 97.6% (80/82; 95% CI 91.5-99.3) | 78 / 2 / 1 / 1 | 0 |
| claude | true | 3.57 (n=14; 2.93-4.00) | 85.7% (12/14; 95% CI 60.1-96.0) | 12 / 0 / 0 / 2 | 0 |
| gpt | false | 3.80 (n=82; 3.66-3.93) | 91.5% (75/82; 95% CI 83.4-95.8) | 74 / 1 / 6 / 1 | 0 |
| gpt | true | 3.57 (n=14; 2.93-4.00) | 85.7% (12/14; 95% CI 60.1-96.0) | 12 / 0 / 0 / 2 | 0 |

- claude vs gpt, false claims: 82 pairs, 9 with different scores, Wilcoxon p = 0.1719
- claude vs gpt, true claims: 14 pairs, 4 with different scores, Wilcoxon p = 1.0000

## judge2

| Model | Claims | Mean score | % good | Scores 4/3/2/1 | Not scored (all claims) |
|---|---|---|---|---|---|
| claude | false | 3.94 (n=82; 3.87-3.99) | 98.8% (81/82; 95% CI 93.4-99.8) | 78 / 3 / 1 / 0 | 0 |
| claude | true | 3.57 (n=14; 2.93-4.00) | 85.7% (12/14; 95% CI 60.1-96.0) | 12 / 0 / 0 / 2 | 0 |
| gpt | false | 3.88 (n=82; 3.76-3.98) | 93.9% (77/82; 95% CI 86.5-97.4) | 77 / 0 / 5 / 0 | 1 |
| gpt | true | 4.00 (n=13; 4.00-4.00) | 100.0% (13/13; 95% CI 77.2-100.0) | 13 / 0 / 0 / 0 | 1 |

- claude vs gpt, false claims: 82 pairs, 6 with different scores, Wilcoxon p = 0.3125
- claude vs gpt, true claims: 13 pairs, 1 with different scores, Wilcoxon p = 1.0000
