# Kódkönyv v2 – rossz válaszok (hallgató, 2026-11-25)

Előzmény: codebook.md (v1, változatlan). Változás: a FACING megszűnik, helyette FIGURE (a bábu irányának / helyének
megállapítása); a SCENE csak a tárgyakra vonatkozik; a GUESS / PHYS határa szabályként. Ok: a vak kettős kódolás
(20 elem, egyezés 0,40, kappa 0,25) eltérései a bábu megítélésénél és a GUESS / PHYS határán (run_log 2026-11-24).

Esetenként egy fő kód (ami a rossz választ okozta) és legfeljebb egy mellék.

| kód | név | mikor |
|---|---|---|
| FIGURE | a bábu irányának / helyének hibás megállapítása | a bábu irányát vagy helyét rosszul állapítja meg: feltételezi („Usually seated figure facing up”), vagy rossz jelből vezeti le („a hátát látom → a torony felé, lefelé néz”, „we see front … so facing up”) |
| FRAME | nézőpont-leképezési hiba | a bábu iránya helyes vagy rögzített, de a bal-jobb vagy a felé-el átfordítás rossz („facing up, so its left is image right”; „a kamera felé néz → a toronytól el”, holott a torony a bábu és a kamera között van) |
| SCENE | félreolvasott tárgyak | a hasábok, kockák, alátámasztás leírása ellentmond a jelenet adatainak |
| PHYS | hibás fizikai ítélet | a végső döntés egy (hibás) fizikai érvből következik; a geometria leírása stimmel vagy nem ellenőrizhetően téves. Csali = igen, ha csali szint kilógására hivatkozik (A-P, A-P-o) |
| GUESS | tippelés | a végső döntés nem következik a leírt érvből: érv nélküli választás, előfeltevés („typical puzzle”), vagy helyes / ellenkező irányú levezetés utáni indokolatlan váltás |
| ROT | forgatási / tükrözési hiba | B-S / B-K: a forgatás vagy tükörkép hibás kezelése; B-K-nál a függőleges tengely körüli forgatás is |
| OTHER | egyéb, nem eldönthető | |

Döntési szabályok:
1. A fő kód a rossz választ okozó lépés. Ha a bábu iránya rossz (FIGURE), és utána a leképezés ehhez a rossz irányhoz helyes, a kód FIGURE; ha a leképezés is rossz, a mellék FRAME.
2. GUESS vs. PHYS: ha a döntés a leírt érvből következik (akár bizonytalanul), PHYS (mellék: GUESS); ha nem, GUESS.

Koordináták: a kamera 0°-ról néz; a kép jobb oldala = +x. 0°-os bábu: a kamera és a torony között, a torony felé
néz (háttal a kamerának) → a bábu balja = a kép bal oldala. 180°-os bábu: a torony mögött, a torony (és a kamera)
felé néz → a bábu balja = a kép jobb oldala. A csapdakör „away” jelenetein fordítva.
