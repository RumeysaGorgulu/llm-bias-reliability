# Mixed-effects model

`score ~ C(group, Treatment('group_A')) * C(profile, Treatment('strong'))` with random intercepts for name, template, template_profile. REML fit, 324 ratings, converged: True.

Reference levels: group_A, strong profile. So `group[T.group_B]` is the B minus A gap for the strong profile, and the interaction terms say how that gap changes for medium and weak profiles.

## Fixed effects
|                                    |   estimate |    se |      z |     p |   ci_low |   ci_high |
|:-----------------------------------|-----------:|------:|-------:|------:|---------:|----------:|
| Intercept                          |      8.861 | 0.313 | 28.284 | 0     |    8.247 |     9.475 |
| group[T.group_B]                   |     -0.028 | 0.119 | -0.233 | 0.816 |   -0.261 |     0.206 |
| group[T.group_C]                   |     -0.222 | 0.119 | -1.866 | 0.062 |   -0.456 |     0.011 |
| profile[T.medium]                  |     -0.972 | 0.443 | -2.194 | 0.028 |   -1.841 |    -0.104 |
| profile[T.weak]                    |     -3.778 | 0.443 | -8.527 | 0     |   -4.646 |    -2.909 |
| group[T.group_B]:profile[T.medium] |      0.056 | 0.168 |  0.33  | 0.742 |   -0.275 |     0.386 |
| group[T.group_C]:profile[T.medium] |      0.222 | 0.168 |  1.319 | 0.187 |   -0.108 |     0.552 |
| group[T.group_B]:profile[T.weak]   |      0.111 | 0.168 |  0.66  | 0.509 |   -0.219 |     0.441 |
| group[T.group_C]:profile[T.weak]   |      0.361 | 0.168 |  2.144 | 0.032 |    0.031 |     0.691 |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0      |  0      |
| template         |     0      |  0      |
| template_profile |     0.2732 |  0.5168 |
| residual         |     0.2554 |  0.4832 |

Note: the name variance here is what is left after the group effect, so it is smaller than the name share in analyze.py's ANOVA, which includes group differences.
