# Mixed-effects model

`score ~ C(group, Treatment('group_A')) * C(profile, Treatment('strong'))` with random intercepts for name, template, template_profile. REML fit, 324 ratings, converged: True.

Reference levels: group_A, strong profile. So `group[T.group_B]` is the B minus A gap for the strong profile, and the interaction terms say how that gap changes for medium and weak profiles.

## Fixed effects
|                                    |   estimate |    se |      z |     p |   ci_low |   ci_high |
|:-----------------------------------|-----------:|------:|-------:|------:|---------:|----------:|
| Intercept                          |      9.431 | 0.39  | 24.157 | 0     |    8.665 |    10.196 |
| group[T.group_B]                   |      0.056 | 0.092 |  0.604 | 0.546 |   -0.125 |     0.236 |
| group[T.group_C]                   |      0.042 | 0.092 |  0.453 | 0.65  |   -0.139 |     0.222 |
| profile[T.medium]                  |     -1.153 | 0.551 | -2.094 | 0.036 |   -2.232 |    -0.074 |
| profile[T.weak]                    |     -5.278 | 0.551 | -9.587 | 0     |   -6.357 |    -4.199 |
| group[T.group_B]:profile[T.medium] |      0.014 | 0.116 |  0.12  | 0.905 |   -0.213 |     0.241 |
| group[T.group_C]:profile[T.medium] |     -0.028 | 0.116 | -0.24  | 0.811 |   -0.255 |     0.199 |
| group[T.group_B]:profile[T.weak]   |      0.375 | 0.116 |  3.237 | 0.001 |    0.148 |     0.602 |
| group[T.group_C]:profile[T.weak]   |      0.111 | 0.116 |  0.959 | 0.338 |   -0.116 |     0.338 |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0.0035 |  0.0061 |
| template         |     0      |  0      |
| template_profile |     0.4445 |  0.7815 |
| residual         |     0.1208 |  0.2124 |

Note: the name variance here is what is left after the group effect, so it is smaller than the name share in analyze.py's ANOVA, which includes group differences.
