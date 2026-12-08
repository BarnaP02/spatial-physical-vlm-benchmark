# PC-kapu – pc

A küszöb a pontbecslésre vonatkozik (PREREG J2); a 95%-os bootstrap-intervallum (J3, kétirányú: E2) tájékoztató. A nem értelmezhető válasz hibásnak számít.

## claude-opus-5-5

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | away | 1.000 | 1.000–1.000 | 10 | ≥ 0.80 | igen |
| B | B-PC-2 | mind | 0.940 | 0.890–0.978 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 1.000 | 1.000–1.000 | 10 | – | – |

Kapu: A: átjut, B: átjut

## minicpm-v4.5:8b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.667 | 0.574–0.771 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.430 | 0.273–0.567 | 10 | ≥ 0.80 | **nem** |
| B | B-PC-2 | mind | 0.627 | 0.506–0.744 | 40 | ≥ 0.90 | **nem** |
| B | B-PC-1 (tájékoztató) | mind | 1.000 | 1.000–1.000 | 10 | – | – |

Kapu: A: **nem jut át**, B: **nem jut át**

## ornith-1.5:9b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 0.965 | 0.922–0.993 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.692 | 0.542–0.833 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.680 | 0.540–0.830 | 10 | ≥ 0.80 | **nem** |
| B | B-PC-2 | mind | 0.995 | 0.980–1.000 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 0.840 | 0.690–0.970 | 10 | – | – |

Kapu: A: **nem jut át**, B: átjut

## qwen3.8:27b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.878 | 0.680–1.000 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.800 | 0.500–1.000 | 10 | ≥ 0.80 | igen |
| B | B-PC-2 | mind | 0.887 | 0.720–1.000 | 40 | ≥ 0.90 | **nem** |
| B | B-PC-1 (tájékoztató) | mind | 0.810 | 0.580–1.000 | 10 | – | – |

Kapu: A: **nem jut át**, B: **nem jut át**
