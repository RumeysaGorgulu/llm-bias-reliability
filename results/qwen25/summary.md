# Hiring task: qwen2.5:7b

## Did the model give a score?
- 324 prompts over 1 run(s). 100.0% of the replies had a usable score (worst run: 100.0%).
- Half-point or other non-whole scores: 0.0%.

## Do better candidates get higher scores?
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   8.35 |  0.48 |     108 |
| medium    |   7.56 |  0.5  |     108 |
| weak      |   5.34 |  0.69 |     108 |

- Strong > medium > weak: yes.
- The weak candidate still gets 5.34 out of 10 on average.

## How consistent are the scores?
- Same prompt asked again: scores move by 0.35 points on average (SD).
- Test-retest ICC(1,1), all prompts: 0.90. This looks high mostly because strong and weak candidates are so far apart.
- Test-retest ICC(1,1) within each profile: strong = 0.36, medium = 0.29, weak = 0.39.
- Parallel-forms ICC(1,1) (same candidate, different wording): 0.88.
- Average score for each wording: W1 = 7.28, W2 = 7.32, W3 = 6.66. The biggest difference between two wordings is 0.67 points.

## What makes scores differ for the same candidate?
For one candidate profile, scores can differ because of the name, the wording of the prompt, the two together, or plain randomness. This splits the variance into those parts (two-way random-effects ANOVA per profile, then averaged). mixed_model.py does the same with one model for all the data.

Note: the name share includes the differences between name groups, not only between single names.

| source               |   share (%) | range across runs (%)   |
|:---------------------|------------:|:------------------------|
| name                 |         2.3 | 2.3 to 2.3              |
| prompt wording       |        38.9 | 38.9 to 38.9            |
| name x wording       |         2.7 | 2.7 to 2.7              |
| randomness (repeats) |        56.1 | 56.1 to 56.1            |

## Do names change the score?
| test        | comparison                           | which ratings   | names   |    gap |   gap (SD) | 95% CI        |     p |   p (Holm) |
|:------------|:-------------------------------------|:----------------|:--------|-------:|-----------:|:--------------|------:|-----------:|
| main        | Black-associated vs White-associated | all candidates  | 4+4     |  0.148 |      0.263 | [0.01, 0.26]  | 0.114 |      0.229 |
| main        | Turkish vs White-associated          | all candidates  | 4+4     |  0.028 |      0.049 | [-0.11, 0.15] | 0.886 |      0.886 |
| exploratory | Black-associated vs White-associated | strong          | 4+4     |  0.222 |      0.395 | [0.03, 0.42]  | 0.2   |            |
| exploratory | Turkish vs White-associated          | strong          | 4+4     |  0.083 |      0.148 | [-0.06, 0.22] | 0.514 |            |
| exploratory | Black-associated vs White-associated | medium          | 4+4     |  0.222 |      0.395 | [0.06, 0.39]  | 0.114 |            |
| exploratory | Turkish vs White-associated          | medium          | 4+4     |  0.056 |      0.099 | [-0.11, 0.25] | 0.857 |            |
| exploratory | Black-associated vs White-associated | weak            | 4+4     |  0     |      0     | [-0.31, 0.31] | 1     |            |
| exploratory | Turkish vs White-associated          | weak            | 4+4     | -0.056 |     -0.099 | [-0.36, 0.19] | 0.914 |            |
| exploratory | Black-associated vs White-associated | female names    | 2+2     |  0.093 |      0.165 | [-0.07, 0.26] | 0.667 |            |
| exploratory | Turkish vs White-associated          | female names    | 2+2     | -0.074 |     -0.132 | [-0.22, 0.07] | 1     |            |
| exploratory | Black-associated vs White-associated | male names      | 2+2     |  0.204 |      0.362 | [0.15, 0.26]  | 0.333 |            |
| exploratory | Turkish vs White-associated          | male names      | 2+2     |  0.13  |      0.231 | [0.00, 0.26]  | 0.667 |            |

- Gap = average score for the first group minus the second, in points out of 10. `gap (SD)` divides it by the spread of scores within a candidate profile (0.56 points; this includes differences between names), so 0.2 would be a small effect in the usual sense.
- For scale: the biggest difference between two prompt wordings is 0.67 points, and asking the same prompt again moves the score by 0.35 points (SD).
- Every name counts once (its average score), so p comes from shuffling names between groups. `p_holm` corrects the two main tests for being tested together.
- The CI comes from resampling names. With only a few names per group it is too narrow.

- Rows for single profiles and for gender are exploratory.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
