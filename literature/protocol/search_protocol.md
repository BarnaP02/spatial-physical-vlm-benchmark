# Keresési protokoll – TASK 01 (szisztematikus irodalomkeresés)

Verzió: 0.6 · első rögzítés: 2026-09-28 (a keresések indítása előtt), v0.2–v0.4: 2026-09-28, v0.5: 2026-09-29, v0.6: 2026-10-02
Változások: lásd a fájl végén a „Módosítási napló” részt, illetve `logs/run_log.md`.

## 1. Kutatási kérdés a kereséshez
Mely munkák mérik vagy javítják a vision-language modellek (VLM / MLLM / LMM)
térbeli és/vagy fizikai (intuitív fizika, anyag- és objektumtulajdonságok,
dinamika, affordance) képességeit? Létezik-e olyan munka, amely a térbeli és a
fizikai reasoninget egyszerre, kompozit módon méri?

## 2. Források
| Forrás | Elérés | Keresett mezők | Megjegyzés |
|---|---|---|---|
| arXiv API | `export.arxiv.org/api/query` | cím + absztrakt (`ti:`, `abs:`) | ToS: ≤ 1 kérés / 3 s, egyetlen kapcsolat (ellenőrizve 2026-09-28, info.arxiv.org/help/api/tou.html) |
| Semantic Scholar Graph API | `/paper/search/bulk`, `/paper/{id}/references`, `/paper/{id}/citations` | cím + absztrakt | kulcs nélkül megosztott limit, kulccsal 1 RPS (ellenőrizve 2026-09-28) |
| OpenAlex API | `/works`, `title_and_abstract.search` filter | cím + absztrakt | a kulcs opcionális, de kulcs nélkül a keresés jelenleg korlátozott (2026-09-28-án 429 + „use a free API key”) |
| GitHub „Awesome” listák, survey-irodalomjegyzékek | kézi / script | – | magforrások |
| Google Scholar | **nem scriptelt** (ToS) | – | a hallgató kézzel ellenőrzi |

## 3. Időablak és típusok
- Időablak: 2023-01-01-től a keresés napjáig. A korábbi munkák csak akkor maradnak bent, ha alapműnek (`foundational = igen`) jelöljük; a jelölést indokolni kell.
- Típus (oszlop, **nem** szűrő): benchmark / eval / method / survey / other.

## 4. Lekérdezések
A lekérdezések a `protocol/queries.yaml` fájlban vannak, verziózva. Egy lekérdezés
több ÉS-kapcsolatú feltételből áll, mindegyik feltétel kifejezések VAGY-csoportja.
- Az A–C és az E csoportban: `[kulcsszó] ÉS [modell-kifejezés]`.
- A D csoportban (kombinált): `[térbeli] ÉS [fizikai/affordance] ÉS [modell-kifejezés]`.
- A modell-kifejezések egyetlen VAGY-csoportot alkotnak (vision-language model, VLM, MLLM, LMM, multimodal large language model stb.). Ez logikailag egyenértékű azzal, mintha minden szinonimát külön lekérdezésben futtatnánk, majd a találatokat egyesítenénk.
- A „benchmark / evaluation / dataset” minősítőket nem futtatjuk külön. Mindhárom forrás boolean és teljes (nem relevancia-csonkolt) keresést futtat, így a `[kulcsszó] ÉS [modell] ÉS benchmark` találatai a `[kulcsszó] ÉS [modell]` találatainak részhalmazai, tehát a külön futtatás nem hozna új cikket. Ha egy lekérdezés eléri a találati limitet (csonkolás), a minősítős változatokat is futtatjuk, és ezt naplózzuk.
- A találatokból tanult új kulcsszavak (pl. benchmark-nevek) új `query_id`-vel kerülnek a yaml-ba, dátummal és indoklással.

