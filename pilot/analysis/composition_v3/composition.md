# Kompozíciós elemzés – composition_v3

Fő mutató: k(K) − k(S)·k(P), k = 2·pontosság − 1. Kiegészítő: p(K) − p(S)·p(P) (FlipSet-módon).
Az előrejelzés a cellaátlagok szorzata. Intervallum: 95%, párosított jelenet × ismétlés bootstrap.
Negatív különbség: a kombinált item az előrejelzés alatt. Tervezett (spec v5 7.), utólag számolt; leíró.
Padló: k(S) vagy k(P) < 0.2 – ott az előrejelzés 0 közelében van, a különbség nem informatív.

| irány | szint | n jelenet | p(S) | p(P) | p(K) | előrejelzett k | megfigyelt k | különbség k (95% CI) | különbség p (95% CI) | padló |
|---|---|---|---|---|---|---|---|---|---|---|
| A | easy | 24 | 0,900 | 1,000 | 0,762 | 0,800 | 0,525 | -0,275 (-0,525 – -0,042) | -0,138 (-0,263 – -0,021) | nem |
| A | hard | 24 | 0,938 | 0,700 | 0,662 | 0,350 | 0,325 | -0,025 (-0,306 – 0,252) | 0,006 (-0,142 – 0,152) | nem |
| A | l3 | 24 | 0,929 | 0,775 | 0,650 | 0,472 | 0,300 | -0,172 (-0,441 – 0,075) | -0,070 (-0,211 – 0,063) | nem |
| A | összevont | 72 | 0,922 | 0,825 | 0,692 | 0,549 | 0,383 | -0,166 (-0,321 – -0,020) | -0,069 (-0,151 – 0,008) | nem |
| B | easy | 10 | 0,500 | 0,610 | 0,500 | 0,000 | 0,000 | 0,000 (-0,341 – 0,347) | 0,195 (-0,008 – 0,411) | igen |
| B | hard | 10 | 0,610 | 0,730 | 0,550 | 0,101 | 0,100 | -0,001 (-0,397 – 0,382) | 0,105 (-0,133 – 0,336) | nem |
| B | összevont | 20 | 0,555 | 0,670 | 0,525 | 0,037 | 0,050 | 0,013 (-0,229 – 0,255) | 0,153 (-0,002 – 0,312) | igen |
