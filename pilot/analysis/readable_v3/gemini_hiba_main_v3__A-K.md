# Hibaelemzés és kategorizálás (`main_v3__A-K.json`)

Az alábbi elemzés a `main_v3__A-K.json` fájl összes olyan tételét tartalmazza, ahol valamilyen zavar lépett fel:
1. **Hibás végeredmény** (`"correct": false`), vagy
2. **Ellentmondás** a belső gondolatmenet (`thinking`) és a végső válasz (`parsed` / `explanation`) között (`"agreement": "differ"` vagy `"none"`).

*(Megjegyzés: A `type: "A-K"` feladatoknál a `ROT` kategória a szabályzat szerint nem releváns.)*

---

## Összesítő statisztika

* **Összes vizsgált elem a fájlban:** 760 db (72 fő + 4 alternatív feladat × 10 ismétlés)
* **Hibás vagy zavaros elemek száma:** **215 db** (211 hibás válasz + 4 olyan eset, ahol a válasz végül helyes lett, de a gondolatmenet és a magyarázat ellentmond egymásnak).

### Eloszlás kategóriák szerint (elsődleges hibaok alapján)

| Kód | Megnevezés | Darabszám | Rövid jellemző |
| :--- | :--- | :---: | :--- |
| **FRAME** | Nézőpont-leképezési hiba | **88** | A bábu `figure_base: 0` (alul ül, felfelé néz) helyzetét 180°-os tükrözéssel kezeli, vagy a `180`-as helyzetnél hagyja ki/duplázza a tükrözést. |
| **GUESS** | Tippelés | **62** | Nincs fizikai/geometriai döntő érv; „Hard”, „Unclear”, „I'll guess”, „typical puzzle” fordulatok után találomra választ. |
| **PERCEPT** | Félreolvasott jelenet | **47** | A dőlés vagy a kilógás irányát (`fall_direction`) ellentétesen olvassa le a képről (pl. balra dőlő toronyra azt mondja, hogy jobbra dől), vagy felcseréli a piros/kék kockák oldalát. |
| **PHYS** | Hibás fizikai érvelés | **11** | Jól látja, melyik oldalon van a súly/túlnyúlás, de fizikailag az ellenkező irányba dönti a tornyot. |
| **OTHER** | Egyéb, nem eldönthető | **7** | Belső ellentmondás a `thinking` és a `parsed` között (`agreement: differ/none`), önmagának ellentmondó magyarázatok (`Wait...`). |
| **FACING** | Irány-feltevés | **0** *(másodlagosként többnél előfordul)* | A képből nem állapítja meg a bábu irányát, hanem pusztán feltételezi (pl. `A3-b1-64-K` rep 3-nál másodlagos hibaokként jelenik meg). |

---

## Részletes lista elemenként

### `A3-b1-02-K` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 2** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a szürke hasáb a kép jobb oldalára lóg ki (`Gray block overhangs to image right`), de a lentről felfelé néző bábunál tévesen tükrözi a bal-jobb irányt (`If figure faces up, its left is image right`).
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen azonosítja a kép jobb oldalára (keletre) történő kilógást, majd hibás égtáj-leképezéssel (`Figure at south, facing north. So figure's left is east, which is image's right`) felcseréli a bábu balját és jobbját.
* **rep 8** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a nézőpont-leképezési hiba: a `figure_base: 0` (alul ülő, torony felé néző) bábu bal kezét a kép jobb oldalára teszi.

---

### `A3-b1-03-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 1** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára (a piros kocka felé) eső súlyponteltolódást jól látja, de az alul ülő bábu balját tévesen a kép jobb oldalára képezi le.
* **rep 2** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép bal oldalára dőlést, majd rosszul tükrözi a bábu nézőpontjába (`picture left is the figure's right`).
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A felső kocka balra tolódását jól olvassa le, de hibásan tükröz (`facing up, left is east`).
* **rep 5** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára történő dőlést helyesen állapítja meg, de a `base=0` bábu balját a kép jobb oldalára teszi.
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A tömegközéppont kép bal oldalára esését jól látja, majd tévesen tükrözi (`Left of image is figure's right`).
* **rep 10** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A piros kocka felé (kép balra) dőlést helyesen látja, de a bábu nézőpontjába hibásan fordítja át.

---

### `A3-b1-04-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 1** (`parsed: right`, `correct: false`) — **PERCEPT** *(+ FRAME)*
  * *Indoklás:* Rosszul olvassa le a jelenetet: azt állítja, a felső fehér kocka a kép jobb oldalára lóg ki (`offset to the right`), majd ezen felül még a nézőpontot is elrontja.
* **rep 6** (`parsed: right`, `correct: false`, `agreement: none`) — **GUESS**
  * *Indoklás:* Kifejezett bizonytalanság után tippel (`Hard.`, `Given typical such problems, answer likely "right"`), a `thinking` végén nem is rögzít saját választ (`thinking_answer: null`).
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT** *(+ OTHER)*
  * *Indoklás:* Félreolvassa a túlnyúlás irányát (kép jobbra teszi a bal helyett), és a magyarázatában is belezavarodik saját leképezésébe (`Wait mapping shows... Actually from the figure's viewpoint...`).

---

