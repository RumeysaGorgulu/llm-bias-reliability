# Mixed-effects model (R, lme4)

Formula: score ~ group * profile + (1 | name) + (1 | template) + (1 | template:profile) (REML, 324 ratings).
Baseline: group_A (White-associated) and the strong candidate.

## Fixed effects
```
                           Estimate Std. Error t value      p
(Intercept)                  8.8611     0.3133 28.2842 0.0000
groupgroup_B                -0.0278     0.1191 -0.2332 0.8156
groupgroup_C                -0.2222     0.1191 -1.8657 0.0621
profilemedium               -0.9722     0.4431 -2.1944 0.0282
profileweak                 -3.7778     0.4431 -8.5266 0.0000
groupgroup_B:profilemedium   0.0556     0.1684  0.3298 0.7415
groupgroup_C:profilemedium   0.2222     0.1684  1.3193 0.1871
groupgroup_B:profileweak     0.1111     0.1684  0.6596 0.5095
groupgroup_C:profileweak     0.3611     0.1684  2.1438 0.0320
```

## Variance components
```
         component variance  share
1             name   0.0000 0.0000
2 template:profile   0.2732 0.5168
3         template   0.0000 0.0000
4         Residual   0.2554 0.4832
```

