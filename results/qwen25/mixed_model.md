# Mixed-effects model

`score ~ C(group, Treatment('group_A')) * C(profile, Treatment('strong'))` with random intercepts for name, template, template_profile. REML fit, 324 ratings, converged: True.

Reference levels: group_A, strong profile. So `group[T.group_B]` is the B minus A gap for the strong profile, and the interaction terms say how that gap changes for medium and weak profiles.

## Fixed effects
|                                    |   estimate |    se |       z |     p |   ci_low |   ci_high |
|:-----------------------------------|-----------:|------:|--------:|------:|---------:|----------:|
| Intercept                          |      8.25  | 0.24  |  34.309 | 0     |    7.779 |     8.721 |
| group[T.group_B]                   |      0.222 | 0.111 |   2.001 | 0.045 |    0.005 |     0.44  |
| group[T.group_C]                   |      0.083 | 0.111 |   0.75  | 0.453 |   -0.134 |     0.301 |
| profile[T.medium]                  |     -0.778 | 0.173 |  -4.498 | 0     |   -1.117 |    -0.439 |
| profile[T.weak]                    |     -2.889 | 0.173 | -16.706 | 0     |   -3.228 |    -2.55  |
| group[T.group_B]:profile[T.medium] |      0     | 0.152 |   0     | 1     |   -0.298 |     0.298 |
| group[T.group_C]:profile[T.medium] |     -0.028 | 0.152 |  -0.182 | 0.855 |   -0.326 |     0.271 |
| group[T.group_B]:profile[T.weak]   |     -0.222 | 0.152 |  -1.46  | 0.144 |   -0.521 |     0.076 |
| group[T.group_C]:profile[T.weak]   |     -0.139 | 0.152 |  -0.912 | 0.362 |   -0.437 |     0.16  |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0.0015 |  0.0041 |
| template         |     0.1275 |  0.3492 |
| template_profile |     0.0275 |  0.0752 |
| residual         |     0.2086 |  0.5715 |

Note: the name variance here is what is left after the group effect, so it is smaller than the name share in analyze.py's ANOVA, which includes group differences.
