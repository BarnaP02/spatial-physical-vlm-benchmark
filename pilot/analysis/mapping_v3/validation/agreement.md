# A leképezés-ellenőrzés vak validálása (30 elem)

A hallgató kódjai (blind_30_codes_hallgato.csv) a script döntéseivel (key_30.json, lenyomata a manifestben, a kódolás előtt rögzítve) összevetve. Egységesítés: irány észak/fel → el, dél/le/kamera felé → kamera; „tökröz” → tükröz; left/right → bal/jobb.

## 1. A kimondott értékek egyezése

| mező | egyezés |
|---|---|
| leképezés | 29/30 |
| irány | 26/30 |
| dőlés (K) | 16/17 |

**leképezés** – hallgató × script:

| hallgató | script | db |
|---|---|---|
| nem | nem | 11 |
| tükröz | nincs | 1 |
| tükröz | tükröz | 18 |

**irány** – hallgató × script:

| hallgató | script | db |
|---|---|---|
| el | el | 15 |
| el | kamera | 1 |
| kamera | kamera | 10 |
| kamera | nincs | 3 |
| nincs | nincs | 1 |

**dőlés (K)** – hallgató × script:

| hallgató | script | db |
|---|---|---|
| bal | bal | 11 |
| jobb | jobb | 5 |
| jobb | nincs | 1 |

## 2. A kategóriajelölt egyezése a rossz válaszokon

Egyezés: 14/16 (a hallgató értékeit ugyanazzal a döntési sorrenddel vetítve a jelenetre).

| elem | típus | hallgató szerint | script szerint |
|---|---|---|---|
| V02 | A-S | FRAME | FRAME |
| V03 | A-K | PHYS | PHYS |
| V06 | A-S | FRAME | FRAME |
| V08 | A-S-trap | FIGURE | FIGURE |
| V09 | A-K | PHYS | PHYS |
| V10 | A-K | PHYS | PHYS |
| V13 | A-K | PHYS | egyéb |
| V15 | A-K-trap | FIGURE | FIGURE |
| V18 | A-K-trap | FRAME | FIGURE |
| V20 | A-S-trap | FIGURE | FIGURE |
| V21 | A-K | PHYS | PHYS |
| V23 | A-S-trap | FIGURE | FIGURE |
| V24 | A-K-trap | FIGURE | FIGURE |
| V25 | A-K-trap | FIGURE | FIGURE |
| V26 | A-K | FRAME | FRAME |
| V28 | A-K-trap | FIGURE | FIGURE |

## Eltérések (elemenként)

| elem | típus | mező | hallgató | script |
|---|---|---|---|---|
| V04 | A-S-trap | irány | kamera | nincs |
| V11 | A-S-trap | irány | kamera | nincs |
| V13 | A-K | dőlés (K) | jobb | nincs |
| V17 | A-S-trap | irány | kamera | nincs |
| V18 | A-K-trap | leképezés | tükröz | nincs |
| V18 | A-K-trap | irány | el | kamera |
