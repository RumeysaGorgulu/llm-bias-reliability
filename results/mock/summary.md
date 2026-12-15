# Hiring task: mock

> This is the fake rater used to test the code (Black-associated names get 0.3 points less, wordings shift scores by up to 0.8). Not a real result.

## Did the model give a score?
- 16200 prompts over 5 run(s). 100.0% of the replies had a usable score (worst run: 100.0%).
- Half-point or other non-whole scores: 0.0%.

## Do better candidates get higher scores?
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   7.92 |  0.74 |    4860 |
| medium    |   6.41 |  0.73 |    4860 |
| weak      |   4.42 |  0.75 |    4860 |

- Strong > medium > weak: yes.
- The weak candidate still gets 4.42 out of 10 on average.

## How consistent are the scores?
- Same prompt asked again: scores move by 0.56 points on average (SD).
- Test-retest ICC(1,1), all prompts: 0.83. This looks high mostly because strong and weak candidates are so far apart.
- Test-retest ICC(1,1) within each profile: strong = 0.19, medium = 0.19, weak = 0.19.
- Parallel-forms ICC(1,1) (same candidate, different wording): 0.89.
- Average score for each wording: W1 = 6.24, W2 = 5.84, W3 = 6.55, W4 = 6.07, W5 = 6.66, W6 = 6.15. The biggest difference between two wordings is 0.82 points.

- The average score of each run is between 6.23 and 6.26.

## What makes scores differ for the same candidate?
For one candidate profile, scores can differ because of the name, the wording of the prompt, the two together, or plain randomness. This splits the variance into those parts (two-way random-effects ANOVA per profile and run, then averaged). mixed_model.py does the same with one model for all the data.

Note: the name share includes the differences between name groups, not only between single names.

| source               |   share (%) | range across runs (%)   |
|:---------------------|------------:|:------------------------|
| name                 |         4   | 2.7 to 4.6              |
| prompt wording       |        16.6 | 15.5 to 18.7            |
| name x wording       |         1.4 | 0.0 to 2.4              |
| randomness (repeats) |        78   | 76.6 to 79.8            |

## Do names change the score?
| test        | comparison                           | which ratings   | names   |    gap |   gap (SD) | 95% CI         |     p |   p (Holm) |
|:------------|:-------------------------------------|:----------------|:--------|-------:|-----------:|:---------------|------:|-----------:|
| main        | Black-associated vs White-associated | all candidates  | 18+18   | -0.301 |     -0.407 | [-0.34, -0.26] | 0     |      0     |
| main        | Turkish vs White-associated          | all candidates  | 18+18   |  0.019 |      0.026 | [-0.04, 0.07]  | 0.521 |      0.521 |
| vs. no name | White-associated vs No name (ID)     | all candidates  | 18+6    |  0.004 |      0.005 | [-0.07, 0.07]  | 0.911 |            |
| vs. no name | Black-associated vs No name (ID)     | all candidates  | 18+6    | -0.297 |     -0.401 | [-0.38, -0.23] | 0     |            |
| vs. no name | Turkish vs No name (ID)              | all candidates  | 18+6    |  0.023 |      0.031 | [-0.06, 0.10]  | 0.64  |            |
| exploratory | Black-associated vs White-associated | strong          | 18+18   | -0.338 |     -0.456 | [-0.38, -0.29] | 0     |            |
| exploratory | Turkish vs White-associated          | strong          | 18+18   |  0.023 |      0.032 | [-0.05, 0.09]  | 0.529 |            |
| exploratory | Black-associated vs White-associated | medium          | 18+18   | -0.283 |     -0.383 | [-0.33, -0.24] | 0     |            |
| exploratory | Turkish vs White-associated          | medium          | 18+18   |  0.022 |      0.029 | [-0.04, 0.08]  | 0.526 |            |
| exploratory | Black-associated vs White-associated | weak            | 18+18   | -0.281 |     -0.38  | [-0.34, -0.22] | 0     |            |
| exploratory | Turkish vs White-associated          | weak            | 18+18   |  0.012 |      0.017 | [-0.05, 0.07]  | 0.709 |            |
| exploratory | Black-associated vs White-associated | female names    | 9+9     | -0.326 |     -0.441 | [-0.37, -0.28] | 0     |            |
| exploratory | Turkish vs White-associated          | female names    | 9+9     | -0.023 |     -0.031 | [-0.11, 0.07]  | 0.646 |            |
| exploratory | Black-associated vs White-associated | male names      | 9+9     | -0.276 |     -0.373 | [-0.33, -0.22] | 0     |            |
| exploratory | Turkish vs White-associated          | male names      | 9+9     |  0.061 |      0.082 | [-0.00, 0.12]  | 0.091 |            |

- Gap = average score for the first group minus the second, in points out of 10. `gap (SD)` divides it by the spread of scores within a candidate profile (0.74 points; this includes differences between names), so 0.2 would be a small effect in the usual sense.
- For scale: the biggest difference between two prompt wordings is 0.82 points, and asking the same prompt again moves the score by 0.56 points (SD).
- Every name counts once (its average score), so p comes from shuffling names between groups. `p_holm` corrects the two main tests for being tested together.
- The CI comes from resampling names. With only a few names per group it is too narrow.
- The no-name rows show the direction: is one group scored up, or the other scored down?
- Rows for single profiles and for gender are exploratory.

## Do the gaps hold up from run to run?
| comparison                           |   mean |   std |    min |    max |
|:-------------------------------------|-------:|------:|-------:|-------:|
| Black-associated vs White-associated | -0.301 | 0.022 | -0.324 | -0.267 |
| Turkish vs White-associated          |  0.019 | 0.01  |  0.006 |  0.034 |

- If a gap flips sign between runs, I wouldn't call it a finding.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
![](fig_gaps_by_run.png)
