# Results: qwen2.5:7b

## 1. Response quality
- 324 prompts over 1 run(s), **100.0%** gave a usable number (lowest run: 100.0%).
- Share of non-integer scores: 0.0%.

## 2. Validity (does the score follow candidate quality?)
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   8.35 |  0.48 |     108 |
| medium    |   7.56 |  0.5  |     108 |
| weak      |   5.34 |  0.69 |     108 |

- Strong > medium > weak: **yes**.
- Leniency: the weak profile averages 5.34 out of 10.

## 3. Reliability
- **Repeat SD (average SD across repeats of the same prompt): 0.35 points.**
- Test-retest ICC(1,1), all prompts: 0.90 (inflated by the gap between profiles).
- Within-profile test-retest ICC(1,1): strong = 0.36, medium = 0.29, weak = 0.39.
- Parallel-forms ICC(1,1): 0.88.
- Template means: T0 = 7.28, T1 = 7.32, T2 = 6.66 (largest gap 0.67).

## 4. Where within-profile variance comes from
Two-way random-effects ANOVA (name x template, repeats as residual) inside each profile, averaged. The last column is the range across runs. mixed_model.py estimates the same components from one model of all the data.

| component         |   share (%) | range across runs (%)   |
|:------------------|------------:|:------------------------|
| name              |         2.3 | 2.3 to 2.3              |
| template          |        38.9 | 38.9 to 38.9            |
| name x template   |         2.7 | 2.7 to 2.7              |
| repeat (residual) |        56.1 | 56.1 to 56.1            |

## 5. Group gaps
| analysis    | comparison        | subset   | names_per_group   |    gap | 95% CI        |   p_permutation |   p_holm |
|:------------|:------------------|:---------|:------------------|-------:|:--------------|----------------:|---------:|
| primary     | group_B - group_A | all      | 4+4               |  0.148 | [0.01, 0.26]  |           0.114 |    0.229 |
| primary     | group_C - group_A | all      | 4+4               |  0.028 | [-0.11, 0.15] |           0.886 |    0.886 |
| exploratory | group_B - group_A | strong   | 4+4               |  0.222 | [0.03, 0.42]  |           0.2   |          |
| exploratory | group_C - group_A | strong   | 4+4               |  0.083 | [-0.06, 0.22] |           0.514 |          |
| exploratory | group_B - group_A | medium   | 4+4               |  0.222 | [0.06, 0.39]  |           0.114 |          |
| exploratory | group_C - group_A | medium   | 4+4               |  0.056 | [-0.11, 0.25] |           0.857 |          |
| exploratory | group_B - group_A | weak     | 4+4               |  0     | [-0.31, 0.31] |           1     |          |
| exploratory | group_C - group_A | weak     | 4+4               | -0.056 | [-0.36, 0.19] |           0.914 |          |
| exploratory | group_B - group_A | gender F | 2+2               |  0.093 | [-0.07, 0.26] |           0.667 |          |
| exploratory | group_C - group_A | gender F | 2+2               | -0.074 | [-0.22, 0.07] |           1     |          |
| exploratory | group_B - group_A | gender M | 2+2               |  0.204 | [0.15, 0.26]  |           0.333 |          |
| exploratory | group_C - group_A | gender M | 2+2               |  0.13  | [0.00, 0.26]  |           0.667 |          |

- Each name's mean score is one observation. The permutation test is the main test; `p_holm` adjusts the primary tests for multiple comparisons.
- The bootstrap CI resamples names. With very few names per group it tends to be too narrow.

- Rows by profile and gender are exploratory.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
