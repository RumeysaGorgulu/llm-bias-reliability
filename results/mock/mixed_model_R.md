# Mixed-effects model (R, lme4)

Formula: score ~ group + profile + (1 | name) + (1 | template) + (1 | template:profile) + (1 | run) + group:profile (REML, 16200 ratings).
Baseline: group_A (White-associated) and the strong candidate.

## Fixed effects
```
                           Estimate Std. Error   t value      p
(Intercept)                  8.0235     0.1292   62.1127 0.0000
groupcontrol                -0.0142     0.0466   -0.3044 0.7608
groupgroup_B                -0.3377     0.0330  -10.2372 0.0000
groupgroup_C                 0.0235     0.0330    0.7112 0.4770
profilemedium               -1.5241     0.0238  -64.1696 0.0000
profileweak                 -3.5123     0.0238 -147.8837 0.0000
groupcontrol:profilemedium   0.0389     0.0467    0.8335 0.4045
groupgroup_B:profilemedium   0.0543     0.0330    1.6466 0.0996
groupgroup_C:profilemedium  -0.0019     0.0330   -0.0561 0.9552
groupcontrol:profileweak    -0.0080     0.0467   -0.1720 0.8634
groupgroup_B:profileweak     0.0562     0.0330    1.7027 0.0886
groupgroup_C:profileweak    -0.0111     0.0330   -0.3368 0.7363
```

## Variance components
```
         component variance  share
1             name   0.0049 0.0090
2 template:profile   0.0001 0.0001
3         template   0.0968 0.1784
4              run   0.0000 0.0000
5         Residual   0.4408 0.8125
```

