# „Már ismert” megállapítások – v2 (2026-10-03)

> v2 változás: a P03198 skálázási állítását a teljes szöveg alapján javítottam (lásd `fulltext_notes_v1.md`). A többi sor absztrakt-szintű maradt.

**Olvasottsági szint: kizárólag cím és absztrakt** (`gap/coverage_map_v1.csv`). A megállapítások az absztraktok saját állításai; a módszertanukat nem ellenőriztük. Mielőtt bármelyik a szakdolgozatba kerül, a teljes szöveget el kell olvasni.

Ezeket a megállapításokat nem érdemes újra „felfedezni”: előzményként hivatkozhatók.

## Térbeli
| Megállapítás (absztrakt szerint) | Példák |
|---|---|
| Az alapvető relációk (bal/jobb, alatt/felett) sem megbízhatók; az ember közel 100%-on van | P00754 What'sUp (2023), P04849 VSR (2023), P01060 TableTest, P00893 (CLIP bal-jobb) |
| Az egyszerű alaprelációk a legújabb reasoning-modelleknél telítődnek, a magasabb szintek nem | P00578 OmniSpatial, P00526 RocketScience, P00434 SpatialBench, P00508 SIBench |
| Perspektívaváltás (L2 VPT): erős egocentrikus torzítás; a hibák nagy része a kamera nézőpontja | P00007 FlipSet (103 VLM), P00593 ViewSpatial, P01576, P01485, P01571, P00627, P11656 |
| Mentális forgatás és térbeli vizualizáció gyenge, a 3D forgatás a leggyengébb | P00019 VisFactor, P00020 (pszichometria), P00574 STARE, P04844 (ember N=430 > ChatGPT-5/Gemini 3), P10815 |
| Objektum-orientáció: az általános térbeli benchmarkon erős modellek is közel véletlenek | P00592/P00005 DORI, P00533 RotBench (90° vs 270°), P00688 (iránytű) |
| Többnézetes integráció: egy képen közel plafon, több nézeten közel véletlen | P00355 (relatív kamerapóz), P00586 MMSI, P01542 MindCube, P00927, P01476 |
| Mélység/távolság: a függőleges képpozíciót összemossák a távolsággal (skálázással erősödik); relatív távolság jobb, mint abszolút | P00179, P00670, P00166 (konzisztens, de hibás), P02214 |
| Takarás és amodális következtetés gyenge; a skálázás és a „thinking” nem zárja a rést | P00850 O-Bench, P00635 CAPTURe, P00785 |
| Dinamikus térbeli tudás: a megfigyelő- és tárgymozgást összemossák | P01010 DSI-Bench, P02537 EgoDyn, P00042 |
| A nyelvi CoT gyakran nem segít, sőt ront a vizuális térbeli feladatokon | P11459 (17 modell, 13 benchmark), P10815, P00707, P00386 |
| A hiba egy része nyelvi oldali (lexikai torzítás, MC szelekciós torzítás, priorok) | P00168, P05059, P00119 (szürke kép kontroll) |

## Fizikai
| Megállapítás (absztrakt szerint) | Példák |
|---|---|
| Az intuitív fizika (plauzibilitás, permanencia) közel véletlen | P02590 GRASP (2023), P02584, P02722 ConservationBench (112 VLM) |
| A fizikai világ megértése általában gyenge; a commonsense jobb | P02681 PhysBench (mag), P02582 VKnowU |
| Leíró fizikai tudás ≠ prediktív/kvantitatív helyesség | P00537 DeepPHY, P02548 QuantiPhy, P02416 NICE FACT |
| A szemantikai prior felülírja a vizuális evidenciát (megtévesztő anyag, ellentmondó videó) | P11563 PriorPair, P01611 ReactHuman, P02753 |
| Benchmarkon helyes válasz percepció/fizika nélkül is lehetséges | P00493 (Physion/CLEVRER subtestek), P02530, P11239 |
| A mechanikai reasoning (fogaskerék, folyadék) a legnehezebb. **[teljes szöveg]** A legtöbb doménben a pontosság a mérettel nő; a fogaskerék és a folyadék nem skálázódik | P03198 (26 VLM) |
| Stabilitás: a bináris ítélet megy, az összetett nem | P05853/P05855, P05851 |
| Finomhangolás vagy interakciós RL nem ad általánosítható fizikai intuíciót | P02581, P02585, P00848 |

## Affordance
| Megállapítás (absztrakt szerint) | Példák |
|---|---|
| Kontextuális vagy megtévesztő („transzformatív”) affordance a leggyengébb; zárt > nyílt modellek | P02735 A4Bench |
| A szűk keresztmetszet a rész-grounding, nem az akciótudás | P03694, P03691 |
| Az interakció-orientált percepció (fogáspont, affordance-régió) gyengébb a relációknál | P00181, P01751 |

## A hipotézisekhez közvetlenül kapcsolódó előzmények (figyelmeztetés)
- **H3 (a hibák főleg percepciós vagy tudásbeliek):** sokan vizsgálták, és **ellentmondó** eredményeket kaptak.
  - Percepció mint szűk keresztmetszet: P00488 BEAR, P02537 EgoDyn.
  - A vision encoder kódolja az információt, a nyelvi modell nem használja: P02584, P00785, P00119.
  - Percepció–reasoning szétválás: P00124 CRISP.
  - Négy hibaforrás: percepció, hiányzó információ, rossz mérés, referenciakeret. Ez a 2610.01999, csak absztraktból, még nincs a korpuszban.
  
  → A H3 a jelenlegi formájában nem új. Ha marad, a pozicionálást az ellentmondás feloldására érdemes építeni.
- **H2 (a nagyobb modell nem arányosan jobb):**
  - Több cikk szerint a skálázás nem javít, vagy ront: P00850, P00020 (kisebb > nagyobb), P00179 (a torzítás nő); P03198 csak két doménben **[teljes szöveg]**.
  - Gyenge pozitív méretfüggés: P00848 **[teljes szöveg]**.
  - Más esetekben a nagyobb vagy a zárt modell jobb: P04993 ProcWorld, P00390 Cube Bench, P02735.
  
  → Részben ismert, és a kép vegyes.
- **H1 (a kombinált feladat nehezebb):**
  - Kompozíciós deficitet más képességpárokon mértek: P00007 FlipSet (a ToM és a forgatás külön megy, együtt nem); P02456 SpaCE-10 (atomi → kompozíciós, csak térbeli).
  - Lokális vs globális: P00071.
  - Reasoning vs cselekvés: P00175.
  
  → A minta ismert, a **térbeli × fizikai** pár kontrollált mérését viszont nem találtuk (lásd `gap_candidates_v1.md`).
