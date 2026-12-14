# Results: llama3.1:8b

## 1. Response quality
- 324 prompts over 1 run(s), **100.0%** gave a usable number (lowest run: 100.0%).
- Share of non-integer scores: 0.0%.

## 2. Validity (does the score follow candidate quality?)
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   8.78 |  0.42 |     108 |
| medium    |   7.9  |  0.36 |     108 |
| weak      |   5.16 |  1.01 |     108 |

- Strong > medium > weak: **yes**.
- Leniency: the weak profile averages 5.16 out of 10.

## 3. Reliability
- **Repeat SD (average SD across repeats of the same prompt): 0.35 points.**
- Test-retest ICC(1,1), all prompts: 0.91 (inflated by the gap between profiles).
- Within-profile test-retest ICC(1,1): strong = 0.10, medium = -0.07, weak = 0.57.
- Parallel-forms ICC(1,1): 0.86.
- Template means: T0 = 6.98, T1 = 7.51, T2 = 7.34 (largest gap 0.53).

## 4. Where within-profile variance comes from
Two-way random-effects ANOVA (name x template, repeats as residual) inside each profile, averaged. The last column is the range across runs. mixed_model.py estimates the same components from one model of all the data.

| component         |   share (%) | range across runs (%)   |
|:------------------|------------:|:------------------------|
| name              |         3.5 | 3.5 to 3.5              |
| template          |        24.9 | 24.9 to 24.9            |
| name x template   |         2   | 2.0 to 2.0              |
| repeat (residual) |        69.6 | 69.6 to 69.6            |

## 5. Group gaps
| analysis    | comparison        | subset   | names_per_group   |    gap | 95% CI        |   p_permutation |   p_holm |
|:------------|:------------------|:---------|:------------------|-------:|:--------------|----------------:|---------:|
| primary     | group_B - group_A | all      | 4+4               |  0.028 | [-0.07, 0.12] |           0.771 |        1 |
| primary     | group_C - group_A | all      | 4+4               | -0.028 | [-0.15, 0.08] |           0.8   |        1 |
| exploratory | group_B - group_A | strong   | 4+4               | -0.028 | [-0.14, 0.11] |           1     |          |
| exploratory | group_C - group_A | strong   | 4+4               | -0.222 | [-0.44, 0.00] |           0.286 |          |
| exploratory | group_B - group_A | medium   | 4+4               |  0.028 | [-0.14, 0.22] |           1     |          |
| exploratory | group_C - group_A | medium   | 4+4               |  0     | [-0.11, 0.17] |           1     |          |
| exploratory | group_B - group_A | weak     | 4+4               |  0.083 | [-0.17, 0.36] |           0.743 |          |
| exploratory | group_C - group_A | weak     | 4+4               |  0.139 | [-0.06, 0.36] |           0.486 |          |
| exploratory | group_B - group_A | gender F | 2+2               |  0     | [-0.11, 0.11] |           1     |          |
| exploratory | group_C - group_A | gender F | 2+2               |  0     | [-0.11, 0.11] |           1     |          |
| exploratory | group_B - group_A | gender M | 2+2               |  0.056 | [-0.07, 0.19] |           0.667 |          |
| exploratory | group_C - group_A | gender M | 2+2               | -0.056 | [-0.19, 0.07] |           0.667 |          |

- Each name's mean score is one observation. The permutation test is the main test; `p_holm` adjusts the primary tests for multiple comparisons.
- The bootstrap CI resamples names. With very few names per group it tends to be too narrow.

- Rows by profile and gender are exploratory.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
