# Mixed-effects model

Score explained by name group and candidate profile, with random intercepts for name, template, template_profile (324 ratings, REML, converged: True).

How to read it: the baseline is a White-associated name and the strong candidate. A group row is that group's gap for the strong candidate; the rows with "x medium/weak candidate" show how the gap changes for the other candidates.

## Fixed effects
|                                                           |   estimate |    se |       z |     p |   ci_low |   ci_high |
|:----------------------------------------------------------|-----------:|------:|--------:|------:|---------:|----------:|
| intercept                                                 |      8.25  | 0.24  |  34.309 | 0     |    7.779 |     8.721 |
| Black-associated (vs White-associated)                    |      0.222 | 0.111 |   2.001 | 0.045 |    0.005 |     0.44  |
| Turkish (vs White-associated)                             |      0.083 | 0.111 |   0.75  | 0.453 |   -0.134 |     0.301 |
| medium candidate                                          |     -0.778 | 0.173 |  -4.498 | 0     |   -1.117 |    -0.439 |
| weak candidate                                            |     -2.889 | 0.173 | -16.706 | 0     |   -3.228 |    -2.55  |
| Black-associated (vs White-associated) x medium candidate |      0     | 0.152 |   0     | 1     |   -0.298 |     0.298 |
| Turkish (vs White-associated) x medium candidate          |     -0.028 | 0.152 |  -0.182 | 0.855 |   -0.326 |     0.271 |
| Black-associated (vs White-associated) x weak candidate   |     -0.222 | 0.152 |  -1.46  | 0.144 |   -0.521 |     0.076 |
| Turkish (vs White-associated) x weak candidate            |     -0.139 | 0.152 |  -0.912 | 0.362 |   -0.437 |     0.16  |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0.0015 |  0.0041 |
| template         |     0.1275 |  0.3492 |
| template_profile |     0.0275 |  0.0752 |
| residual         |     0.2086 |  0.5715 |

The name variance here is what's left after the group differences are taken out, so it is smaller than the name share in summary.md.
