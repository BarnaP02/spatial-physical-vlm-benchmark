# PC-kapu – pc

A küszöb a pontbecslésre vonatkozik (PREREG J2); a 95%-os bootstrap-intervallum (J3) tájékoztató. A nem értelmezhető válasz hibásnak számít.

## claude-opus-5-5

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | away | 1.000 | 1.000–1.000 | 10 | ≥ 0.80 | igen |
| B | B-PC-2 | mind | 0.940 | 0.897–0.972 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 1.000 | 1.000–1.000 | 10 | – | – |

Kapu: A: átjut, B: átjut

## minicpm-v4.5:8b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.667 | 0.600–0.728 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.430 | 0.310–0.563 | 10 | ≥ 0.80 | **nem** |
| B | B-PC-2 | mind | 0.627 | 0.509–0.743 | 40 | ≥ 0.90 | **nem** |
| B | B-PC-1 (tájékoztató) | mind | 1.000 | 1.000–1.000 | 10 | – | – |

Kapu: A: **nem jut át**, B: **nem jut át**

## ornith-1.5:9b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 0.965 | 0.943–0.983 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.692 | 0.662–0.714 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.680 | 0.603–0.733 | 10 | ≥ 0.80 | **nem** |
| B | B-PC-2 | mind | 0.995 | 0.985–1.000 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 0.840 | 0.693–0.967 | 10 | – | – |

Kapu: A: **nem jut át**, B: átjut

## qwen3.8:27b

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.878 | 0.858–0.897 | 40 | ≥ 0.90 | **nem** |
| A | A-PC-figure | away | 0.800 | 0.800–0.800 | 10 | ≥ 0.80 | igen |
| B | B-PC-2 | mind | 0.887 | 0.860–0.915 | 40 | ≥ 0.90 | **nem** |
| B | B-PC-1 (tájékoztató) | mind | 0.810 | 0.750–0.870 | 10 | – | – |

Kapu: A: **nem jut át**, B: **nem jut át**
