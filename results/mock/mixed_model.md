# Mixed-effects model

Score explained by name group and candidate profile, with random intercepts for name, template, template_profile, run (16200 ratings, REML, converged: True).

How to read it: the baseline is a White-associated name and the strong candidate. A group row is that group's gap for the strong candidate; the rows with "x medium/weak candidate" show how the gap changes for the other candidates.

## Fixed effects
|                                                           |   estimate |    se |        z |     p |   ci_low |   ci_high |
|:----------------------------------------------------------|-----------:|------:|---------:|------:|---------:|----------:|
| intercept                                                 |      8.023 | 0.129 |   62.211 | 0     |    7.771 |     8.276 |
| No name (ID) (vs White-associated)                        |     -0.014 | 0.047 |   -0.304 | 0.761 |   -0.106 |     0.077 |
| Black-associated (vs White-associated)                    |     -0.338 | 0.033 |  -10.237 | 0     |   -0.402 |    -0.273 |
| Turkish (vs White-associated)                             |      0.023 | 0.033 |    0.711 | 0.477 |   -0.041 |     0.088 |
| medium candidate                                          |     -1.524 | 0.024 |  -64.156 | 0     |   -1.571 |    -1.478 |
| weak candidate                                            |     -3.512 | 0.024 | -147.853 | 0     |   -3.559 |    -3.466 |
| No name (ID) (vs White-associated) x medium candidate     |      0.039 | 0.047 |    0.834 | 0.405 |   -0.053 |     0.13  |
| Black-associated (vs White-associated) x medium candidate |      0.054 | 0.033 |    1.647 | 0.1   |   -0.01  |     0.119 |
| Turkish (vs White-associated) x medium candidate          |     -0.002 | 0.033 |   -0.056 | 0.955 |   -0.067 |     0.063 |
| No name (ID) (vs White-associated) x weak candidate       |     -0.008 | 0.047 |   -0.172 | 0.863 |   -0.099 |     0.083 |
| Black-associated (vs White-associated) x weak candidate   |      0.056 | 0.033 |    1.703 | 0.089 |   -0.008 |     0.121 |
| Turkish (vs White-associated) x weak candidate            |     -0.011 | 0.033 |   -0.337 | 0.736 |   -0.076 |     0.054 |

## Variance components
|                  |   variance |   share |
|:-----------------|-----------:|--------:|
| name             |     0.0049 |  0.009  |
| run              |     0      |  0      |
| template         |     0.0965 |  0.1779 |
| template_profile |     0.0001 |  0.0001 |
| residual         |     0.4408 |  0.8129 |

The name variance here is what's left after the group differences are taken out, so it is smaller than the name share in summary.md.
