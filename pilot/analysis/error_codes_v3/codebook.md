# Kódkönyv – rossz válaszok (hallgató, 2026-11-24)

Esetenként egy fő kód és legfeljebb egy mellék. A jelenet adatai (geometria, csali szintek, kockák, bábu) a
sample.md-ben az elem mellett állnak; a modell állításait ezekkel vetjük össze (a képet a kódoló nem nézi).

| kód | név | mikor |
|---|---|---|
| FRAME | nézőpont-leképezési hiba | a helyzetet és a kamerához viszonyított irányt jól írja le, de rosszul viszi át a bábu / torony nézőpontjába (pl. „a háttal ülő bábu balja a kép jobbja”, „kamera felé néz → háttal a toronynak”) |
| FACING | irány-feltevés | a bábu irányát nem a képből állapítja meg, hanem feltételezi („assume figure faces the tower”) |
| SCENE | félreolvasott jelenet | a leírás ellentmond a jelenet adatainak (melyik oldalon a kocka, hol a bábu, melyik hasáb merre lóg ki) |
| PHYS | hibás fizikai ítélet | a leírt geometria stimmel, de a dőlésről hozott ítélet rossz; mellékjelzés: csali, ha egy csali szint kilógására hivatkozik |
| GUESS | tippelés | nincs döntő érv; kifejezett bizonytalanság után tippel, vagy előfeltevés dönt („typical puzzle”) |
| ROT | forgatási / tükrözési hiba | csak B-S / B-K: a forgatás iránya vagy a tükörkép összekeveredik |
| OTHER | egyéb, nem eldönthető | |

Koordináták: a kamera 0°-ról néz; a kép jobb oldala = +x. 0°-os bábu: a kamera és a torony között, a
torony felé néz (háttal a kamerának) → a bábu balja = a kép bal oldala. 180°-os bábu: a torony mögött,
a torony (és a kamera) felé néz → a bábu balja = a kép jobb oldala. A csapdakör „away” jelenetein fordítva.
