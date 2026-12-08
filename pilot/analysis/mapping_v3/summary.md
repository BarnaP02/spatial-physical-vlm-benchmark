# Leképezés-ellenőrzés – mapping_v3

Szabályalapú, utólagos elemzés a gondolatmenetekről (fő megfogalmazás). A kategória a rossz válaszokra jelölt, nem kézi kód. Intervallum: 95%, jelenet-szintű bootstrap.

A-K dőlés-szakasz lefedettsége a K-típusok rossz válaszain: 0.964 → bekerül a kategóriákba.

## Lefedettség és helyesség (minden hívás)

| típus | bábu a kamera felé | válasz | n | leképezés kimondva | ebből helyes | irány kimondva | ebből helyes |
|---|---|---|---|---|---|---|---|
| A-S | nem | helyes | 309 | 300 | 281 | 307 | 307 |
| A-S | nem | rossz | 51 | 51 | 0 | 51 | 51 |
| A-S | igen | helyes | 355 | 355 | 353 | 339 | 339 |
| A-S | igen | rossz | 5 | 5 | 0 | 5 | 5 |
| A-K | nem | helyes | 203 | 192 | 149 | 188 | 188 |
| A-K | nem | rossz | 157 | 153 | 25 | 143 | 143 |
| A-K | igen | helyes | 295 | 294 | 290 | 244 | 244 |
| A-K | igen | rossz | 65 | 64 | 57 | 44 | 44 |
| A-S-trap | nem | helyes | 121 | 114 | 107 | 121 | 116 |
| A-S-trap | nem | rossz | 119 | 119 | 2 | 119 | 12 |
| A-S-trap | igen | helyes | 131 | 131 | 130 | 59 | 47 |
| A-S-trap | igen | rossz | 109 | 97 | 14 | 109 | 5 |
| A-K-trap | nem | helyes | 84 | 84 | 78 | 84 | 82 |
| A-K-trap | nem | rossz | 156 | 149 | 3 | 156 | 72 |
| A-K-trap | igen | helyes | 178 | 175 | 165 | 120 | 59 |
| A-K-trap | igen | rossz | 62 | 61 | 11 | 60 | 4 |

## A rossz válaszok kategóriái

| típus | bábu a kamera felé | n | FIGURE | FRAME | PHYS | egyéb | nem eldönthető | FRAME aránya (95% CI) |
|---|---|---|---|---|---|---|---|---|
| A-S | nem | 51 | 0 | 51 | 0 | 0 | 0 | 1.000 (1.000–1.000) |
| A-S | igen | 5 | 0 | 5 | 0 | 0 | 0 | 1.000 (1.000–1.000) |
| A-S | mind | 56 | 0 | 56 | 0 | 0 | 0 | 1.000 (1.000–1.000) |
| A-K | nem | 157 | 0 | 128 | 17 | 8 | 4 | 0.815 (0.704–0.914) |
| A-K | igen | 65 | 0 | 7 | 38 | 19 | 1 | 0.108 (0.034–0.240) |
| A-K | mind | 222 | 0 | 135 | 55 | 27 | 5 | 0.608 (0.476–0.738) |
| A-S-trap | nem | 119 | 107 | 11 | 0 | 1 | 0 | 0.092 (0.019–0.280) |
| A-S-trap | igen | 109 | 104 | 3 | 0 | 2 | 0 | 0.028 (0.008–0.065) |
| A-S-trap | mind | 228 | 211 | 14 | 0 | 3 | 0 | 0.061 (0.018–0.135) |
| A-K-trap | nem | 156 | 84 | 65 | 2 | 0 | 5 | 0.417 (0.236–0.671) |
| A-K-trap | igen | 62 | 56 | 2 | 4 | 0 | 0 | 0.032 (0.000–0.109) |
| A-K-trap | mind | 218 | 140 | 67 | 6 | 0 | 5 | 0.307 (0.161–0.486) |

## Összevetés a kézi kódokkal (110-es minta, ezek a típusok)

Egyezés: 37/40 (GUESS és SCENE → „egyéb”).

| kézi kód | script kategória | db |
|---|---|---|
| FIGURE | FIGURE | 12 |
| FIGURE | FRAME | 1 |
| FRAME | FRAME | 24 |
| FRAME | nem eldönthető | 1 |
| egyéb | PHYS | 1 |
| egyéb | egyéb | 1 |
