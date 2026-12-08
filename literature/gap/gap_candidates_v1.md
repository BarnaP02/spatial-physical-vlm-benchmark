# Hiányjelöltek – v1 (2026-10-03)

**Státusz: előzetes.** Az alap 390 benchmark/diagnosztikai cikk absztrakt-szintű kódolása (`coverage_map_v1.csv`) és négy célzott arXiv-keresés (GAP1–GAP4, `logs/queries.jsonl`). Az, hogy a mi térképünkön üres egy cella, **nem bizonyítja**, hogy a szakirodalomban sincs ilyen munka. Minden jelöltnél kell még:
- a legközelebbi cikkek teljes szövegének elolvasása;
- a hallgató Google Scholar-ellenőrzése.

Csak ezek után mondható „legjobb tudomásunk szerint”.

## A térkép fő mintázata
Térbeli és fizikai/affordance képesség együttes előfordulása ugyanabban a cikkben (absztrakt-kódolás, `gap/cooc_ids_v1.txt`):
- **Viszonylag lefedett:** reláció × affordance (10), reláció × dinamika (7), reláció × tulajdonság/kauzalitás (6–6), mozgás × dinamika (4), 3D × tulajdonság (4).
- **Majdnem üres:**
  - **perspektívaváltás × bármely fizikai képesség:** 2 (P00384 EscherVerse referenciakeret + dinamika; P01446 TouchSafeBench nézőpont + ütközés);
  - **orientáció × fizika:** 0;
  - **mentális forgatás/vizualizáció × fizika:** 1, és az sem egy feladatban (P03557: alak-illesztés eltérő anyaggal);
  - **tartalmazás, folyadék:** összesen 3, illetve 2 cikk, mind kevés térbeli kontrollal.
- Önmagában mindkét oldal **erősen lefedett**: a perspektívaváltás 82, a fizikai dinamika 36 cikkben szerepel. A hiány tehát a **kombinációban** van, nem a képességekben.

Megjegyzés: az, hogy két képesség ugyanabban a cikkben szerepel, nem jelenti, hogy egy feladaton belül kombinálták őket. A valódi kombinált feladatok száma ennél is kisebb lehet.

## Jelöltek

### A) Perspektívaváltás × fizikai előrejelzés
- **Mit mérne:** fizikai kimenetel vagy állapot megítélését egy másik nézőpontból. Példák: „a figura szemszögéből balra vagy jobbra gurul a labda?”, „X nézőpontjából látható lesz-e a leeső tárgy?”, „melyik irányba dől a torony a szemközti megfigyelőhöz képest?”.
- **Miért hiány:** a két komponens külön-külön jól dokumentált hibaforrás (egocentrikus torzítás: P00007, P00593; intuitív fizika: P02590, P02681). Együtt csak 2 közeli munkát találtunk, mindkettő alkalmazás-specifikus (P00384, P01446). A GAP1-keresés nem hozott újat.
- **Legközelebbi:** P00384 EscherVerse, P01446 TouchSafeBench, P00007 FlipSet (kompozíciós deficit más párra), P00848.
- **Megvalósíthatóság:** szintetikus jelenetek fizikai motorral (pl. PyBullet vagy MuJoCo, plusz renderelés), ahol az igazság a szimulációból jön. Ugyanazok a jelenetek tiszta térbeli és tiszta fizikai kérdésként is feltehetők, ami a kontrollált összehasonlítást is lehetővé teszi. **BSc-keretben reális.**

### B) Orientáció / forgatás × fizikai stabilitás és tartalmazás
- **Mit mérne:** fizikai következményt, amely egy tárgy orientációjától vagy elforgatásától függ. Példák: „ha 90°-kal elforgatjuk, megáll-e?”, „ebben a dőlésszögben kifolyik-e a víz?”, „melyik tájolásban stabil?”.
- **Miért hiány:** az orientáció × fizika cella 0, a forgatás × fizika cella 1. A GAP3-keresés mind a 9 találata ismert, és egyik sem kombinál. Az orientáció (P00592 DORI) és a stabilitás (P05853) külön-külön ismert gyengeség.
- **Legközelebbi:** P03198 (mechanikai reasoning: stabilitás és folyadék, forgatás nélkül), P02545 PhysicsMind (tömegközéppont), P00592 DORI, P00348 SSI-Bench.
- **Megvalósíthatóság:** a stabilitás egyszerű merevtest-szimulációval jól megoldható. Folyadékhoz renderelés vagy szimuláció kell, ez nehezebb; a tartalmazás folyadék nélkül is feltehető (pl. „belefér-e”). **BSc-keretben reális**, ha a folyadékot kihagyjuk.

### C) Módszertani keret: kontrollált „kompozíciós rés” a térbeli × fizikai párra
- **Mit mérne:**
  - Ugyanazokon a jeleneteken tiszta térbeli, tiszta fizikai és kombinált itemek.
  - Azt teszteli, hogy a kombinált teljesítmény alacsonyabb-e annál, ami a komponensekből várható. Erre példa a független komponensek modellje: a két részpontosság szorzata.
  - Ez A-ra és B-re is ráhúzható keret.
- **Miért érdekes:** ugyanezt a kompozíciós mérést más párokon már elvégezték (P00007 FlipSet: ToM × forgatás; P02456 SpaCE-10: csak térbeli). **A térbeli × fizikai párra kontrollált változatot nem találtunk.** A legközelebbi a P00848 (spatio-fizikai próbázás), ennek a teljes szövegét kell ellenőrizni.
- **Kapcsolat a H1-hez:** ez a H1 tesztelhető, nem előfeltételező formája lehetne. Arra irányuló előrejelzés, hogy a kombinált itemen elért pontosság alacsonyabb, mint a két komponens pontosságának szorzata.
- **Megvalósíthatóság:** ugyanaz, mint A/B-nél; a többletmunka a párosított item-tervezés.

### D) Tartalmazás és folyadékok térbeli kontrollal (alacsonyabb prioritás)
- **Miért hiány:** kevés cikk foglalkozik vele (tartalmazás 3, folyadék 2), és ezek sem térbeli kontrollal.
- **Miért alacsonyabb prioritás:** a folyadékok hihető renderelése és szimulációja egy BSc-keretben kockázatos.

## Javasolt következő lépés
1. A legközelebbi cikkek teljes szövegének elolvasása a jelöltek körül:
   - A-hoz: P00384, P01446, P00007;
   - B-hez: P03198, P02545;
   - C-hez: P00848, P02456;
   - és a 2610.01999.
2. A hallgató Google Scholar-ellenőrzése a kiválasztott jelölt(ek)re.
3. Döntés az irányról (a hallgató dönt). Utána következik a kapcsolódó kutatások célzott kigyűjtése és a hipotézisek újrafogalmazása.
