# PC-kapu – pc_r2

A küszöb a pontbecslésre vonatkozik (PREREG J2); a 95%-os bootstrap-intervallum (J3, kétirányú: E2) tájékoztató. A nem értelmezhető válasz hibásnak számít.
Második kör (K2): a kapu **jelölés**, nem szűrő; a modell a fő futást a kapu eredményétől függetlenül lefuttatja. Az időtúllépés (T-a) és a levágás (D3) is hibás válasznak számít. Ha egy kapuzó típus nem teljesül, az alt újrapróba (D1) a `pc_alt_r2` szakasz, saját pontozással.

## muse-glimmer:30b low

| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |
|---|---|---|---|---|---|---|---|
| A | A-PC-cube | mind | 1.000 | 1.000–1.000 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | mind | 0.900 | 0.817–0.967 | 40 | ≥ 0.90 | igen |
| A | A-PC-figure | away | 1.000 | 1.000–1.000 | 10 | ≥ 0.80 | igen |
| B | B-PC-2 | mind | 0.992 | 0.950–1.000 | 40 | ≥ 0.90 | igen |
| B | B-PC-1 (tájékoztató) | mind | 0.933 | 0.733–1.000 | 10 | – | – |

Kapu (jelölés): A: teljesül, B: teljesül
