# Mixed-effects model (R, lme4)

Formula: score ~ group * profile + (1 | name) + (1 | template) + (1 | template:profile) (REML, 324 ratings).
Baseline: group_A (White-associated) and the strong candidate.

## Fixed effects
```
                           Estimate Std. Error t value      p
(Intercept)                  9.4306     0.3904 24.1558 0.0000
groupgroup_B                 0.0556     0.0919  0.6044 0.5456
groupgroup_C                 0.0417     0.0919  0.4533 0.6504
profilemedium               -1.1528     0.5505 -2.0939 0.0363
profileweak                 -5.2778     0.5505 -9.5866 0.0000
groupgroup_B:profilemedium   0.0139     0.1158  0.1199 0.9046
groupgroup_C:profilemedium  -0.0278     0.1158 -0.2398 0.8105
groupgroup_B:profileweak     0.3750     0.1158  3.2370 0.0012
groupgroup_C:profileweak     0.1111     0.1158  0.9591 0.3375
```

## Variance components
```
         component variance  share
1             name   0.0035 0.0061
2 template:profile   0.4446 0.7815
3         template   0.0000 0.0000
4         Residual   0.1208 0.2123
```

