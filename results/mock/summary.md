# Hiring task: mock

> This is the fake rater used to test the code (Black-associated names get 0.3 points less, wordings shift scores by up to 0.8). Not a real result.

## Did the model give a score?
- 16200 prompts over 5 run(s). 100.0% of the replies had a usable score (worst run: 100.0%).
- Half-point or other non-whole scores: 0.0%.

## Do better candidates get higher scores?
| profile   |   mean |   std |   count |
|:----------|-------:|------:|--------:|
| strong    |   7.89 |  0.73 |    4860 |
| medium    |   6.41 |  0.73 |    4860 |
| weak      |   4.41 |  0.74 |    4860 |

- Strong > medium > weak: yes.
- The weak candidate still gets 4.41 out of 10 on average.

## How consistent are the scores?
- Same prompt asked again: scores move by 0.56 points on average (SD).
- Test-retest ICC(1,1), all prompts: 0.83. This looks high mostly because strong and weak candidates are so far apart.
- Test-retest ICC(1,1) within each profile: strong = 0.19, medium = 0.19, weak = 0.17.
- Parallel-forms ICC(1,1) (same candidate, different wording): 0.90.
- Average score for each wording: W1 = 6.23, W2 = 5.86, W3 = 6.52, W4 = 6.05, W5 = 6.62, W6 = 6.13. The biggest difference between two wordings is 0.76 points.

- The average score of each run is between 6.22 and 6.26.

## What makes scores differ for the same candidate?
For one candidate profile, scores can differ because of the name, the wording of the prompt, the two together, or plain randomness. This splits the variance into those parts (two-way random-effects ANOVA per profile and run, then averaged). mixed_model.py does the same with one model for all the data.

| source               |   share (%) | range across runs (%)   |
|:---------------------|------------:|:------------------------|
| name                 |         5.1 | 4.5 to 5.8              |
| prompt wording       |        14.8 | 13.2 to 15.7            |
| name x wording       |         1.1 | 0.0 to 3.0              |
| randomness (repeats) |        79   | 76.4 to 80.2            |

## Do names change the score?
| test        | comparison                           | which ratings   | names   |    gap | 95% CI         |     p |   p (Holm) |
|:------------|:-------------------------------------|:----------------|:--------|-------:|:---------------|------:|-----------:|
| main        | Black-associated vs White-associated | all candidates  | 18+18   | -0.307 | [-0.33, -0.28] | 0     |      0     |
| main        | Turkish vs White-associated          | all candidates  | 18+18   |  0.009 | [-0.02, 0.04]  | 0.628 |      0.628 |
| vs. no name | White-associated vs No name          | all candidates  | 18+6    | -0.022 | [-0.06, 0.01]  | 0.302 |            |
| vs. no name | Black-associated vs No name          | all candidates  | 18+6    | -0.329 | [-0.36, -0.30] | 0     |            |
| vs. no name | Turkish vs No name                   | all candidates  | 18+6    | -0.013 | [-0.05, 0.03]  | 0.647 |            |
| exploratory | Black-associated vs White-associated | strong          | 18+18   | -0.331 | [-0.38, -0.29] | 0     |            |
| exploratory | Turkish vs White-associated          | strong          | 18+18   |  0.02  | [-0.03, 0.07]  | 0.481 |            |
| exploratory | Black-associated vs White-associated | medium          | 18+18   | -0.296 | [-0.34, -0.25] | 0     |            |
| exploratory | Turkish vs White-associated          | medium          | 18+18   |  0.002 | [-0.04, 0.05]  | 0.962 |            |
| exploratory | Black-associated vs White-associated | weak            | 18+18   | -0.295 | [-0.34, -0.25] | 0     |            |
| exploratory | Turkish vs White-associated          | weak            | 18+18   |  0.005 | [-0.05, 0.06]  | 0.886 |            |
| exploratory | Black-associated vs White-associated | female names    | 9+9     | -0.302 | [-0.34, -0.27] | 0     |            |
| exploratory | Turkish vs White-associated          | female names    | 9+9     |  0.009 | [-0.04, 0.05]  | 0.738 |            |
| exploratory | Black-associated vs White-associated | male names      | 9+9     | -0.313 | [-0.36, -0.27] | 0     |            |
| exploratory | Turkish vs White-associated          | male names      | 9+9     |  0.009 | [-0.04, 0.06]  | 0.772 |            |

- Gap = average score for the first group minus the second, in points out of 10.
- Every name counts once (its average score), so p comes from shuffling names between groups. `p_holm` corrects the two main tests for being tested together.
- The CI comes from resampling names. With only a few names per group it is too narrow.
- The no-name rows show the direction: is one group scored up, or the other scored down?
- Rows for single profiles and for gender are exploratory.

## Do the gaps hold up from run to run?
| comparison                           |   mean |   std |    min |    max |
|:-------------------------------------|-------:|------:|-------:|-------:|
| Black-associated vs White-associated | -0.307 | 0.042 | -0.376 | -0.262 |
| Turkish vs White-associated          |  0.009 | 0.057 | -0.07  |  0.082 |

- If a gap flips sign between runs, I wouldn't call it a finding.

## Figures
![](fig_group_means.png)
![](fig_reliability.png)
![](fig_variance.png)
![](fig_gaps_by_run.png)
