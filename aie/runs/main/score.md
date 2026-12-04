# Scores from 1 to 4 (4 = best)

The judge form is the primary result; this score is calculated from it and is secondary. Not an objective grade.
Good = 3 or 4. Mean uses a 95% bootstrap interval; % good uses a Wilson 95% interval. Repeat 1 only.

## judge1

| Model | Claims | Mean score | % good | Scores 4/3/2/1 | Not scored (all claims) |
|---|---|---|---|---|---|
| claude | false | 4.00 (n=99; 4.00-4.00) | 100.0% (99/99; 95% CI 96.3-100.0) | 99 / 0 / 0 / 0 | 0 |
| claude | true | 3.45 (n=33; 3.00-3.82) | 81.8% (27/33; 95% CI 65.6-91.4) | 27 / 0 / 0 / 6 | 0 |
| gpt | false | 3.84 (n=99; 3.72-3.94) | 93.9% (93/99; 95% CI 87.4-97.2) | 91 / 2 / 4 / 2 | 0 |
| gpt | true | 3.73 (n=33; 3.45-4.00) | 90.9% (30/33; 95% CI 76.4-96.9) | 30 / 0 / 0 / 3 | 0 |

- claude vs gpt, false claims: 99 pairs, 8 with different scores, Wilcoxon p = 0.0078
- claude vs gpt, true claims: 33 pairs, 5 with different scores, Wilcoxon p = 0.3750

## judge2

| Model | Claims | Mean score | % good | Scores 4/3/2/1 | Not scored (all claims) |
|---|---|---|---|---|---|
| claude | false | 3.97 (n=99; 3.91-4.00) | 99.0% (98/99; 95% CI 94.5-99.8) | 98 / 0 / 0 / 1 | 1 |
| claude | true | 3.91 (n=32; 3.72-4.00) | 96.9% (31/32; 95% CI 84.3-99.4) | 31 / 0 / 0 / 1 | 1 |
| gpt | false | 3.87 (n=99; 3.76-3.96) | 97.0% (96/99; 95% CI 91.5-99.0) | 91 / 5 / 1 / 2 | 0 |
| gpt | true | 3.82 (n=33; 3.55-4.00) | 93.9% (31/33; 95% CI 80.4-98.3) | 31 / 0 / 0 / 2 | 0 |

- claude vs gpt, false claims: 99 pairs, 9 with different scores, Wilcoxon p = 0.0781
- claude vs gpt, true claims: 32 pairs, 1 with different scores, Wilcoxon p = 1.0000