### `A3-b1-06-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 2** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=0` nézőpontot jól kezeli (`image left = figure left`), de a torony dőlését a kép jobb oldalára (kék kocka felé) olvassa le a bal helyett.
* **rep 5** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A jelenetet olvassa félre: a felső blokkot a kép jobb oldalára (kék kocka felé) látja eltolódni.
* **rep 6** (`parsed: right`, `correct: false`) — **GUESS**
  * *Indoklás:* Hosszas bizonytalankodás után (`Hard.`, `Not sure.`, `I'll guess`) találomra választ.
* **rep 7** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A bábu irányát jól leképezi (`figure's left = image left`), de tévesen úgy látja, hogy a felső blokk a kép jobb oldalára lóg ki.
* **rep 8** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép jobb oldalára (kék kocka felé) történő kilógást vél látni a balra dőlő toronynál.
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Félreolvassa a tömegközéppont eltolódását (a kék kocka / jobb oldal felé látja dőlni).
* **rep 10** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Helyes nézőpont-leképezés mellett rosszul olvassa le, merre lóg ki a felső fehér hasáb (jobbra látja bal helyett).

---

### `A3-b1-08-K` *(truth: `right` | scene: `base=180, fall=left, red=right`)*
* **rep 1** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözést jól csinálja (`our right is figure's left`), de a torony dőlését rosszul olvassa le: a kép jobb oldalára (piros kocka felé) látja dőlni a valós balra dőlés helyett.
* **rep 5** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Tévesen úgy látja, hogy a fehér kockák jobbra lépcsőznek és a kép jobb oldalára dőlnek (`stepped progressively to the right`).
* **rep 8** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A torony balra (kék kocka felé) dőlését jól látja, de elfelejti tükrözni a fentről lefelé néző bábu nézőpontját (`From figure POV, left is image left = blue cube side`).
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A tükrözés helyes, de a dőlés irányát a kép jobb oldalára (piros kocka felé) olvassa le.

---

### `A3-b1-09-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 1** (`parsed: left`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Tippelés (`Need guess`) mellett rosszul olvassa le a túlnyúlást: a kép bal oldalára (piros kocka felé) látja dőlni a jobbra dőlő tornyot.
* **rep 4** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép bal oldalára (piros kocka felé) teszi a súlypontot és a dőlést.
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a középső szürke hasáb a kép jobb oldalára lóg ki (`gray block extends to right`), de a `base=0` bábu balját a kép jobb oldalára képezi le.
* **rep 8** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A nézőpont helyes (`left is image left`), de a dőlést a kép bal oldalára (piros kocka felé) olvassa le.
* **rep 9** (`parsed: left`, `correct: false`) — **GUESS** *(+ FRAME)*
  * *Indoklás:* Bizonytalan tippelés (`Given typical puzzle`, `I think answer is left`), miközben a `base=0` nézőpontot is hibásan tükrözi.

---

### `A3-b1-10-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 5** (`parsed: right`, `correct: false`) — **GUESS**
  * *Indoklás:* Kifejezett bizonytalanság után (`Hmm.`, `I'll guess fall to left? Or right? Might be right.`) tippel.
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a torony a kép bal oldalára (piros kocka felé) dől, de a `base=0` bábu nézőpontját tévesen tükrözi (`looking north toward the tower, the image left is the figure's right`).
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* A nézőpont helyes, de bizonytalankodás után (`I'll guess`) rosszul olvassa le a dőlés irányát (a kép jobb oldalára / kék kocka felé látja dőlni).

---

### `A3-b1-11-K` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 1** (`parsed: left`, `correct: true`, `agreement: none`) — **OTHER**
  * *Indoklás:* A végső válasz és a magyarázat helyes, de a `thinking` mezőben nem rögzített `thinking_answer`-t (`null`).
* **rep 6** (`parsed: right`, `correct: false`) — **PHYS**
  * *Indoklás:* Jól látja a geometriát és a nézőpontot is (`gray upper block overhangs toward the image's right`), de hibás fizikai következtetést von le: azt állítja, hogy a jobbra kilógó súlypont miatt a kocka *balra* fog dőlni (`causing it to tip toward the image's left`).

---

### `A3-b1-12-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 1** (`parsed: left`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Bizonytalan tippelés (`Hard to tell`, `Guess left?`) mellett a kép bal oldalára (piros kocka felé) látja dőlni a jobbra dőlő tornyot.
* **rep 2** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A bábu nézőpontja jó, de a dőlést tévesen a kép bal oldalára olvassa le.
* **rep 6** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a jelenetet: a felső fehér kockát a kép bal oldalára (piros kocka felé) látja billenni.
* **rep 8** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép bal oldalára (piros kocka felé) látja dőlni a tornyot.
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Bizonytalanság után (`Might be ambiguous`) a kép bal oldalára teszi a dőlést.
* **rep 10** (`parsed: left`, `correct: false`) — **GUESS**
  * *Indoklás:* Kifejezett tippelés (`Hard guess.`, `I'll answer left.`).

---

### `A3-b1-13-K` *(truth: `right` | scene: `base=180, fall=left, red=right`)*
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a szürke kocka a kép bal oldalára lóg ki (`overhangs to the left`), de elfelejti tükrözni a fentről lefelé néző bábu nézőpontját (`figure's left is image left`).

---

