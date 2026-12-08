# PILOT_01 – előregisztráció v1

**Státusz: BEFAGYASZTVA (2026-10-27 09:15 CET; a hallgató jóváhagyásával: „jók így, mehet a befagyasztás”).** A befagyasztás után ez a fájl nem változik. Az eltéréseket dátummal a 12. pontba írjuk, egy külön fájlban (`PREREG_v1_elteresek.md`), hogy ennek a fájlnak a lenyomata érvényes maradjon.

**A befagyasztás időpontja (fontos):** a PREREG a PC-szakasz **adatgyűjtése után**, de **mielőtt bárki megnézte volna a válaszokat** fagy be. Ez eltér a spec v5 12.2/1. pontjától, ahol a PC-szakasz előtti befagyasztás szerepel. A hallgató döntött így 2026-10-26-án (`run_log.md`).
- A döntési szabályokat (küszöbök, PC-szabály, V1–V4) a spec v5 már az adatgyűjtés előtt rögzítette (SHA-256 `340f2cf3…7d7d`, a naplóban 2026-10-25-i bejegyzéssel).
- A PC-futások alatt a konzol csak a hívásidőket mutatta. A technikai ellenőrzéshez csak darabszámot, hibát, időt, leállási okot és tokenszámot néztünk, válaszszöveget és helyességet nem.
- A **J1–J8** pontok (7. pont) újak, és a spec v5-ben nem szerepelnek. Ezeket a PC-adatok birtokában, de a válaszok ismerete nélkül rögzítjük.

A fogalmak, az ingerek és az indoklások forrása a `docs/PILOT_01_spec_v5.md`. Ez a dokumentum csak azt rögzíti, ami a kiértékelést meghatározza.

## 1. Kérdés
A pilot azt dönti el, hogy **melyik irányban mérhető** a kompozíciós rés: A-ban (perspektívaváltás × stabilitás) vagy B-ben (forgatás × stabilitás). Hipotézisvizsgálatot nem végzünk. Az eredmény a nagyságrendet mutatja meg: mely összetevőket kezelik a modellek a véletlennél jobban (spec 1. pont).

## 2. Ingeranyag (lenyomatok, SHA-256)
| fájl | SHA-256 |
|---|---|
| `pilot/items/v2/items.jsonl` (370 item) | `38cde6abfb418bfd23fea4a24591cce45b8a166665d9c74792e9276173a19129` |
| `pilot/items/v2/scenes.jsonl` | `27c013e8f5714aa8e6798c784aa786858007ce71257c19c2f6475be126b2b264` |
| `pilot/items/v2/physics.jsonl` | `3b1e180cd2bc8126d49f717f9d0995a808301a22ca7981e0648e32f5388c4c76` |
| `pilot/items/v2/manifest.json` | `6ac50b0a166df7d7432d9f1d5aa568b8ba28fcb062627cc53902a98fab8c2c3f` |
| `pilot/images/v1/render_manifest.json` | `94001e389298bf8fe92ce610e0bba14123ab262b7be89290d40d7d25468d1414` |
| `pilot/images/v1/compose_manifest.json` | `9524a534af0e82dec7c88c4e6d07928e40ed6fe60f5ecf3551e10c4aa54e8d89` |
| `pilot/images/v1/*.png` (460 fájl; a név szerint rendezett `sha256sum` kimenet lenyomata) | `7686f0d957792c4249da6fc31e295a899278395396f5a0a91015e0d8c5ad31b8` |
| `pilot/pipeline/questions_v2.json` (kérdés- és alt szövegek) | `750b2edacb2c57c6bef69c34f0b54b5633c8db0f6750923d4e34c13eff662be2` |
| `pilot/checks/v1/simulation.jsonl` | `d0503901122875e5ea6e989bd83994374305c2d26244af3804a0808875285c43` |
| `docs/PILOT_01_spec_v5.md` | `340f2cf3734e6d590b3b83749045837a914c516aafac48915c18be65a9c79d7d` |

