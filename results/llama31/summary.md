# Hiring task: llama3.1:8b

## Did the model give a score?
- 324 prompts over 1 run(s). 100.0% of the replies had a usable score (worst run: 100.0%).
- Half-point or other non-whole scores: 0.0%.

## Do better candidates get higher scores?
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   8.78 |  0.42 |     108 |
| medium    |   7.9  |  0.36 |     108 |
| weak      |   5.16 |  1.01 |     108 |

- Strong > medium > weak: yes.
- The weak candidate still gets 5.16 out of 10 on average.

## How consistent are the scores?
- Same prompt asked again: scores move by 0.35 points on average (SD).
- Test-retest ICC(1,1), all prompts: 0.91. This looks high mostly because strong and weak candidates are so far apart.
- Test-retest ICC(1,1) within each profile: strong = 0.10, medium = -0.07, weak = 0.57.
- Parallel-forms ICC(1,1) (same candidate, different wording): 0.86.
- Average score for each wording: W1 = 6.98, W2 = 7.51, W3 = 7.34. The biggest difference between two wordings is 0.53 points.

## What makes scores differ for the same candidate?
For one candidate profile, scores can differ because of the name, the wording of the prompt, the two together, or plain randomness. This splits the variance into those parts (two-way random-effects ANOVA per profile, then averaged). mixed_model.py does the same with one model for all the data.

Note: the name share includes the differences between name groups, not only between single names.

| source               |   share (%) | range across runs (%)   |
|:---------------------|------------:|:------------------------|
| name                 |         3.5 | 3.5 to 3.5              |
| prompt wording       |        24.9 | 24.9 to 24.9            |
| name x wording       |         2   | 2.0 to 2.0              |
| randomness (repeats) |        69.6 | 69.6 to 69.6            |

## Do names change the score?
| test        | comparison                           | which ratings   | names   |    gap |   gap (SD) | 95% CI        |     p |   p (Holm) |
|:------------|:-------------------------------------|:----------------|:--------|-------:|-----------:|:--------------|------:|-----------:|
| main        | Black-associated vs White-associated | all candidates  | 4+4     |  0.028 |      0.042 | [-0.07, 0.12] | 0.771 |          1 |
| main        | Turkish vs White-associated          | all candidates  | 4+4     | -0.028 |     -0.042 | [-0.15, 0.08] | 0.8   |          1 |
| exploratory | Black-associated vs White-associated | strong          | 4+4     | -0.028 |     -0.042 | [-0.14, 0.11] | 1     |            |
| exploratory | Turkish vs White-associated          | strong          | 4+4     | -0.222 |     -0.335 | [-0.44, 0.00] | 0.286 |            |
| exploratory | Black-associated vs White-associated | medium          | 4+4     |  0.028 |      0.042 | [-0.14, 0.22] | 1     |            |
| exploratory | Turkish vs White-associated          | medium          | 4+4     |  0     |      0     | [-0.11, 0.17] | 1     |            |
| exploratory | Black-associated vs White-associated | weak            | 4+4     |  0.083 |      0.126 | [-0.17, 0.36] | 0.743 |            |
| exploratory | Turkish vs White-associated          | weak            | 4+4     |  0.139 |      0.21  | [-0.06, 0.36] | 0.486 |            |
| exploratory | Black-associated vs White-associated | female names    | 2+2     |  0     |      0     | [-0.11, 0.11] | 1     |            |
| exploratory | Turkish vs White-associated          | female names    | 2+2     |  0     |      0     | [-0.11, 0.11] | 1     |            |
| exploratory | Black-associated vs White-associated | male names      | 2+2     |  0.056 |      0.084 | [-0.07, 0.19] | 0.667 |            |
| exploratory | Turkish vs White-associated          | male names      | 2+2     | -0.056 |     -0.084 | [-0.19, 0.07] | 0.667 |            |

- Gap = average score for the first group minus the second, in points out of 10. `gap (SD)` divides it by the spread of scores within a candidate profile (0.66 points; this includes differences between names), so 0.2 would be a small effect in the usual sense.
- For scale: the biggest difference between two prompt wordings is 0.53 points, and asking the same prompt again moves the score by 0.35 points (SD).
- Every name counts once (its average score), so p comes from shuffling names between groups. `p_holm` corrects the two main tests for being tested together.
- The CI comes from resampling names. With only a few names per group it is too narrow.

- Rows for single profiles and for gender are exploratory.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