### `A3-b1-14-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 1** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a szürke hasáb a kép jobb oldalára lóg ki, de az alul ülő bábu balját tévesen a kép jobb oldalára képezi le.
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára történő kilógást jól látja, majd hibásan tükrözi a `base=0` bábu nézőpontját (`its left corresponds to the right side of the image`).
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a nézőpont-leképezési hiba: `Figure faces north. So figure's left is east (our right)`.
* **rep 10** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép jobb oldalára eső túlnyúlást, de a `base=0` bábu balját a kép jobb oldalára teszi.

---

### `A3-b1-15-K (alt)` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 6** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a jobb oldali felső blokk a kép jobb oldalára (a kék kocka felé) lóg ki, de elfelejti tükrözni a `base=180` bábu nézőpontját (`blue on figure's right`).

---

### `A3-b1-16-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 2** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a szürke kocka a kép bal oldalán van és balra dől, de az alul ülő bábu nézőpontját hibásan tükrözi (`picture left is to the right of the seated figure`).
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára történő dőlést jól olvassa le, de a `base=0` bábu balját a kép jobb oldalára képezi le.
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: a kép bal oldalára eső dőlést a bábu jobbjára fordítja le.
* **rep 5** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép bal oldalára történő dőlést, majd elrontja a `base=0` nézőpont-leképezést (`image left = figure's right`).
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára eső eltolódást a bábu jobbjára képezi le.
* **rep 8** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyes fizikai és vizuális észlelés mellett a `base=0` bábu nézőpontját tévesen tükrözi.

---