## 5. Citációs láncolás (snowballing)
- Magok: arXiv:2503.19707 (Mind the Gap), arXiv:2501.16411 (PhysBench), arXiv:2306.13549 (MLLM survey).
- 1. kör: a magok referenciái (backward) és hivatkozói (forward).
- 2. kör: az 1. körben „bent” vagy „talán” besorolást kapott jelöltek referenciái és hivatkozói. Ha ez túl nagy, a limitet a hallgatóval egyeztetjük.
- Elsődleges forrás a Semantic Scholar, tartalék az OpenAlex (`referenced_works`, `cites:` filter).
- v0.4 (a hallgató döntése): S2-kulcs nem szerezhető, és kulcs nélkül az S2 folyamatosan 429-et ad → S2 nincs.
  - 2. kör magjai: csak a „bent” + (`combined` VAGY `physical`) címkéjű jelöltek, fuzzy-duplikátumok nélkül (112 mag).
  - Forward: OpenAlex `cites:` (összesen ~214 hivatkozó; korlát nem kellett).
  - Backward: OpenAlex `referenced_works`, ahol van (19 mag). A többinél (arXiv-preprint, 89 mag + az 1. körből a PhysBench és a Mind the Gap) **PDF-irodalomjegyzék** (`scripts/pdf_refs.py`): pdftotext → tételek → (2. körben) témaszűrő: csak a CORE_T kifejezést tartalmazó tételek → már a korpuszban lévők jelölése → arXiv API (azonosító, majd cím-frázis) → OpenAlex-pótlás a napi keret (10 000 kredit ≈ 1000 keresés) erejéig.
  - Elfogadás: a talált cím szó szerint szerepel a tétel szövegében (arXiv-azonosítós egyezésnél nem kell).
  - Korlát: a témajel nélküli hivatkozások kimaradnak; a PDF-szétbontás hibázhat (auditnapló: `raw/pdf_refs/`).

## 6. Deduplikálás
A kulcsok sorrendje: arXiv ID → DOI → normalizált cím (kisbetűs, írásjelek nélkül).
- Az arXiv-DOI (`10.48550/arXiv.*`) arXiv ID-nak számít.
- A preprint és a publikált verzió egy rekord, és mindkét azonosító megmarad.
- Az arXiv-verziót (v1, v2 …) is rögzítjük.
- A belső `id` stabil (`P00001` …). A kulcs → id leképezést a `data/id_registry.json` tárolja.

## 7. Bekerülési kritériumok (triázs)
- **bent:** a cikk VLM/MLLM-et (vagy más multimodális modellt) vizsgál vagy javít, ÉS térbeli és/vagy fizikai/affordance képességekkel foglalkozik (benchmark, kiértékelés, módszer vagy hibaelemzés).
- **talán:** szűkebb vagy határeset: csak videó, csak robotika, csak 3D, nem LLM-alapú, de erős kapcsolódás; illetve bármi, amiről az absztrakt alapján nem dönthető el.
- **kint:** nem multimodális; nem kapcsolódik térbeli/fizikai reasoninghoz; az időablakon kívül esik és nem alapmű; vagy nincs elérhető információ.

A triázs két lépcsős:
1. **Script** (`triaged_by = script`): csak a nyilvánvaló zajt sorolja „kint”-re. Ilyen, ha a címben és az absztraktban nincs sem vizuális/multimodális, sem térbeli/fizikai/affordance kulcsszó, illetve a 2023 előtti, témajelzés nélküli cikkek. Minden más a 2. lépcsőbe kerül.
   **1b. Szigorított script-szabály** (v0.2, 2026-09-28, a hallgató döntése a jelöltszám miatt; az alkalmazás előtt rögzítve):
   - *Témaszó-lista (T):* spatial, spatially, 3d, depth, distance, orientation, perspective, viewpoint, egocentric, allocentric, mental rotation, physical, physics, dynamics, collision(s), material(s), mass, friction, affordance(s), grasp, grasping, embodied, navigation, geometry, geometric, layout, intuitive physics, stability.
   - **R1:** kint (`script-R1: gyenge témajel`), ha a címben nincs T-beli szó, ÉS az absztraktban legfeljebb 2 különböző T-beli szó szerepel.
   - **R2:** kint (`script-R2: nincs absztrakt, nincs címjel`), ha nincs absztrakt, ÉS a címben nincs T-beli szó.
   - Minden más (címtalálat, vagy az absztraktban legalább 3 különböző T-szó) a 2. lépcsőbe kerül.
   - **v0.3 módosítás (2026-09-28, a validálási minta alapján, a hallgató döntése):** az R1 csak azokra a rekordokra vonatkozik, amelyek kizárólag az OpenAlexből származnak (`source_found_in = openalex`). Indok: a mintában az R1 téves kizárási aránya az arXiv-forrású rétegben 5/63 = 7,9% (95% CI 3,4–17,3%), a csak OpenAlex rétegben 0/87 (95% CI 0–4,2%). Az arXiv-forrású R1-kizártak kézi triázsra kerülnek. Az R2 változatlan (0/50). A minta: `data/validation_sample_v1_judged.csv`. A mintabeli döntések átkerülnek a kézi triázsba.
   - **Validálás:** az R1 és R2 által kizártakból rétegzett véletlen mintát veszünk (R1: 150, R2: 50, seed rögzítve). A mintát absztrakt alapján egyenként besoroljuk. Ha a mintában a „bent” arány > 5%, a szabályt elvetjük, és a kizártakat is egyenként triázsoljuk. A becsült tévesztési arányt (és a 95%-os konfidencia-intervallumot) a korlátok között közöljük.