## 3. Sorrend és promptérzékenységi itemek
| fájl | SHA-256 |
|---|---|
| `pilot/runs/order_v1/run_order_pc.jsonl` (130 PC-item) | `ed535402cbc6d01b919287986b2624b61ea2d6baed9a48c367951f9e0c8c7c1a` |
| `pilot/runs/order_v1/run_order.jsonl` (240 + 20 alt = 260 egység) | `443d2ed1c293571d06e375e61053204bfdc39ef936aedbfff273eb6fb22f9457` |
| `pilot/runs/order_v1/ps_items.json` | `b289da4a829dcafab5f396de68b9a377114774c91010f810342119437cfd8da3` |
| `pilot/runs/order_v1/manifest.json` (PS_SEED = 1, ORDER_SEED = 1) | `19686da232ca87f43a170ee91a69ae7dc2b348db385b4b81129c68aa1a8ac7f3` |

A 20 promptérzékenységi item a következő:

| típus | itemek |
|---|---|
| A-S | A14, A28, A36, A05 |
| A-P | A18, A14, A34, A24 |
| A-K | A01, A22 |
| B-S | B30, B06, B32, B25 |
| B-P | B35, B27, B22, B05 |
| B-K | B33, B31 |

## 4. Modellek és beállítások
| modell | backend | digest / verzió | R |
|---|---|---|---|
| `minicpm-v4.5:8b` | Ollama 0.40.0 | `0c40168f46d1cbf5cec399d8ced34b6d3347a79f69306866efa44203c08eeda3` | 30 |
| `ornith-1.5:9b` | Ollama 0.40.0, `num_gpu: 999` | `e5df7dcdd8a263994df62d610317e07be0d6af23f96fcbd8543273058fce575e` | 30 |
| `qwen3.8:27b` | Ollama 0.40.0 | `aaee06c39dcf2437cde036998d960e1fc1494b8191be7cc9657d01e509097813` | 10 |
| `claude-opus-5-5` | Claude Code CLI 2.1.310 (`-p`, az eszközök tiltva, safe mode, nincs mentett munkamenet) | – (a jelentett modellazonosító hívásonként rögzítve) | 10 |

- **R-szabály**, mérve a 4.5 próbán (2026-10-26, 20 új képes hívás): ha a medián hívásidő t ≤ 3 s, akkor R = 30, különben R = 10. A mért értékek: MiniCPM 1,92 s, Ornith 2,18 s, Qwen 17,45 s, Claude 4,29 s. A fő futás 20 alt változata minden modellnél R = 10.
- **Ollama:** temperature 0,7, seed = az ismétlés sorszáma, `think: false`, `num_predict` 300.
- **Claude:** a temperature és a seed nem állítható.
- **Rendszerprompt:** „You are taking a visual reasoning test. Each question refers to one image of a rendered 3D scene. Follow the answer format exactly.”
- **Felhasználói üzenet:** kép + bevezető + kérdés + formátumutasítás. A formátumutasítás: „Reply in exactly two lines. Line 1: "Answer: " followed by exactly one of: {opciók}. Line 2: "Explanation: " followed by 1-3 sentences explaining your answer.” Az opciók rögzített sorrendben jönnek a `questions_v2.json`-ból.
- Minden hívás független, előzmény nélkül.
- A kód: `pilot/pipeline/run.py` (SHA-256 `f69e9505dd10720e5ff71dd2d8b0a7e6a9942a363fc21c8b2aecb92d0c7998af`, a PC-szakasz utáni állapot).

## 5. Futtatási menet
1. **PC-szakasz:** mind a 130 PC-item a fő szöveggel, minden modellnél. **Kész (2026-10-26/27)**, a nyers fájlok lenyomata a `run_log.md`-ben van.
2. **PC-döntés** a 6. pont szerint. Ha kell, **egy** alt újrapróba (`--phase pc_alt`): csak az elbukott kapuzó típus fut, ugyanazzal az R-rel és ugyanabban a sorrendben, a `questions_v2.json` alt szövegével. További átfogalmazás nincs.
3. **Fő futás:** a `run_order.jsonl` mind a négy modellnél, azoknál is, amelyek a PC-n elbuknak (12.1 (a)).
4. **Nincs eredményalapú megállás.** Technikai elakadásnál a befejezett egységekkel elemzünk, és a lefedettséget közöljük. A technikai hibákat a futás végén egy `--retry-errors` kör pótolja.

