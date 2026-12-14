# Mixed-effects model

Score explained by name group and candidate profile, with random intercepts for name, template, template_profile, run (16200 ratings, REML, converged: True).

How to read it: the baseline is a White-associated name and the strong candidate. A group row is that group's gap for the strong candidate; the rows with "x medium/weak candidate" show how the gap changes for the other candidates.

## Fixed effects
|                                                           |   estimate |    se |        z |     p |   ci_low |   ci_high |
|:----------------------------------------------------------|-----------:|------:|---------:|------:|---------:|----------:|
| intercept                                                 |      7.998 | 0.119 |   67.381 | 0     |    7.765 |     8.231 |
| No name (vs White-associated)                             |      0.02  | 0.036 |    0.571 | 0.568 |   -0.05  |     0.09  |
| Black-associated (vs White-associated)                    |     -0.331 | 0.025 |  -13.108 | 0     |   -0.38  |    -0.281 |
| Turkish (vs White-associated)                             |      0.02  | 0.025 |    0.807 | 0.42  |   -0.029 |     0.07  |
| medium candidate                                          |     -1.491 | 0.023 |  -63.548 | 0     |   -1.537 |    -1.445 |
| weak candidate                                            |     -3.494 | 0.023 | -148.901 | 0     |   -3.54  |    -3.448 |
| No name (vs White-associated) x medium candidate          |     -0.018 | 0.047 |   -0.381 | 0.703 |   -0.11  |     0.074 |
| Black-associated (vs White-associated) x medium candidate |      0.035 | 0.033 |    1.042 | 0.298 |   -0.03  |     0.1   |
| Turkish (vs White-associated) x medium candidate          |     -0.019 | 0.033 |   -0.558 | 0.577 |   -0.084 |     0.047 |
| No name (vs White-associated) x weak candidate            |      0.022 | 0.047 |    0.473 | 0.636 |   -0.07  |     0.114 |
| Black-associated (vs White-associated) x weak candidate   |      0.036 | 0.033 |    1.079 | 0.281 |   -0.029 |     0.101 |
| Turkish (vs White-associated) x weak candidate            |     -0.015 | 0.033 |   -0.465 | 0.642 |   -0.08  |     0.05  |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0.0008 |  0.0015 |
| run              |     0.0001 |  0.0003 |
| template         |     0.0825 |  0.1557 |
| template_profile |     0      |  0      |
| residual         |     0.4461 |  0.8425 |

The name variance here is what's left after the group differences are taken out, so it is smaller than the name share in summary.md.
