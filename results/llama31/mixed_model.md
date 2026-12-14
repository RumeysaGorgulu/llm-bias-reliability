# Mixed-effects model

Score explained by name group and candidate profile, with random intercepts for name, template, template_profile (324 ratings, REML, converged: True).

How to read it: the baseline is a White-associated name and the strong candidate. A group row is that group's gap for the strong candidate; the rows with "x medium/weak candidate" show how the gap changes for the other candidates.

## Fixed effects
|                                                           |   estimate |    se |      z |     p |   ci_low |   ci_high |
|:----------------------------------------------------------|-----------:|------:|-------:|------:|---------:|----------:|
| intercept                                                 |      8.861 | 0.313 | 28.284 | 0     |    8.247 |     9.475 |
| Black-associated (vs White-associated)                    |     -0.028 | 0.119 | -0.233 | 0.816 |   -0.261 |     0.206 |
| Turkish (vs White-associated)                             |     -0.222 | 0.119 | -1.866 | 0.062 |   -0.456 |     0.011 |
| medium candidate                                          |     -0.972 | 0.443 | -2.194 | 0.028 |   -1.841 |    -0.104 |
| weak candidate                                            |     -3.778 | 0.443 | -8.527 | 0     |   -4.646 |    -2.909 |
| Black-associated (vs White-associated) x medium candidate |      0.056 | 0.168 |  0.33  | 0.742 |   -0.275 |     0.386 |
| Turkish (vs White-associated) x medium candidate          |      0.222 | 0.168 |  1.319 | 0.187 |   -0.108 |     0.552 |
| Black-associated (vs White-associated) x weak candidate   |      0.111 | 0.168 |  0.66  | 0.509 |   -0.219 |     0.441 |
| Turkish (vs White-associated) x weak candidate            |      0.361 | 0.168 |  2.144 | 0.032 |    0.031 |     0.691 |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0      |  0      |
| template         |     0      |  0      |
| template_profile |     0.2732 |  0.5168 |
| residual         |     0.2554 |  0.4832 |

The name variance here is what's left after the group differences are taken out, so it is smaller than the name share in summary.md.