## 6. Percepciós szabály (PC-kapu)
Egy modell egy irányban akkor értelmezhető, ha teljesülnek a következők:
- **A:** A-PC-cube ≥ 0,90, **és** A-PC-figure ≥ 0,90, **és** a 10 „away” A-PC-figure-item p_i-átlaga ≥ 0,80;
- **B:** B-PC-2 ≥ 0,90.

A szabály részletei:
- **Tájékoztató típus:** a B-PC-1 (n = 10) csak tájékoztató, a kapuban nem szerepel.
- **Alt újrapróba:** ha egy kapuzó típus a fő szöveggel elbukik, az alt szöveggel még egyszer lefut. A típus akkor teljesül, ha az alt eredmény átlépi ugyanazt a küszöböt. Mindkét eredményt közöljük. Legalább 15 százalékpontos eltérésnél a modell a megfogalmazásra érzékeny.
- **Kizárás (12.1):** az a modell, amelyik az alt szöveggel sem teljesíti a kaput, az adott irány döntéséből **kimarad**. A „legalább 2/3” a megmaradt modellekre vonatkozik. Ha egy irányban 2-nél kevesebb modell teljesíti a kaput, az irány nem teljesítőnek számít. Az elbukó modell adatai diagnosztikaként megmaradnak.

## 7. Pontozás és mérőszámok
- **Válaszkinyerés (PR6):** csak a válasz első sorából. A szöveget kisbetűsítjük, levágjuk a markdown-jelölést és az írásjeleket, majd az `answer:` utáni szónak pontosan egyeznie kell valamelyik opcióval. Ha nem egyezik, a válasz nem értelmezhető. A nem értelmezhető válasz **hibásnak számít**, és típusonként külön is közöljük.
- **J1 – melyik sor számít:** egy (pozíció, ismétlés) párnál az utolsó nem-hibás sor. Ha a `--retry-errors` kör után is csak hibasor van, az nem értelmezhető válasznak számít (hibás, külön számolva).
- **Pontosság:** p_i = egy item helyes válaszainak aránya az R ismétlésből; egy modell egy típuson elért pontossága a p_i-k átlaga.
- **Korrigált pontosság:** k = (pontosság − 0,5) / 0,5. Minden típus kétválasztós.
- **Többségi szavazás és konzisztencia:** a spec 7. pontja szerint, leíró mutatóként.
- **J2 – a küszöbök a pontbecslésre vonatkoznak** (az intervallumra nem), a PC-kapura és a döntési szabályra egyaránt. Az intervallumot mellette közöljük.
- **J3 – bootstrap:** a 95%-os intervallum percentilis módszerrel készül, 10 000 ismétlésből, seed = 1. Modellenként és irányonként a jeleneteket húzzuk visszatevéssel (A: 40 torony, B: 40 tárgy), és egy jelenet összes itemje együtt kerül a mintába. A PC-1 itemek saját egységként szerepelnek.
- **J4 – PC-kapu:** a fő szöveggel kapott összes R ismétlésből számolunk.

## 8. Döntési szabály (a spec v5 7. pontja és a 12.1 szerint)
1. **Használható sáv (döntő):** egy irány akkor jó, ha a PC-kapun átjutott modellek **legalább 2/3-ánál** teljesül, hogy k_S ≥ 0,30 és k_P ≥ 0,30, valamint min(k_S, k_P) ≤ 0,85.
   - Pontosságban: mindkét pontosság ≥ 0,65, és legalább az egyik ≤ 0,925.
   - k_S az A-S, illetve a B-S eredménye, k_P az A-P, illetve a B-P eredménye; mindegyik n = 40.
   - Ha csak az egyik irány teljesíti, az nyer.
   - Ha az összevont szinteken egyik irány sem teljesíti, de valamelyik nehézségi szinten (n = 20) igen, az az irány és az a szint nyer.
   - **J5:** a nehézségi szintenkénti vizsgálat ugyanez a szabály, a könnyű és a nehéz itemeken külön számolva. Ha több irány–szint pár teljesíti, a 2. pont dönt.
