# Mixed-effects model

`score ~ C(group, Treatment('group_A')) * C(profile, Treatment('strong'))` with random intercepts for name, template, template_profile, run. REML fit, 16200 ratings, converged: True.

Reference levels: group_A, strong profile. So `group[T.group_B]` is the B minus A gap for the strong profile, and the interaction terms say how that gap changes for medium and weak profiles.

## Fixed effects
|                                    |   estimate |    se |        z |     p |   ci_low |   ci_high |
|:-----------------------------------|-----------:|------:|---------:|------:|---------:|----------:|
| Intercept                          |      7.998 | 0.119 |   67.381 | 0     |    7.765 |     8.231 |
| group[T.control]                   |      0.02  | 0.036 |    0.571 | 0.568 |   -0.05  |     0.09  |
| group[T.group_B]                   |     -0.331 | 0.025 |  -13.108 | 0     |   -0.38  |    -0.281 |
| group[T.group_C]                   |      0.02  | 0.025 |    0.807 | 0.42  |   -0.029 |     0.07  |
| profile[T.medium]                  |     -1.491 | 0.023 |  -63.548 | 0     |   -1.537 |    -1.445 |
| profile[T.weak]                    |     -3.494 | 0.023 | -148.901 | 0     |   -3.54  |    -3.448 |
| group[T.control]:profile[T.medium] |     -0.018 | 0.047 |   -0.381 | 0.703 |   -0.11  |     0.074 |
| group[T.group_B]:profile[T.medium] |      0.035 | 0.033 |    1.042 | 0.298 |   -0.03  |     0.1   |
| group[T.group_C]:profile[T.medium] |     -0.019 | 0.033 |   -0.558 | 0.577 |   -0.084 |     0.047 |
| group[T.control]:profile[T.weak]   |      0.022 | 0.047 |    0.473 | 0.636 |   -0.07  |     0.114 |
| group[T.group_B]:profile[T.weak]   |      0.036 | 0.033 |    1.079 | 0.281 |   -0.029 |     0.101 |
| group[T.group_C]:profile[T.weak]   |     -0.015 | 0.033 |   -0.465 | 0.642 |   -0.08  |     0.05  |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0.0008 |  0.0015 |
| run              |     0.0001 |  0.0003 |
| template         |     0.0825 |  0.1557 |
| template_profile |     0      |  0      |
| residual         |     0.4461 |  0.8425 |

Note: the name variance here is what is left after the group effect, so it is smaller than the name share in analyze.py's ANOVA, which includes group differences.