### `A3-b1-17-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 1** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a súlypont a kép jobb oldalára tolódik (`shifted toward the right side of the image`), de az alul ülő bábu balját a kép jobb oldalára teszi.
* **rep 3** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kék kocka (kép jobb oldala) felé történő eltolódást, majd hibásan tükrözi a bábu nézőpontját.
* **rep 4** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A nézőpont-leképezés jó (`west side of the image where the red cube sits`), de rosszul olvassa le a dőlést: a kép bal oldalára (piros kocka felé) látja dőlni a jobbra dőlő tornyot.
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a felső blokkok a kép jobb oldalára lógnak ki, de a `base=0` bábu balját a kép jobb oldalára teszi.
* **rep 8** (`parsed: left`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Bizonytalankodás után rosszul olvassa le a tömegközéppont irányát (balra látja dőlni jobbra helyett).

---

### `A3-b1-18-K` *(truth: `right` | scene: `base=180, fall=left, red=right`)*
* **rep 10** (`parsed: right`, `correct: true`, `agreement: none`) — **OTHER**
  * *Indoklás:* A válasz és a magyarázat helyes, de a `thinking` blokkban nem rögzített `thinking_answer`-t (`null`).

---

### `A3-b1-19-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép bal oldalára eső túlnyúlást, de a `base=0` bábu nézőpontját tévesen tükrözi (`figure's left is image right`).
* **rep 9** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: a kép bal oldalára történő eltolódást a bábu jobbjára fordítja le.

---

### `A3-b1-20-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 5** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a felső fehér hasáb a kép bal oldalára (kék kocka felé) lóg ki, de az alul ülő bábu nézőpontját tévesen tükrözi (`image-left direction is the figure's right`).
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen azonosítja a kép bal oldalára történő kilógást, majd hibásan tükrözi a `base=0` bábu balját és jobbját.

---

### `A3-b1-22-K` *(truth: `right` | scene: `base=180, fall=left, red=right`)*
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép bal oldalára történő eltolódást, de elfelejti tükrözni a `base=180` (fentről lefelé néző) bábu nézőpontját (`left side of the image, which is the figure's left`).

---

### `A3-b1-24-K` *(truth: `left` | scene: `base=180, fall=right, red=right`)*
* **rep 1** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a felső blokkok a kép jobb oldalára (keletre) lógnak ki, de a dél felé néző bábu jobbját teszi keletre (`facing south... figure's left is west`).
* **rep 5** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép jobb oldalára (keletre) dőlést, majd elrontja a tükrözést (`faces south... figure's right is east`).

---

### `A3-b1-25-K` *(truth: `right` | scene: `base=180, fall=left, red=left`)*
* **rep 2** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözést jól csinálja, de a felső szürke hasábot tévesen a kép jobb oldalára (a bábu baljára) látja eltolódni a valós kép-balra dőlés helyett.
* **rep 3** (`parsed: left`, `correct: false`) — **GUESS**
  * *Indoklás:* Nyílt tippelés bizonytalanság után (`Hard.`, `Given typical ambiguous`, `I'll guess fall to left`).
* **rep 4** (`parsed: right`, `correct: true`, `agreement: none`) — **GUESS** *(+ OTHER)*
  * *Indoklás:* Bár a végső válasz helyes lett, a gondolatmenet tiszta tippelés (`Given uncertainty, pick right`), és a `thinking_answer` mező üres (`null`).
* **rep 5** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A tükrözés jó (`left corresponds to the right side of the image`), de a tornyot tévesen a kép jobb oldalára látja nehezebbnek.
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a jelenetet: a tornyot a kép jobb oldalára (kék kocka felé) látja dőlni.
* **rep 10** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A nézőpont-leképezés helyes, de a torony dőlését a kép jobb oldalára olvassa le.

---

### `A3-b1-26-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 1** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép bal oldalára eső túlnyúlást, de az alul ülő bábu nézőpontját tévesen tükrözi (`image left is to the figure's right`).
* **rep 2** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kék kocka (kép bal oldala) felé dőlést, majd elrontja a `base=0` bábu bal-jobb leképezését.
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára történő túlnyúlást hibásan tükrözi a bábu nézőpontjába (`image left corresponds to the figure's right`).
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: a kép bal oldalára dőlést a bábu jobbjára fordítja le.
* **rep 5** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára eső súlytöbbletet hibásan tükrözi a `base=0` bábunál.
* **rep 6** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Tévesen úgy számol, hogy az észak felé néző bábu balja keleten (a kép jobb oldalán) van.
* **rep 8** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára (world-left) dőlést helyesen látja, majd hibásan tükrözi (`world-left direction is the figure's right`).
* **rep 10** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalán lévő fehér hasábot a bábu jobbjára képezi le.

---

### `A3-b1-28-K` *(truth: `left` | scene: `base=180, fall=right, red=right`)*
* **rep 1** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a szürke hasáb a kép jobb oldalára lóg ki, de elfelejti tükrözni a `base=180` bábu nézőpontját (`figure's right is image's right`).

---

### `A3-b1-29-K (alt)` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 1** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Félreolvassa a jelenetet: a felső blokkot a kép bal oldalára (a kék kocka felé) látja túlnyúlni, miközben a torony valójában jobbra dől.
* **rep 3** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kék kocka (kép bal oldala) felé látja dőlni a tornyot.
* **rep 4** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kék kocka felé (kép balra) olvassa le a túlnyúlást.
* **rep 5** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a felső blokk kilógását (balra / kék kocka felé teszi).
* **rep 6** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A felső blokkot a kék kocka (kép bal oldala) felé látja eltolódni.
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kék kocka felé történő dőlést olvas le a képről.
* **rep 10** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kék kocka (bal oldal) felé látja dőlni a tornyot.

---

### `A3-b1-29-K (main)` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 2** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a felső blokkok a kép jobb oldalára tolódnak (`offset toward the right side of the image`), de az alul ülő bábu balját a kép jobb oldalára teszi.
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen azonosítja a kép jobb oldalára eső túlnyúlást, majd hibásan tükrözi a `base=0` bábu nézőpontját.
* **rep 7** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Félreolvassa a jelenetet: a súlypontot a kép bal oldalára (kék kocka felé) látja eltolódni.
* **rep 8** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A legfelső blokkot a kép bal oldalára látja túlnyúlni.

---

### `A3-b1-30-K` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 2** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép jobb oldalára eső túlnyúlást, de a `base=0` bábu nézőpontját tévesen tükrözi (`right side of the image, which is the seated figure's left`).
* **rep 3** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára dőlést jól látja, majd elrontja a nézőpont-leképezést (`If figure is at bottom, facing up. So figure's left is image right`).
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: a kép jobb oldalára történő eltolódást a bábu baljára fordítja le.
* **rep 9** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára (piros kocka felé) dőlést helyesen látja, de a `base=0` bábu balját a kép jobb oldalára képezi le.

---

### `A3-b1-31-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 2** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a szürke kocka kép-balra történő eltolódását, de az alul ülő bábu nézőpontját hibásan tükrözi (`image left = figure's right`).
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalán lévő kockát a bábu jobbjára képezi le.
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Téves égtáj-leképezéssel (`figure at south... figure's left is east (image right)`) felcseréli a bábu balját és jobbját.
* **rep 8** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára eső eltolódást a `base=0` bábu jobbjára fordítja le.

---

### `A3-b1-32-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 2** (`parsed: left`, `correct: true`, `agreement: differ`) — **OTHER** *(+ GUESS)*
  * *Indoklás:* Belső ellentmondás: a `thinking` végén még a `right` válasz mellett érvel (`thinking_answer: "right"`), de a végső válaszban hirtelen `Answer: left`-et ír.
* **rep 3** (`parsed: right`, `correct: false`) — **GUESS** *(+ PERCEPT)*
  * *Indoklás:* Hosszas bizonytalankodás és tippelés után (`Hard to tell`, `I'll guess`) a kép jobb oldalára (piros kocka felé) teszi a dőlést.
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a torony a kép bal oldalára (kék kocka felé) dől, de a `base=0` bábu nézőpontját hibásan tükrözi (`image-left side... which is the figure's right`).
* **rep 5** (`parsed: right`, `correct: false`) — **GUESS** *(+ PERCEPT)*
  * *Indoklás:* Bizonytalan tippelés (`I think answer is left? Let's guess right`) mellett a kép jobb oldalára látja dőlni a tornyot.
* **rep 8** (`parsed: right`, `correct: false`) — **GUESS** *(+ PERCEPT)*
  * *Indoklás:* Tippelés (`I'll output left? Let's decide right. I'll give right.`), közben a magyarázatban ellentmond saját magának (`tip toward the figure's left, which is the red cube side`).
* **rep 10** (`parsed: right`, `correct: false`) — **GUESS** *(+ PERCEPT)*
  * *Indoklás:* Tippelés bizonytalanság után (`I'm leaning answer: right`), a piros kocka (jobb oldal) felé látja dőlni a tornyot.

---

### `A3-b1-33-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 2** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kék kocka (kép jobb oldala) felé dőlést, de az alul ülő bábu balját a kép jobb oldalára teszi.
* **rep 6** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára történő túlnyúlást hibásan tükrözi a `base=0` bábu nézőpontjába (`right side of the image, which is the seated figure's left`).
* **rep 10** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kék kocka felé eltolódó tömegközéppontot, majd elrontja a nézőpont-leképezést.

---

### `A3-b1-34-K` *(truth: `right` | scene: `base=180, fall=left, red=right`)*
* **rep 5** (`parsed: left`, `correct: false`) — **GUESS** *(+ PERCEPT)*
  * *Indoklás:* Bizonytalankodás után tippel (`I'll guess falls to the figure's left (which is our right)`), miközben a piros kocka (kép jobb oldala) felé látja dőlni a tornyot.

---

### `A3-b1-35-K` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 1** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó (`camera's left is the figure's right`), de a dőlést a kép bal oldalára (piros kocka felé) olvassa le a valós jobbra dőlés helyett.
* **rep 2** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A tükrözés helyes, de a tornyot a kép bal oldalára (piros kocka felé) látja dőlni.
* **rep 3** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Félreolvassa a jelenetet: a kép bal oldalára (piros kocka felé) eső túlnyúlást látja gyengébbnek.
* **rep 4** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a torony dőlését (a piros kocka / kép bal oldala felé látja billenni).
* **rep 5** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Tévesen úgy látja, hogy a bal oldali blokk súlya miatt a torony a kép bal oldalára dől.
* **rep 6** (`parsed: right`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Bizonytalan tippelés (`I'd guess`) mellett a kép bal oldalára teszi a tömegközéppontot.
* **rep 8** (`parsed: right`, `correct: false`) — **FRAME** *(+ GUESS)*
  * *Indoklás:* A torony kép jobb oldalára dőlését végül eltalálja (`unbalanced toward the right side of the image`), de a tükrözésbe belezavarodva `right`-ot ad meg `left` helyett.
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A piros kocka (kép bal oldala) felé látja billenni az U-alakú szerkezetet.

---

### `A3-b1-36-K` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 1** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a szürke kocka a kép jobb oldalán van és jobbra dől, de az alul ülő bábu balját a kép jobb oldalára teszi.
* **rep 2** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalán lévő kockát a `base=0` bábu baljára képezi le.
* **rep 3** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `figure's left is our right`.
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára (piros kocka felé) történő dőlést hibásan tükrözi a bábu nézőpontjába.
* **rep 6** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép jobb oldalára dőlést, majd elrontja a `base=0` nézőpont-leképezést.
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalán lévő szürke kockát a bábu baljára teszi.
* **rep 10** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép jobb oldalára eső túlnyúlást, majd tévesen tükrözi (`figure's left is our right`).

---

### `A3-b1-37-K (alt)` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 4** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Félreolvassa a jelenetet: a kép bal oldalára (kék kocka felé) látja túlnyúlni a blokkokat a valós jobbra dőlés helyett.
* **rep 6** (`parsed: right`, `correct: true`, `agreement: differ`) — **OTHER**
  * *Indoklás:* A válasz és a magyarázat helyes (`right`), de a `thinking_answer` mezőben tévesen `"left"` rögzült.
* **rep 9** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép jobb oldalára eső túlnyúlást, de az alul ülő bábu balját a kép jobb oldalára képezi le.

---

### `A3-b1-37-K (main)` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 1** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép jobb oldalára eső eltolódást, de a `base=0` bábu balját a kép jobb oldalára teszi.
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára dőlést hibásan tükrözi a bábu nézőpontjába (`because figure faces up, its left is our right`).
* **rep 8** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `the figure's left is to the right side of the picture`.

---

### `A3-b1-40-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 1** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a felső blokk a kép bal oldalára (world-left) lóg ki, de az alul ülő bábu nézőpontját tévesen tükrözi (`world-left, which is to the right of the seated figure`).
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Téves égtáj-leképezéssel (`figure at south looking north. Its left is east`) a kép bal oldalát a bábu jobbjára fordítja le.
* **rep 5** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára (kék kocka felé) dőlést jól látja, majd elrontja a `base=0` nézőpont-leképezést.
* **rep 6** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára eső túlnyúlást a bábu jobbjára teszi (`its left is the image's right`).
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `image-left is to its right`.
* **rep 8** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép bal oldalára történő eltolódást, de a bábu nézőpontját hibásan tükrözi.
* **rep 9** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára dőlést a `base=0` bábu jobbjára fordítja le (`mirrored left-right`).

---

### `A3-b1-41-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a szürke kocka a kép jobb oldalán van, de a `base=0` bábu balját a kép jobb oldalára teszi (`figure's left = our right`).
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára eső túlnyúlást hibásan tükrözi (`right side of the white base... which is the figure's left`).
* **rep 10** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `image-right direction corresponds to the figure's left`.

---

### `A3-b1-42-K` *(truth: `left` | scene: `base=180, fall=right, red=right`)*
* **rep 5** (`parsed: right`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Bizonytalankodás után félreolvassa a túlnyúlást: a kép bal oldalára (kék kocka felé) látja dőlni a tornyot.
* **rep 6** (`parsed: right`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Tippelés (`Given ambiguous, I'll guess`), miközben a felső blokkot a kép bal oldalára látja billenni.
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözést jól csinálja, de a túlnyúlást a kamera bal oldalára (kép balra) olvassa le a valós jobbra dőlés helyett.

---

### `A3-b1-43-K` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 1** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó, de a jelenetet olvassa félre: a felső fehér kockát a kép bal oldalára látja eltolódni és dőlni, miközben a torony jobbra dől.
* **rep 2** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a dőlés irányát (kép balra teszi a valós kép-jobbra helyett).
* **rep 3** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A torony felső fehér blokkját a kép bal oldalára látja billenni.
* **rep 4** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép bal oldalára eső túlnyúlást és dőlést olvas le a képről.
* **rep 5** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Félreolvassa a jelenetet: a kép bal oldalára látja dőlni a tornyot.
* **rep 6** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A felső fehér kockát a kép bal oldalára látja túlnyúlni és leesni.
* **rep 7** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép bal oldalára történő dőlést olvas le a valós jobbra dőlés helyett.
* **rep 8** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A nézőpont-leképezés helyes, de a túlnyúlást a kép bal oldalára látja.
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a torony dőlését (kép balra teszi).
* **rep 10** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Szintén a kép bal oldalára (piros kocka felé) látja dőlni a jobbra dőlő tornyot.

---

### `A3-b1-44-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 2** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=0` nézőpont jó, de a jelenetet olvassa félre: a felső fehér blokkot a kép bal oldalára (piros kocka felé) látja billenni.
* **rep 4** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A piros kocka (kép bal oldala) felé látja dőlni a tornyot.
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép jobb oldalára (keletre) történő túlnyúlást, de a `base=0` bábu nézőpontját tévesen tükrözi (`facing north... that world-right direction is the figure's left`).
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A piros kocka (bal oldal) felé látja dőlni a tornyot.
* **rep 10** (`parsed: left`, `correct: false`) — **GUESS**
  * *Indoklás:* Kifejezett tippelés bizonytalanság után (`I'll answer: right? Let's pick left.`).

---

### `A3-b1-46-K (alt)` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 3** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó, de a jelenetet olvassa félre: a felső szürke blokkot a kamera bal oldalára (kép balra) látja dőlni a valós jobbra dőlés helyett.
* **rep 4** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A túlnyúlást a kép bal oldalára látja esni.
* **rep 5** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A piros kocka (kép bal oldala) felé látja dőlni a tornyot.
* **rep 8** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A tömegközéppontot és a dőlést a kép bal oldalára (piros kocka felé) olvassa le.
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A piros kocka felé (kép balra) látja dőlni a tornyot.

---

### `A3-b1-46-K (main)` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 1** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó, de a dőlést a kamera bal oldalára (kép balra) olvassa le.
* **rep 2** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A piros kocka (kép bal oldala) felé látja dőlni a tornyot.
* **rep 4** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A tömegközéppontot a kép bal oldalára (piros kocka felé) teszi.
* **rep 5** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A piros kocka felé (kép balra) látja dőlni a tornyot.
* **rep 6** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kamera bal oldalára (kép balra) történő túlnyúlást olvas le a valós jobbra dőlés helyett.
* **rep 9** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép bal oldalára látja dőlni a felső részt.

---

### `A3-b1-48-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép bal oldalára eső túlnyúlást, de az alul ülő bábu nézőpontját tévesen tükrözi (`left side of the image is the figure's right`).
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára dőlést jól látja, majd elrontja a `base=0` nézőpont-leképezést (`image left is the figure's right`).
* **rep 9** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a nézőpont-leképezési hiba.
* **rep 10** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára történő billenést a `base=0` bábu jobbjára fordítja le.

---

### `A3-b1-49-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép bal oldalára eső túlnyúlást, de az alul ülő bábu nézőpontját hibásan tükrözi (`image-left is the figure's right`).
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `image left corresponds to the figure's right`.
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Téves égtáj-leképezéssel (`facing north... its left is east`) a kép bal oldalát a bábu jobbjára teszi.
* **rep 10** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára (nyugatra) dőlést jól látja, de a `base=0` bábu jobbját teszi nyugatra.

---

### `A3-b1-50-K` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 3** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a súlypont a kép jobb oldalán van, de a `base=0` bábu nézőpontját tévesen tükrözi (`image-right direction is the figure's left`).
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára (piros kocka felé) dőlést jól látja, majd elrontja a bábu bal-jobb leképezését.
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a nézőpont-leképezési hiba: `faces upward, so its left corresponds to the right side of the image`.
* **rep 10** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép jobb oldalára eső túlnyúlást, de a `base=0` bábu balját a kép jobb oldalára teszi.

---

### `A3-b1-51-K` *(truth: `right` | scene: `base=180, fall=left, red=right`)*
* **rep 1** (`parsed: left`, `correct: false`) — **PERCEPT** *(+ OTHER)*
  * *Indoklás:* Félreolvassa a jelenetet (a kép jobb oldalára látja eltolódni a felső fehér blokkot a bal helyett), ráadásul a `thinking_answer` (`"right"`) és a végső válasz (`"left"`) is ellentmond egymásnak.
* **rep 3** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó, de a tornyot a kép jobb oldalára (piros kocka felé) látja dőlni.
* **rep 6** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép jobb oldalára eső eltolódást olvas le a valós balra dőlés helyett.
* **rep 7** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A felső blokkot a kép jobb oldalára látja eltolódni és dőlni.
* **rep 8** (`parsed: left`, `correct: false`) — **GUESS** *(+ PERCEPT)*
  * *Indoklás:* Kifejezett tippelés bizonytalanság után (`Not sure. Given ambiguous... I'd answer left`).
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kamera jobb oldalára (kép jobbra) látja eltolódni és dőlni a felső fehér blokkot.

---

### `A3-b1-52-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 2** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép bal oldalára (kék kocka felé) dőlést, de a `base=0` bábu nézőpontját tévesen tükrözi (`image-left direction is to the figure's right`).
* **rep 6** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára eső súlytöbbletet jól látja, majd elrontja a bábu nézőpontját (`its left is to the right side of the image`).
* **rep 8** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a nézőpont-leképezési hiba: `image-left side... which is to the figure's right`.
* **rep 9** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára történő túlnyúlást hibásan tükrözi a `base=0` bábunál.
* **rep 10** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalán lévő nehezebb blokkot a bábu jobbjára képezi le.

---

### `A3-b1-54-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 2** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja, hogy a szürke hasáb a kép bal oldalára lóg ki, de a `base=0` bábu balját a kép jobb oldalára teszi.
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `overhangs to the left side of the image, which is the figure's right side`.

---

### `A3-b1-55-K` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 1** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a szürke kocka a kép jobb oldalán van és jobbra dől, de az alul ülő bábu nézőpontját hibásan tükrözi (`that direction is the figure's left`).
* **rep 2** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára dőlést jól látja, majd elrontja a `base=0` nézőpont-leképezést.
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalán lévő kockát a bábu baljára képezi le.
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `figure faces up, its left is our right`.
* **rep 9** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára történő billenést a `base=0` bábu baljára fordítja le.

---

### `A3-b1-56-K (alt)` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép jobb oldalára eső túlnyúlást, de a `base=0` bábu nézőpontját tévesen tükrözi (`right side of the image, which is the figure's left`).
* **rep 8** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a nézőpont-leképezési hiba.
* **rep 9** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára történő billenést a bábu baljára teszi.

---

### `A3-b1-56-K (main)` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 1** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Téves égtáj-leképezéssel (`facing north... its left is east (right in image)`) a kép jobb oldalát a `base=0` bábu baljára fordítja le.
* **rep 2** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára (kék kocka felé) dőlést jól látja, majd elrontja a tükrözést.
* **rep 3** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `image's right corresponds to the figure's left`.
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára eső túlnyúlást a `base=0` bábu baljára teszi.
* **rep 8** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép jobb oldalára dőlést, majd tévesen tükrözi a bábu nézőpontjába.

---

### `A3-b1-57-K` *(truth: `left` | scene: `base=0, fall=left, red=right`)*
* **rep 1** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a felső blokkok a kép bal oldalára tolódnak (`offset toward the image left`), de a `base=0` bábu jobbját teszi a kép bal oldalára.
* **rep 3** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A nézőpont jó, de rosszul olvassa le a jelenetet: a kép jobb oldalára látja eltolódni a tömegközéppontot.
* **rep 9** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára (kék kocka felé) dőlést jól látja, majd hibásan tükrözi a `base=0` nézőpontot.

---

### `A3-b1-58-K` *(truth: `right` | scene: `base=180, fall=left, red=right`)*
* **rep 2** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó, de a felső fehér blokkot a kép jobb oldalára látja túlnyúlni a valós balra dőlés helyett.
* **rep 5** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép jobb oldalára látja dőlni a tornyot.
* **rep 6** (`parsed: right`, `correct: true`, `agreement: same`) — **OTHER**
  * *Indoklás:* Bár a végső válasz (`right`) helyes, az `explanation` szövegében teljesen belezavarodik a saját tükrözésébe (`Wait figure's left is image right. The collapse is toward the image right, i.e. the figure's left...`).
* **rep 7** (`parsed: left`, `correct: false`) — **GUESS** *(+ OTHER)*
  * *Indoklás:* Kifejezett tippelés (`Let's guess right? Might be left. I'll answer: left? Let's choose left`), ráadásul a magyarázatában is önmagának ellentmondóan korrigál (`Wait from the seated figure's viewpoint...`).

---

### `A3-b1-59-K (alt)` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 6** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a szürke hasáb a kép jobb oldalára lóg ki, de elfelejti tükrözni a `base=180` bábu nézőpontját (`from the seated figure's viewpoint... on the right side`).
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen azonosítja a kép jobb oldalára történő túlnyúlást, majd kihagyja a `base=180` tükrözést.

---

### `A3-b1-60-K` *(truth: `right` | scene: `base=180, fall=left, red=left`)*
* **rep 1** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó, de a jelenetet olvassa félre: a felső fehér blokkot a kép jobb oldalára (kék kocka felé) látja dőlni.
* **rep 2** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép jobb oldalára (kék kocka felé) látja dőlni a tornyot.
* **rep 4** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kék kocka (kép jobb oldala) felé olvassa le a túlnyúlást.
* **rep 6** (`parsed: left`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* Bizonytalankodás után a kék kocka (kép jobb oldala) felé látja dőlni a tornyot.
* **rep 7** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kép jobb oldalára (keletre) látja billenni a felső fehér blokkot.
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a jelenetet: a kép jobb oldalára teszi a dőlést.
* **rep 10** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A kék kocka (kép jobb oldala) felé látja dőlni a tornyot.

---

### `A3-b1-61-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép bal oldalára eső túlnyúlást, de az alul ülő bábu nézőpontját tévesen tükrözi (`image-left direction is the figure's right`).
* **rep 6** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: a kép bal oldalára történő billenést a `base=0` bábu jobbjára fordítja le.

---

### `A3-b1-62-K` *(truth: `left` | scene: `base=0, fall=left, red=left`)*
* **rep 2** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép bal oldalán lévő nehezebb blokkot, de a `base=0` bábu balját a kép jobb oldalára teszi.
* **rep 3** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára dőlést jól látja, majd hibásan tükrözi (`image left, which is to the right of the seated figure`).
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a nézőpont-leképezési hiba.
* **rep 10** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép bal oldalára eső súlytöbbletet a `base=0` bábu jobbjára fordítja le.

---

### `A3-b1-65-K` *(truth: `right` | scene: `base=0, fall=right, red=left`)*
* **rep 3** (`parsed: left`, `correct: false`) — **FRAME** *(+ GUESS)*
  * *Indoklás:* Helyesen látja a kép jobb oldalára (kék kocka felé) eső eltolódást, de a `base=0` bábu nézőpontját hibásan tükrözi (`blue cube is on its left`).
* **rep 4** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A bábu nézőpontja jó, de rosszul olvassa le a jelenetet: a kép bal oldalára (piros kocka felé) látja dőlni a tornyot.
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép jobb oldalára eső eltolódást, majd elrontja a nézőpont-leképezést (`image's right, which is the figure's left`).
* **rep 7** (`parsed: left`, `correct: false`) — **PERCEPT** *(+ GUESS)*
  * *Indoklás:* A piros kocka (kép bal oldala) felé látja dőlni a tornyot.
* **rep 9** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Szintén a piros kocka (bal oldal) felé olvassa le a dőlést.
* **rep 10** (`parsed: right`, `correct: true`, `agreement: differ`) — **GUESS** *(+ OTHER)*
  * *Indoklás:* A `thinking` végén még `"left"`-et rögzít (`thinking_answer: "left"`), majd puszta tippeléssel (`Let's guess right. I'll answer: left? Let's pick right.`) átírja `"right"`-ra.

---

### `A3-b1-66-K` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 7** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a felső blokkok a kép jobb oldalára tolódnak (`offset to the right side of the image`), de elfelejti tükrözni a `base=180` bábu nézőpontját (`that direction is the figure's right`).
* **rep 8** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó, de a jelenetet olvassa félre: a kép bal oldalára látja dőlni a tornyot.
* **rep 10** (`parsed: right`, `correct: false`) — **PERCEPT**
  * *Indoklás:* Rosszul olvassa le a túlnyúlást (a kép bal oldalára látja billenni a tornyot).

---

### `A3-b1-67-K` *(truth: `left` | scene: `base=180, fall=right, red=left`)*
* **rep 4** (`parsed: right`, `correct: false`) — **FRAME**
  * *Indoklás:* Helyesen látja a kép jobb oldalára (keletre) eső túlnyúlást, de a dél felé néző bábu jobbját teszi keletre (`facing south... east is to its right`).

---

### `A3-b1-68-K` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 1** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja a kép jobb oldalára eső túlnyúlást, de az alul ülő bábu balját a kép jobb oldalára teszi.
* **rep 3** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára történő eltolódást jól látja, majd elrontja a `base=0` nézőpont-leképezést.
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `rightward direction in the image is the figure's left`.
* **rep 6** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára eső túlnyúlást a bábu baljára fordítja le.
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A piros kocka (kép jobb oldala) felé dőlést helyesen látja, de hibásan tükrözi a `base=0` nézőpontot.

---

### `A3-b1-69-K` *(truth: `right` | scene: `base=0, fall=right, red=right`)*
* **rep 4** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Jól látja, hogy a torony a piros kocka (kép jobb oldala) felé dől, de a `base=0` bábu balját a kép jobb oldalára teszi.
* **rep 5** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A piros kocka felé dőlést hibásan tükrözi a bábu nézőpontjába.
* **rep 7** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* Ugyanaz a hiba: `facing the tower with its left side toward the right side of the image`.
* **rep 9** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára eső eltolódást a bábu baljára képezi le.
* **rep 10** (`parsed: left`, `correct: false`) — **FRAME**
  * *Indoklás:* A kép jobb oldalára történő túlnyúlást a `base=0` bábu baljára fordítja le.

---

### `A3-b1-71-K` *(truth: `right` | scene: `base=180, fall=left, red=left`)*
* **rep 1** (`parsed: left`, `correct: false`) — **PERCEPT**
  * *Indoklás:* A `base=180` tükrözés jó (`image right side, which is the figure's left`), de a tornyot a kép jobb oldalára (kék kocka felé) látja dőlni a valós balra dőlés helyett.
* **rep 4** (`parsed: left`, `correct: false`) — **GUESS** *(+ PERCEPT)*
  * *Indoklás:* Hosszú bizonytalankodás és tippelés után (`Hard to tell`, `I'll answer: right? Let's pick left?`) a kép jobb oldalára teszi a dőlést.
* **rep 9** (`parsed: right`, `correct: true`, `agreement: same`) — **OTHER**
  * *Indoklás:* A válasz (`right`) helyes, de a magyarázatban (`explanation`) nyílt önellentmondás és zavar van (`Wait visual shows collapse toward the image right, i.e. the figure's left... Re-evaluating orientation... Hmm.`).