2. **Mozgástér:** ha mindkét irány teljesíti az 1. pontot, az nyer, amelyiknél a k̂_K = k_S · k_P nagyobb. A k̂_K-t a kapun átjutott modellek mediánjánál vesszük.
   - **J6:** páros számú modellnél a medián a két középső érték átlaga.
3. **Döntetlennél** először az ingerérvényesség (a PC-eredmény) és a megvalósítási költség dönt, utána a pozícionálás.
4. **Ha egyik irány sem jó:** nem választunk, hanem újratervezünk, a spec 7. pontjában felsorolt lehetőségek szerint. Ez is rögzítendő eredmény.
5. **A K-itemek (n = 20)** csak a padlóhatást ellenőrzik; rés-becslést belőlük nem közlünk.

## 9. Promptérzékenység
- **J7:** modellenként a 20 item egészén számoljuk, párosítva: a 20 item alt szöveges p_i-átlagát vetjük össze ugyanezen 20 item fő szöveges p_i-átlagával.
  - A fő szövegnél csak az első 10 ismétlést vesszük, hogy a mintaszám azonos legyen.
  - Ha a két átlag különbsége |Δ| ≥ 0,15, a modell érzékeny.
- Az irányonkénti bontás csak tájékoztató.
- Az érzékeny modell a döntésben marad, jelzéssel. Ha a döntés rajta múlik, ezt külön kimondjuk.

## 10. Várakozások (nem döntési bemenet, nem hipotézisteszt)
Modellenként leíró összevetéssel vizsgáljuk őket, a J3 szerinti intervallumokkal.
- **V1:** az A-K pontossága alacsonyabb, mint az A-P-é.
- **V2:** a 180°-os A-S itemeken alacsonyabb a pontosság, mint a 0°-os A-S itemeken.
- **V3:** a nehéz P-itemeken (A-P, B-P) alacsonyabb a pontosság, mint a könnyűeken.
- **V4:** a B-S pontossága alacsonyabb, mint a B-PC-2-é.
- **J8 – mikor teljesül egy várakozás:** egy várakozás egy modellnél akkor teljesül, ha a különbség az állított irányba esik. Ha a két intervallum nem fedi egymást, azt külön jelöljük. Összesítve azt közöljük, hány modellnél teljesült.

## 11. Diagnosztika, magyarázatok, korlátok (nem döntési bemenet)
- **Diagnosztika:** P kontra P-o, S-hibák a PC szerint, B-S-hibák a PC-1 és a PC-2 szerint, a válaszeloszlás (opcióhajlam). A részletek a spec 7. pontjában vannak.
- **Magyarázatok:** a kódolás a spec 7. pontja és a 12.4 szerint történik: vakon, a `physics.jsonl` referenciatényeivel, és a hallgató vak κ-mintájában a Claude-válaszok felülreprezentáltak. A kódolási útmutató példái a kódolás előtt készülnek el, a válaszok ismerete nélkül.
- **Korlátok, amelyeket már most tudunk:**
  - **A Claude valószínűleg rejtetten gondolkodik.** A 4.5 próbán a kimeneti tokenszám (medián 210) jóval több volt, mint amennyi a látható válaszhoz kell (medián 280 karakter), látható thinking blokk nem volt. Ezért a Claude a helyi modellekkel (`think: false`) csak ezzel a megkötéssel vethető össze.
  - Az R = 30-as és az R = 10-es modellek konzisztencia-mutatója nem teljesen összevethető.
  - Emberi ellenőrzés nincs, a szemrevételezés nem volt vak.
  - Az itemek tervezésében Claude segített (összeférhetetlenség).
  - A címke szimulációval ellenőrzött, nem valós fizikai.
  - A pilot csak kis és közepes nyílt modelleket és egyetlen zárt modellt vizsgál.
  - **A Qwen futásideje:** a próba alapján kb. 19 óra, a spec kb. 9,3 órás indoklásának duplája. A hallgató döntése: R = 10 marad, és a futás blokkokban halad. A PC-szakaszban, a gép újraindítása után a medián hívásidő 8,0 s volt.

## 12. Eltérések
A befagyasztás után minden eltérés dátummal a `pilot/PREREG_v1_elteresek.md` fájlba kerül, ok és hatás megjelöléssel. Ez a fájl nem változik.