2. **Absztrakt-alapú besorolás** (`triaged_by = claude`, szúrópróbát a hallgató végez: `ember`). Bizonytalan esetben „talán”; találgatással nem zárunk ki. Absztrakt nélküli, címtalálatos rekordnál a cím és a venue alapján döntünk, bizonytalanság esetén „talán”.

`category_tags`: spatial / physical / affordance / embodied / combined. A „combined” címkét akkor kapja a cikk, ha ugyanazon a benchmarkon vagy kiértékelésen belül explicit módon mér térbeli ÉS fizikai/affordance képességet.

## 8. Naplózás
- `logs/queries.jsonl`: minden API-hívásról (az újrapróbálásokat is beleértve) egy sor.
- `raw/<forrás>/<query_id>_p<oldal>.*`: a nyers válaszok.
- `logs/run_log.md`: emberi, időrendi napló.

## 9. Leállási feltétel
A keresés akkor áll le, ha mindhárom teljesül:
- (a) minden lekérdezés lefutott minden elérhető forráson,
- (b) a láncolás mindkét köre elkészült,
- (c) az utolsó kb. 20 új lekérdezés nem hozott új „bent” cikket.

Ha valamelyik nem teljesül, a megállás okát rögzítjük.

## 10. Eredmények (2026-09-30, a hallgatói validálás előtt)
- Részletek: `outputs/prisma_v4.md`, `bent_by_group_v4.csv`, `included_v4.csv`, `combined_candidates_v4.md`.
- Azonosítás: 11 885 egyedi rekord a determinisztikus dedup után. A fuzzy-dedup 37 duplikátumot vont össze → 11 848 rekord.
  - Megtalálás módja: 9640 csak keresésből, 1939 csak snowballból, 306 mindkettőből.
- Szűrés:
  - script: 4938 kint;
  - absztrakt-alapú kézi triázs: 6910 rekord → 715 bent, 1650 talán, 4545 kint.
- Kombinált: 14 explicit „combined” (ebből 1 bizonytalan) + 120 térbeli és fizikai/affordance címkéjű jelölt; csak cím és absztrakt alapján.
- Telítettség (9. pont):
  - Az utolsó 20 v1-lekérdezés az új releváns rekordok 3,2%-át hozta.
  - A 2. snowball-kör és az F01–F05 lekérdezések azonban még hoztak új „bent” cikket (13, illetve 13).
  - → A telítettség **nem teljesült szigorúan**; a keresés nem tekinthető teljesnek (lásd a korlátokat).
- Függőben: a 2. lépcsős triázs hallgatói validálása (`data/review_sample_v1_blind.csv`, 50 elem).

## Módosítási napló
- 2026-09-28 v0.1 – első rögzítés.
- 2026-09-28 v0.2 – 7. pont: szigorított script-szabály (R1, R2) mintavételes validálással; ok: 8658 triázsra váró jelölt, a hallgató a hibrid eljárást választotta. 5. pont: az OpenAlex arXiv-preprint rekordjainak nincs referencialistájuk, ezért a Yin-survey láncolása a publikált rekordon (W4404356490) fut `corpus=all` paraméterrel; a PhysBench és a Mind the Gap láncolása S2-t vagy PDF-irodalomjegyzéket igényel.
- 2026-09-28 v0.3 – az R1 hatóköre a csak OpenAlex rekordokra szűkül (validálási minta: arXiv-rétegben 7,9% téves kizárás).
- 2026-09-28 v0.4 – 5. pont: S2 nélkül; korlátozott 2. kör (bent + combined/physical magok); PDF-irodalomjegyzék alapú backward út témaszűrővel és arXiv API-feloldással (a hallgató döntése).
- 2026-09-29 v0.5 – 4. pont: queries.yaml v2 (a v1 megőrizve: queries_v1.yaml). Új `model_v2` halmaz és F01–F05 kiegészítő lekérdezések, mert a 2. snowball-kör olyan releváns cikkeket hozott, amelyeket a v1 szókészlet nem ért el (hiányzó modellnevek: „multimodal LLMs”, „multimodal models”, „LVLM”, „GPT-4o” stb.; hiányzó témakifejezések: „spatial visualization”, „geometric perception”).
- 2026-10-02 v0.6 – 2. pont: GitHub Awesome-listák mint magforrás (a TASK_01 forráslistája szerint; korábban kimaradt). Öt lista (gh search repos, csillag szerint, témaillesztés), a README-k arXiv-azonosítói arXiv API-n át (scripts/awesome_seeds.py; commit SHA: raw/awesome/_sources.txt). 7. pont: két célzott kint-újranézés a hallgatói validálás alapján.
