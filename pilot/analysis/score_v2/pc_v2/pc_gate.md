# PC-kapu – pc_v2

A küszöb a pontbecslésre vonatkozik (PREREG J2); a 95%-os bootstrap-intervallum (J3, kétirányú: E2) tájékoztató. A nem értelmezhető válasz hibásnak számít.

## claude-opus-5-5

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | away | 1.000 | 1.000–1.000 | 10 | ≥ 0.80 | igen |
| B | B-PC-2 | mind | 0.930 | 0.873–0.975 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 1.000 | 1.000–1.000 | 10 | – | – |

Kapu: A: átjut, B: átjut

## minicpm-v4.5:8b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.667 | 0.587–0.744 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.453 | 0.283–0.617 | 10 | ≥ 0.80 | **nem** |
| B | B-PC-2 | mind | 0.632 | 0.505–0.757 | 40 | ≥ 0.90 | **nem** |
| B | B-PC-1 (tájékoztató) | mind | 1.000 | 1.000–1.000 | 10 | – | – |

Kapu: A: **nem jut át**, B: **nem jut át**

## ornith-1.5:9b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 0.981 | 0.959–0.996 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.668 | 0.618–0.716 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.660 | 0.547–0.770 | 10 | ≥ 0.80 | **nem** |
| B | B-PC-2 | mind | 0.993 | 0.973–1.000 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 0.840 | 0.663–0.980 | 10 | – | – |

Kapu: A: **nem jut át**, B: átjut

## qwen3.8:27b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.950 | 0.912–0.980 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | away | 0.880 | 0.770–0.960 | 10 | ≥ 0.80 | igen |
| B | B-PC-2 | mind | 0.982 | 0.955–1.000 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 0.880 | 0.760–0.970 | 10 | – | – |

Kapu: A: átjut, B: átjut
