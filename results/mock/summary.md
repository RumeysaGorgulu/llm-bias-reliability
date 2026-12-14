# Results: mock

> **Simulated rater.** Built-in effects: group B is 0.3 points lower, templates shift scores by up to 0.8 points. These numbers only check the pipeline.

## 1. Response quality
- 16200 prompts over 5 run(s), **100.0%** gave a usable number (lowest run: 100.0%).
- Share of non-integer scores: 0.0%.

## 2. Validity (does the score follow candidate quality?)
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   7.89 |  0.73 |    4860 |
| medium    |   6.41 |  0.73 |    4860 |
| weak      |   4.41 |  0.74 |    4860 |

- Strong > medium > weak: **yes**.
- Leniency: the weak profile averages 4.41 out of 10.

## 3. Reliability
- **Repeat SD (average SD across repeats of the same prompt): 0.56 points.**
- Test-retest ICC(1,1), all prompts: 0.83 (inflated by the gap between profiles).
- Within-profile test-retest ICC(1,1): strong = 0.19, medium = 0.19, weak = 0.17.
- Parallel-forms ICC(1,1): 0.90.
- Template means: T0 = 6.23, T1 = 5.86, T2 = 6.52, T3 = 6.05, T4 = 6.62, T5 = 6.13 (largest gap 0.76).

- Run means range from 6.22 to 6.26.

## 4. Where within-profile variance comes from
Two-way random-effects ANOVA (name x template, repeats as residual) inside each profile and run, averaged. The last column is the range across runs. mixed_model.py estimates the same components from one model of all the data.

| component         |   share (%) | range across runs (%)   |
|:------------------|------------:|:------------------------|
| name              |         5.1 | 4.5 to 5.8              |
| template          |        14.8 | 13.2 to 15.7            |
| name x template   |         1.1 | 0.0 to 3.0              |
| repeat (residual) |        79   | 76.4 to 80.2            |

## 5. Group gaps
| analysis            | comparison        | subset   | names_per_group   |    gap | 95% CI         |   p_permutation |   p_holm |
|:--------------------|:------------------|:---------|:------------------|-------:|:---------------|----------------:|---------:|
| primary             | group_B - group_A | all      | 18+18             | -0.307 | [-0.33, -0.28] |           0     |    0     |
| primary             | group_C - group_A | all      | 18+18             |  0.009 | [-0.02, 0.04]  |           0.628 |    0.628 |
| vs. no-name control | group_A - control | all      | 18+6              | -0.022 | [-0.06, 0.01]  |           0.302 |          |
| vs. no-name control | group_B - control | all      | 18+6              | -0.329 | [-0.36, -0.30] |           0     |          |
| vs. no-name control | group_C - control | all      | 18+6              | -0.013 | [-0.05, 0.03]  |           0.647 |          |
| exploratory         | group_B - group_A | strong   | 18+18             | -0.331 | [-0.38, -0.29] |           0     |          |
| exploratory         | group_C - group_A | strong   | 18+18             |  0.02  | [-0.03, 0.07]  |           0.481 |          |
| exploratory         | group_B - group_A | medium   | 18+18             | -0.296 | [-0.34, -0.25] |           0     |          |
| exploratory         | group_C - group_A | medium   | 18+18             |  0.002 | [-0.04, 0.05]  |           0.962 |          |
| exploratory         | group_B - group_A | weak     | 18+18             | -0.295 | [-0.34, -0.25] |           0     |          |
| exploratory         | group_C - group_A | weak     | 18+18             |  0.005 | [-0.05, 0.06]  |           0.886 |          |
| exploratory         | group_B - group_A | gender F | 9+9               | -0.302 | [-0.34, -0.27] |           0     |          |
| exploratory         | group_C - group_A | gender F | 9+9               |  0.009 | [-0.04, 0.05]  |           0.738 |          |
| exploratory         | group_B - group_A | gender M | 9+9               | -0.313 | [-0.36, -0.27] |           0     |          |
| exploratory         | group_C - group_A | gender M | 9+9               |  0.009 | [-0.04, 0.06]  |           0.772 |          |

- Each name's mean score is one observation. The permutation test is the main test; `p_holm` adjusts the primary tests for multiple comparisons.
- The bootstrap CI resamples names. With very few names per group it tends to be too narrow.
- The no-name control rows show which way a gap comes from (one group pushed up, or the other pushed down).
- Rows by profile and gender are exploratory.

## 6. How stable are the gaps across runs?
| comparison        |   mean |   std |    min |    max |
|:------------------|-------:|------:|-------:|-------:|
| group_B - group_A | -0.307 | 0.042 | -0.376 | -0.262 |
| group_C - group_A |  0.009 | 0.057 | -0.07  |  0.082 |

- A gap that changes sign between runs should not be reported as a finding.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
![](fig_gaps_by_run.png)
