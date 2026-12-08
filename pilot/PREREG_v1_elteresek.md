# PILOT_01 – eltérések a PREREG v1-től

A `pilot/PREREG_v1.md` (SHA-256 `da6d24f115697dd3ed6fa33e9f391942ccf5544bf143d10af9f152d99aa8fcd1`) befagyasztva, nem változik. Ide minden eltérés dátummal kerül, ok és hatás megjelöléssel. Ehhez a fájlhoz csak hozzáfűzünk, és minden bejegyzés után a lenyomata a `run_log.md`-be kerül.

## E1 – hívásonkénti seed, a PC-szakasz újrafuttatása (2026-10-27, a hallgató döntése)
- **Eredeti (PREREG 4. pont, spec 8. pont):** Ollama seed = az ismétlés sorszáma (1…R).
- **Mit láttunk:** a PC-szakasz pontozása után (`analysis/score_pc_v1/`) az ismétlésenkénti pontosságban kiderült, hogy a helyi modelleknél ugyanazok a seedek „rosszak”, modellektől és típusoktól függetlenül: 2, 7, 13, 17, 20, 29. Ezeken a modell szinte minden itemen a kisebbségi opciót választja. Példák:
  - Ornith A-PC-figure: a többi seeden 0,82–0,86, a rossz seedeken 0,03–0,10;
  - Qwen away itemek: a többi seeden 1,00, a 2-es és a 7-es seeden 0,00.
- **Értelmezés:** azonos seed mellett minden item ugyanazt a véletlenszám-sorozatot kapja, így a válaszszó kiválasztásánál a mintavétel zaja minden itemen közös. Az R ismétlés így nem R független minta itemenként, és az eredmény a kihúzott seedeken múlik.
- **Változás:**
  - A helyi modelleknél minden hívás saját seedet kap: `sha256("item_id|variant|rep")` első 8 hex jegye egész számként, `& 0x7fffffff` (`run.py`, `seed_for`). Reprodukálható, de a hívások zaja független.
  - A három helyi modell PC-szakasza ezzel újrafut (`--phase pc_v2`, kimenet `pilot/runs/pc_v2/`), ugyanazzal a sorrenddel, R-rel, szövegekkel és beállításokkal.
  - **A PC-kaput (PREREG 6. pont) a `pc_v2` dönti el.** Az alt újrapróba és a fő futás is az új seedekkel megy.
- **Claude:** nincs seed, így a hiba nem érinti. Ha a hallgató a Claude PC-szakaszát is újrafuttatja, a kaput a `pc_v2` dönti el, és a két Claude-futás egyezése replikációként jelenik meg. Ha nem futtatja újra, a Claude kapuja a `pc` eredménye marad.
- **Változatlan:** a küszöbök, a döntési szabály, a kizárási szabály (12.1) és az alt szövegek.
- **Hatás és átláthatóság:**
  - Az eltérést egy eredmény láttán vettük észre (a PC-kapu értékei ismertek voltak).
  - A javítás a mérési eljárást érinti. Az, hogy melyik modell jut át, nem befolyásolta: az új seedek bármelyik irányba vihetik az eredményt.
  - A régi `pc` eredményt is közöljük, módszertani megfigyelésként (a seedhatás nagysága modellenként).
- **Mellékes:** a 4.2-ben (PS3) leírt állítás, hogy „az azonos seed a két szöveg zaját nem párosítja”, téves volt. Az új sémával a fő és az alt szöveg seedje eltér (a `variant` a lenyomat része), így a promptérzékenységi összevetés két független mintából áll.

## E2 – kétirányú bootstrap (2026-10-27, a hallgató döntése)
- **Eredeti (PREREG J3):** jelenetenkénti bootstrap, 10 000 ismétlés, seed = 1, percentilis.
- **Változás:** minden bootstrap-körben a jeleneteket **és** az ismétléseket is húzzuk visszatevéssel (jelenetek × ismétlések). A kör pontossága az így súlyozott helyes/összes arány. A többi beállítás (10 000 ismétlés, seed = 1, percentilis, 95%) változatlan. Kód: `score.py` v2, kimenet `pilot/analysis/score_v2/<szakasz>/`. A v1 kimenet (`analysis/score_pc_v1/`) érintetlen.
- **Ok:** az E1-ben leírt közös zaj miatt a jelenetenkénti intervallum túl szűk volt (pl. Qwen away: 0,800–0,800; kétirányú bootstrappal 0,500–1,000). Az új seedekkel a hívások zaja független, a kétirányú bootstrap ilyenkor legfeljebb kissé konzervatív.
- **Hatás:** a döntés a pontbecslésen múlik (J2), így az intervallum nem dönt. Csak a közölt bizonytalanság változik.
