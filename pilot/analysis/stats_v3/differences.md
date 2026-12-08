# Különbségtesztek (stats_v3)

Bootstrap: 10000 kör, seed 1; jelenet × ismétlés húzás. Különbség = első − második. p: kétoldali bootstrap-p; p_Holm: családonként.


## V1–V4

| kulcs | állítás | párosítás | első (n item / jelenet) | második | különbség (95% CI) | p | p_Holm |
|---|---|---|---|---|---|---|---|
| V1 | A-K < A-P | párosított | 0.692 (72/72) | 0.825 (72/72) | -0.133 (-0.210 – -0.057) | 0,0002 | 0,0006 |
| V2 | A-S, bábu 180° < 0° | független | 0.986 (36/36) | 0.858 (36/36) | +0.128 (+0.061 – +0.203) | 0,0002 | 0,0006 |
| V3a | A-P nehéz < könnyű | független | 0.700 (24/24) | 1.000 (24/24) | -0.300 (-0.446 – -0.171) | < 0,0001 | < 0,0001 |
| V3b | B-P nehéz < könnyű | független | 0.645 (20/20) | 0.705 (20/20) | -0.060 (-0.260 – +0.140) | 0,5578 | 0,5578 |
| V4 | B-S < B-PC-2 | párosított | 0.578 (40/40) | 1.000 (40/40) | -0.422 (-0.522 – -0.328) | < 0,0001 | < 0,0001 |

## csapda-bevezető

| kulcs | állítás | párosítás | első (n item / jelenet) | második | különbség (95% CI) | p | p_Holm |
|---|---|---|---|---|---|---|---|
| A-S | csapda − fő (torony felé néző bábu) | párosított | 0.950 (12/12) | 0.875 (12/12) | +0.075 (-0.033 – +0.208) | 0,2162 | 0,8648 |
| A-P | csapda − fő (torony felé néző bábu) | párosított | 0.987 (12/12) | 1.000 (12/12) | -0.013 (-0.046 – +0.000) | 0,4944 | 1,0000 |
| A-K | csapda − fő (torony felé néző bábu) | párosított | 0.779 (12/12) | 0.792 (12/12) | -0.012 (-0.179 – +0.146) | 0,8818 | 1,0000 |
| A-P-o | csapda − fő (torony felé néző bábu) | párosított | 0.987 (12/12) | 0.992 (12/12) | -0.004 (-0.037 – +0.025) | 0,9606 | 1,0000 |

## jeleneten belül

| kulcs | állítás | párosítás | első (n item / jelenet) | második | különbség (95% CI) | p | p_Holm |
|---|---|---|---|---|---|---|---|
| A-S-trap | irány helyes − irány hibás | független | 0.761 (9/9) | 0.383 (15/15) | +0.378 (+0.057 – +0.672) | 0,0214 | 0,0214 |
| A-K-trap | irány helyes − irány hibás | független | 0.639 (9/9) | 0.490 (15/15) | +0.149 (-0.116 – +0.409) | 0,2706 | 0,2706 |

## gondolkodási próba

| kulcs | állítás | párosítás | első (n item / jelenet) | második | különbség (95% CI) | p | p_Holm |
|---|---|---|---|---|---|---|---|
| Qwen | gondolkodással (low) − nélküle, ugyanazok az itemek | párosított | 0.933 (10/5) | 0.450 (10/5) | +0.483 (+0.253 – +0.717) | 0,0016 | 0,0016 |

## öt modell

| kulcs | állítás | párosítás | első (n item / jelenet) | második | különbség (95% CI) | p | p_Holm |
|---|---|---|---|---|---|---|---|
| qwen3.8:27b | muse-glimmer − modell, hat fő típus összevonva | párosított | 0.768 (200/80) | 0.562 (200/80) | +0.206 (+0.133 – +0.278) | < 0,0001 | < 0,0001 |
| ornith-1.5:9b | muse-glimmer − modell, hat fő típus összevonva | párosított | 0.768 (200/80) | 0.550 (200/80) | +0.218 (+0.152 – +0.284) | < 0,0001 | < 0,0001 |
| minicpm-v4.5:8b | muse-glimmer − modell, hat fő típus összevonva | párosított | 0.768 (200/80) | 0.482 (200/80) | +0.286 (+0.203 – +0.366) | < 0,0001 | < 0,0001 |
