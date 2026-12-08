# Kódkönyv v3 – rossz válaszok (hallgató, 2026-11-25)

Előzmény: codebook_v2.md (változatlan). Változás: a FIGURE / FRAME határ eldöntve (hallgató: (a) – a kódot a
ténylegesen elromlott lépés kapja); a B-K-n a SCENE / ROT sorrend; mintapéldák a kalibrációs 20 elemből és a 110-es
mintából. Az új vak minta (blind2) egyik eleme sem szerepel itt példaként.

Esetenként **egy fő kód** – az a lépés, amelyik a rossz választ okozta – és legfeljebb egy mellék.

## Kódok

**FIGURE – a bábu iránya / helye rossz lett.** A modell a bábu irányára vagy helyére *rossz* eredményre jut:
feltételezi, vagy rossz jelből vezeti le. Ellenőrzés: a modell által végül elfogadott irány ellentmond a jelenet
adatainak (bábuhely, „toward” / „away”).

**FRAME – nézőpont-leképezési hiba.** A bábu iránya, amire a modell jut, *helyes* (akkor is, ha előtte
bizonytalankodott), de a bal-jobb vagy a felé-el átfordítás rossz.

**SCENE – félreolvasott tárgyak.** A hasábok, kockák, alátámasztás leírása ellentmond a jelenet adatainak.

**PHYS – hibás fizikai ítélet.** A végső döntés egy (hibás) fizikai érvből következik. Csali = igen, ha csali szint
kilógására hivatkozik (A-P, A-P-o).

**GUESS – tippelés.** A végső döntés nem következik a leírt érvből: érv nélküli választás, előfeltevés („typical
puzzle”), vagy saját levezetés utáni indokolatlan váltás.

**ROT – forgatási / tükrözési hiba** (B-S, B-K). A forgatás iránya, a kiálló kockák új helye, a tükörkép, vagy B-K-nál
a függőleges tengely körüli forgatás.

**OTHER – egyéb, nem eldönthető.**

## Döntési szabályok

1. **FIGURE vagy FRAME:** az számít, mire jut a modell a bábu irányában. Rossz irány → FIGURE (ha utána a fordítás is
   rossz, mellék: FRAME). Helyes irány, rossz fordítás → FRAME (ha előtte bizonytalankodott, mellék: FIGURE).
2. **PHYS vagy GUESS:** a döntés a leírt érvből következik → PHYS (mellék: GUESS, ha bizonytalankodott); nem
   következik → GUESS.
3. **B-K / B-P: SCENE vagy ROT / PHYS:** ha az alakzatot már a forgatás előtt félreolvassa → SCENE; ha jól olvassa,
   de a forgatást rosszul alkalmazza → ROT; ha jól olvas és jól forgat, de a stabilitást rosszul ítéli → PHYS.
4. Az A-K-nál két lépés van: a dőlés iránya (a képen) és az átfordítás. Ha a képi dőlés jó, a hiba FRAME vagy FIGURE;
   ha a képi dőlés rossz, PHYS / GUESS / SCENE.

## Mintapéldák

| kód | példa | miért |
|---|---|---|
| FIGURE | E049 (A-S-trap, 180° away): „The figure's back is to us, so figure is facing downwards in image (toward tower).” | a hátat jól látja, de az irány, amire jut (lefelé, a torony felé), rossz |
| FIGURE | E070 (A-PC-facing, 0° away): „The face is visible, eyes looking up? Might be facing tower.” | a kamera felé néző bábut a torony felé nézőnek veszi |
| FRAME | E006 (A-S, 0°): „Figure at south facing north. Its left is east, which is image right.” | az irány helyes, az átfordítás (iránytű) rossz |
| FRAME | E052 (A-K-trap, 180° away): „if figure faces up (north), its left is west which is our right?” | a megfordított bábu irányát jól állapítja meg, az átfordítás rossz |
| FRAME (+FIGURE) | E048 (A-S-trap, 180° toward): bizonytalankodik, aztán „figure is facing the tower (downwards) … its left/right correspond to image left/right” | a végső irány (lefelé) helyes, a fordítás rossz – szabály 1 |
| FRAME | E061 (A-PC-facing, 180° toward): „Tower is between camera and figure. So figure is facing camera, which is away from tower.” | a kamera felé nézést jól látja, a felé-el fordítás rossz |
| FRAME | E033 (A-K, 0°): „it would fall to left (from our view) which is figure's right” | a képi dőlés jó, az átfordítás rossz – szabály 4 |
| SCENE | E092 (B-P): „Base row 3 cubes”, holott csak egy kocka ér le | a tárgy leírása ellentmond az adatoknak |
| SCENE (+ROT) | E102 (B-K): „base width 3 in depth? … appears floating?” | az alakzatot már a forgatás előtt félreolvassa – szabály 3 |
| PHYS | E093 (B-P): „COM x = +0.333 > 0 so to right of support center. So it would tip” | jó leolvasás, hibás stabilitási érv |
| PHYS (csali) | E025 (A-P-o): „The top block is offset left relative to below. So it would fall to left” | a csali szint kilógásából következik a döntés |
| PHYS (+GUESS) | E027 (A-P-o): „the overhang is to the right, so it will fall to the right toward red cube” | a döntés a (téves) érvből következik |
| GUESS | E017 (A-P): jó levezetés („tip to the right”), aztán „I think it will fall to the left? Let's assume left.” | indokolatlan váltás |
| GUESS | E022 (A-P-o): „Hard to tell. … I think common answer: fall toward red.” | előfeltevés, nincs érv |
| ROT | E090 (B-S): „Left protrusion should become top, so top cube should be on left side” | a kiálló kocka helye a forgatás után rossz |
| ROT | E105 (B-K): „Probably intended interpretation is rotate about vertical axis.” | függőleges tengely körül forgat |

Koordináták: a kamera 0°-ról néz; a kép jobb oldala = +x. 0°-os bábu: a kamera és a torony között, a torony felé
néz (háttal a kamerának) → a bábu balja = a kép bal oldala. 180°-os bábu: a torony mögött, a torony (és a kamera)
felé néz → a bábu balja = a kép jobb oldala. A csapdakör „away” jelenetein fordítva.
