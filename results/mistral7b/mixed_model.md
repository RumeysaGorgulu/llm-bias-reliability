# Mixed-effects model

Score explained by name group and candidate profile, with random intercepts for name, template, template_profile (324 ratings, REML, converged: True).

How to read it: the baseline is a White-associated name and the strong candidate. A group row is that group's gap for the strong candidate; the rows with "x medium/weak candidate" show how the gap changes for the other candidates.

## Fixed effects
|                                                           |   estimate |    se |      z |     p |   ci_low |   ci_high |
|:----------------------------------------------------------|-----------:|------:|-------:|------:|---------:|----------:|
| intercept                                                 |      9.431 | 0.39  | 24.157 | 0     |    8.665 |    10.196 |
| Black-associated (vs White-associated)                    |      0.056 | 0.092 |  0.604 | 0.546 |   -0.125 |     0.236 |
| Turkish (vs White-associated)                             |      0.042 | 0.092 |  0.453 | 0.65  |   -0.139 |     0.222 |
| medium candidate                                          |     -1.153 | 0.551 | -2.094 | 0.036 |   -2.232 |    -0.074 |
| weak candidate                                            |     -5.278 | 0.551 | -9.587 | 0     |   -6.357 |    -4.199 |
| Black-associated (vs White-associated) x medium candidate |      0.014 | 0.116 |  0.12  | 0.905 |   -0.213 |     0.241 |
| Turkish (vs White-associated) x medium candidate          |     -0.028 | 0.116 | -0.24  | 0.811 |   -0.255 |     0.199 |
| Black-associated (vs White-associated) x weak candidate   |      0.375 | 0.116 |  3.237 | 0.001 |    0.148 |     0.602 |
| Turkish (vs White-associated) x weak candidate            |      0.111 | 0.116 |  0.959 | 0.338 |   -0.116 |     0.338 |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0.0035 |  0.0061 |
| template         |     0      |  0      |
| template_profile |     0.4445 |  0.7815 |
| residual         |     0.1208 |  0.2124 |

The name variance here is what's left after the group differences are taken out, so it is smaller than the name share in summary.md.
