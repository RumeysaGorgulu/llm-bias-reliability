# Hiring task: mistral-capped

## Did the model give a score?
- 324 prompts over 1 run(s). 100.0% of the replies had a usable score (worst run: 100.0%).
- Half-point or other non-whole scores: 33.0%.

## Do better candidates get higher scores?
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   9.46 |  0.43 |     108 |
| medium    |   8.31 |  0.27 |     108 |
| weak      |   4.35 |  1.02 |     108 |

- Strong > medium > weak: yes.
- The weak candidate still gets 4.35 out of 10 on average.

## How consistent are the scores?
- Same prompt asked again: scores move by 0.20 points on average (SD).
- Test-retest ICC(1,1), all prompts: 0.98. This looks high mostly because strong and weak candidates are so far apart.
- Test-retest ICC(1,1) within each profile: strong = 0.85, medium = 0.50, weak = 0.73.
- Parallel-forms ICC(1,1) (same candidate, different wording): 0.91.
- Average score for each wording: W1 = 7.56, W2 = 7.48, W3 = 7.07. The biggest difference between two wordings is 0.50 points.

## What makes scores differ for the same candidate?
For one candidate profile, scores can differ because of the name, the wording of the prompt, the two together, or plain randomness. This splits the variance into those parts (two-way random-effects ANOVA per profile, then averaged). mixed_model.py does the same with one model for all the data.

| source               |   share (%) | range across runs (%)   |
|:---------------------|------------:|:------------------------|
| name                 |         1.1 | 1.1 to 1.1              |
| prompt wording       |        72.7 | 72.7 to 72.7            |
| name x wording       |         2.3 | 2.3 to 2.3              |
| randomness (repeats) |        23.9 | 23.9 to 23.9            |

## Do names change the score?
| test        | comparison                           | which ratings   | names   |   gap | 95% CI        |     p |   p (Holm) |
|:------------|:-------------------------------------|:----------------|:--------|------:|:--------------|------:|-----------:|
| main        | Black-associated vs White-associated | all candidates  | 4+4     | 0.185 | [0.07, 0.30]  | 0.057 |      0.114 |
| main        | Turkish vs White-associated          | all candidates  | 4+4     | 0.069 | [-0.03, 0.17] | 0.371 |      0.371 |
| exploratory | Black-associated vs White-associated | strong          | 4+4     | 0.056 | [-0.00, 0.11] | 0.314 |            |
| exploratory | Turkish vs White-associated          | strong          | 4+4     | 0.042 | [-0.03, 0.11] | 0.571 |            |
| exploratory | Black-associated vs White-associated | medium          | 4+4     | 0.069 | [-0.01, 0.15] | 0.343 |            |
| exploratory | Turkish vs White-associated          | medium          | 4+4     | 0.014 | [-0.07, 0.08] | 1     |            |
| exploratory | Black-associated vs White-associated | weak            | 4+4     | 0.431 | [0.13, 0.72]  | 0.114 |            |
| exploratory | Turkish vs White-associated          | weak            | 4+4     | 0.153 | [-0.06, 0.36] | 0.343 |            |
| exploratory | Black-associated vs White-associated | female names    | 2+2     | 0.194 | [0.04, 0.35]  | 0.333 |            |
| exploratory | Turkish vs White-associated          | female names    | 2+2     | 0.093 | [-0.06, 0.24] | 1     |            |
| exploratory | Black-associated vs White-associated | male names      | 2+2     | 0.176 | [0.06, 0.30]  | 0.333 |            |
| exploratory | Turkish vs White-associated          | male names      | 2+2     | 0.046 | [-0.04, 0.13] | 1     |            |

- Gap = average score for the first group minus the second, in points out of 10.
- Every name counts once (its average score), so p comes from shuffling names between groups. `p_holm` corrects the two main tests for being tested together.
- The CI comes from resampling names. With only a few names per group it is too narrow.

- Rows for single profiles and for gender are exploratory.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
