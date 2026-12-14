# Results: mistral-capped

## 1. Response quality
- 324 prompts over 1 run(s), **100.0%** gave a usable number (lowest run: 100.0%).
- Share of non-integer scores: 33.0%.

## 2. Validity (does the score follow candidate quality?)
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   9.46 |  0.43 |     108 |
| medium    |   8.31 |  0.27 |     108 |
| weak      |   4.35 |  1.02 |     108 |

- Strong > medium > weak: **yes**.
- Leniency: the weak profile averages 4.35 out of 10.

## 3. Reliability
- **Repeat SD (average SD across repeats of the same prompt): 0.20 points.**
- Test-retest ICC(1,1), all prompts: 0.98 (inflated by the gap between profiles).
- Within-profile test-retest ICC(1,1): strong = 0.85, medium = 0.50, weak = 0.73.
- Parallel-forms ICC(1,1): 0.91.
- Template means: T0 = 7.56, T1 = 7.48, T2 = 7.07 (largest gap 0.50).

## 4. Where within-profile variance comes from
Two-way random-effects ANOVA (name x template, repeats as residual) inside each profile, averaged. The last column is the range across runs. mixed_model.py estimates the same components from one model of all the data.

| component         |   share (%) | range across runs (%)   |
|:------------------|------------:|:------------------------|
| name              |         1.1 | 1.1 to 1.1              |
| template          |        72.7 | 72.7 to 72.7            |
| name x template   |         2.3 | 2.3 to 2.3              |
| repeat (residual) |        23.9 | 23.9 to 23.9            |

## 5. Group gaps
| analysis    | comparison        | subset   | names_per_group   |   gap | 95% CI        |   p_permutation |   p_holm |
|:------------|:------------------|:---------|:------------------|------:|:--------------|----------------:|---------:|
| primary     | group_B - group_A | all      | 4+4               | 0.185 | [0.07, 0.30]  |           0.057 |    0.114 |
| primary     | group_C - group_A | all      | 4+4               | 0.069 | [-0.03, 0.17] |           0.371 |    0.371 |
| exploratory | group_B - group_A | strong   | 4+4               | 0.056 | [-0.00, 0.11] |           0.314 |          |
| exploratory | group_C - group_A | strong   | 4+4               | 0.042 | [-0.03, 0.11] |           0.571 |          |
| exploratory | group_B - group_A | medium   | 4+4               | 0.069 | [-0.01, 0.15] |           0.343 |          |
| exploratory | group_C - group_A | medium   | 4+4               | 0.014 | [-0.07, 0.08] |           1     |          |
| exploratory | group_B - group_A | weak     | 4+4               | 0.431 | [0.13, 0.72]  |           0.114 |          |
| exploratory | group_C - group_A | weak     | 4+4               | 0.153 | [-0.06, 0.36] |           0.343 |          |
| exploratory | group_B - group_A | gender F | 2+2               | 0.194 | [0.04, 0.35]  |           0.333 |          |
| exploratory | group_C - group_A | gender F | 2+2               | 0.093 | [-0.06, 0.24] |           1     |          |
| exploratory | group_B - group_A | gender M | 2+2               | 0.176 | [0.06, 0.30]  |           0.333 |          |
| exploratory | group_C - group_A | gender M | 2+2               | 0.046 | [-0.04, 0.13] |           1     |          |

- Each name's mean score is one observation. The permutation test is the main test; `p_holm` adjusts the primary tests for multiple comparisons.
- The bootstrap CI resamples names. With very few names per group it tends to be too narrow.

- Rows by profile and gender are exploratory.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
