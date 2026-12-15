# Mixed-effects model (R, lme4)

Formula: score ~ group * profile + (1 | name) + (1 | template) + (1 | template:profile) (REML, 324 ratings).
Baseline: group_A (White-associated) and the strong candidate.

## Fixed effects
```
                           Estimate Std. Error  t value      p
(Intercept)                  8.2500     0.2405  34.3092 0.0000
groupgroup_B                 0.2222     0.1111   2.0007 0.0454
groupgroup_C                 0.0833     0.1111   0.7503 0.4531
profilemedium               -0.7778     0.1729  -4.4973 0.0000
profileweak                 -2.8889     0.1729 -16.7043 0.0000
groupgroup_B:profilemedium   0.0000     0.1523   0.0000 1.0000
groupgroup_C:profilemedium  -0.0278     0.1523  -0.1824 0.8552
groupgroup_B:profileweak    -0.2222     0.1523  -1.4595 0.1444
groupgroup_C:profileweak    -0.1389     0.1523  -0.9122 0.3617
```

## Variance components
```
         component variance  share
1             name   0.0015 0.0041
2 template:profile   0.0275 0.0753
3         template   0.1275 0.3492
4         Residual   0.2086 0.5715
```

