# Futási napló – TASK 01

## 2026-09-28
- Környezet: Python 3.14, venv `literature/.venv` (requests, pyyaml). Script: `scripts/harvest.py`.
- Előzetes API-ellenőrzés (2026-09-28 ~15:20 UTC):
  - arXiv: 200 OK. ToS: ≤ 1 kérés / 3 s, egyetlen kapcsolat → a script 3,1 s-os minimális intervallumot tart.
  - Semantic Scholar: kulcs nélkül 429 („apply for a key”). Kulcs: a hallgatótól kérve.
  - OpenAlex: kulcs nélkül 429 („Anonymous search is temporarily rate-limited … use a free API key”). Kulcs: a hallgatótól kérve.
- Döntés: a `benchmark / evaluation / dataset` minősítőket nem futtatjuk külön lekérdezésként, mert boolean, nem csonkolt keresésnél ezek részhalmazt adnak (protokoll 4. pont). Csonkolt lekérdezésnél újra kell gondolni.
- Döntés: a modell-szinonimák egyetlen VAGY-csoportot alkotnak lekérdezésenként.
- Döntés: az arXiv-lekérdezésben a kötőjelet szóközre cseréljük (az arXiv tokenizálója így kezeli), a duplikált kifejezéseket kiszűrjük.
- Teszt: A04 arXiv → 20 találat. A napló és a raw rendben, a build rendben.
- Indítva: teljes arXiv-keresés, queries.yaml v1 (40 lekérdezés).
- arXiv-keresés kész: 40/40 lekérdezés, csonkolás nincs, újrapróbálás/hiba 0. Build: 4842 egyedi rekord (8427 előfordulásból). Script-triázs: 206 kint, 4636 vár az absztrakt-alapú lépcsőre.
- Megfigyelés: a D02, D03 és D07 kombinált lekérdezés 0 új cikket hozott (minden találatuk szerepelt az A–C csoportokban).
- Megfigyelés: a zaj főleg az E03, A07, B07, B09 lekérdezésekből jön (csak ezek által talált: 563 / 450 / 350 / 220).
- A hallgató beállította az OpenAlex API-kulcsot (környezeti változó; nem naplózzuk). Teszt: A04 OpenAlex → 20 találat, 5 új.
- S2 kulcs: igénylés folyamatban (hallgató). Addig a snowballing OpenAlexen fut (tartalék út, protokoll 5. pont).
- Indítva: OpenAlex-keresés (40 lekérdezés), majd a snowball 1. köre OpenAlexen (3 mag, backward + forward).
- OpenAlex-keresés kész: 40/40, hiba 0; 14 784 visszaadott találat, ebből 4627 új a futás közbeni dedup szerint.
- PROBLÉMA (snowball 1. kör, OpenAlex): az arXiv-preprint rekordoknak az OpenAlexben nincs referencialistájuk (referenced_works_count = 0), ezért a backward láncolás 0 találatot adott. A forward is hiányos: 2306.13549 preprint → 88, 2501.16411 → 3, 2503.19707 → 0 hivatkozó.
- Ellenőrzés cím alapján (OpenAlex title.search): a Yin-survey publikált változata W4404356490 (doi:10.1093/nsr/nwae403, 2024), 748 hivatkozóval és 193 referenciával. A PhysBench-nek csak preprint-rekordja van. A Mind the Gap cím szerint nem található.
- Döntés: a Yin-survey láncolását a publikált NSR-rekordon is lefuttatjuk (SB1_2306_13549_nsr). A PhysBench és a Mind the Gap láncolása az S2 kulcsra vár; tartalék út a PDF-irodalomjegyzékek kinyerése (backward).
- A backward csomagok egy része 0 vagy részleges találatot adott (100/193): a hiányzó W68…-azonosítók az OpenAlex expansion korpuszában vannak. Javítás: `corpus=all` a referencia- és a hivatkozó-lekérésben; újrafuttatva SB1_2306_13549_nsrall azonosítóval (back + fwd).
- Protokoll v0.2: R1/R2 szigorított script-szabály. Validálási minta (seed 20260928; R1: 150, R2: 50) → data/validation_sample_v1_judged.csv. Eredmény: R1 5/150 bent (3,3%); arXiv-rétegben 5/63 (7,9%), csak OpenAlex rétegben 0/87; R2 0/50.
- Protokoll v0.3 (a hallgató döntése, „B” opció): az R1 csak a csak OpenAlex rekordokra vonatkozik; az arXiv-forrású R1-kizártak kézi triázsra kerülnek.
- Kézi triázs kész (2026-09-28): 6191 kézi döntés (bent 696, talán 1569, kint 3926), hátralévő 0. `harvest.py triage` újrafuttatva.
- Fuzzy-cím dedup a bent/talán halmazon (difflib ≥ 0,85, és a triázs-megjegyzésekben „duplikátum”-ként jelölt rekordok) → `data/dedup_fuzzy_v1.csv`, 33 pár, kézzel ellenőrizve (biztos/valószínű). Nem duplikátum, bár hasonló a címük: P00550/P04885 (eltérő szerzők), P00575/P00817, P00159/P02498. Öt jelölt rekordnak nem találtunk párt (P05755, P07394, P04929, P04336, P05438); ezek megmaradnak.
- Nyitott kérdés: P04903 (PercepTax, LNCS 2026) valószínűleg a P00442 (Perceptual Taxonomy, arXiv 2511.19526) publikált változata. Szerzőegyezés nincs ellenőrizve, ezért nincs összevonva.
- Közbenső kimenetek (`scripts/report.py --v 1`): outputs/prisma_v1.md, bent_by_group_v1.csv, included_v1.csv, combined_candidates_v1.md. A keresés még nem teljes (S2, snowball, telítettség).
- P04903 → P00442 összevonva (azonos szerzőlista). Kimenetek újragenerálva v2-ként; a v1 fájlok megmaradnak.
- S2 kulcs nélkül: 5 próbálkozás 15 s-os szünetekkel, mind 429 (20:05–20:06 UTC). A hallgató szerint kulcs nem szerezhető → S2 kimarad (protokoll v0.4).
- Snowball 2. kör (a hallgató döntése: korlátozott kör): magok = bent + combined/physical címke, duplikátumok nélkül → 112 mag. OpenAlex: `harvest.py snowball --round 2 --source openalex --rel bent --tags combined,physical`, 0 hiba. A 111 megtalált magból 92-nek 0 a referenced_works értéke, a hivatkozók összesen 214.
- PDF-alapú backward (scripts/pdf_refs.py):
  - v1 (csak OpenAlex): Mind the Gap 25/50, PhysBench 123/212 feloldva.
  - v2 (javított címszegmens): Mind the Gap 35/50.
  - A PhysBench v2 futása alatt elfogyott az OpenAlex napi kerete (19:55 UTC, „Insufficient budget”, 10 000 kredit/nap, keresés = 10 kredit). A futást leállítottam; a PhysBench v2 nincs naplózva.
  - Javítás: keret-hibánál azonnali leállás, a mag eredménye nem íródik ki.
- A hallgató döntése a backward méretezéséről (~4300 hivatkozás): témaszűrő (CORE_T) + arXiv API elsődleges feloldás + OpenAlex-pótlás.
  - PDF-letöltés: export.arxiv.org, 3,1 s-os ütem, 88/89 sikeres (2607.11044 újrapróbálva a futásban).
  - A v3 szétbontás kezeli az AAAI-stílust és az IEEE külön soros [n] jelöléseit: 4782 tétel, ebből 1610 témajeles.
  - Kevés tétel (<15) a következőknél: 2510.06251 (nincs References-szakasz a szövegben), 2511.20272, 2605.18746.
- Indítva: pdf_refs arxiv fázis (PhysBench 1. kör szűrés nélkül; 89 mag 2. kör szűrővel). Az OpenAlex-fázis a keret nullázása (00:00 UTC) után jön.
- pdf_refs arXiv-fázis kész (2026-09-28 23:20 UTC).
  - 3 magnál átmeneti arXiv API-hiba volt; újrafuttatva, sikeres.
  - Összesen: szűrve 3020, korpuszban 525, arxiv-id 361, arxiv-cím 496, függő-openalex 428.
  - PhysBench (szűrés nélkül): 230 tétel; ebből 128 arxiv-cím, 37 korpuszban, 1 arxiv-id, 64 függő.
- Ütemezve: OpenAlex-fázis 00:02 UTC-kor (a napi keret nullázódása után). Ha a keret elfogy, a script leáll, és a következő napon folytatható.

## 2026-09-29
- Az ütemezett OpenAlex-fázis 00:02 UTC-kor elindult. 9 mag elkészült, utána a gépen megszűnt a hálózat (DNS-hiba), és a futás megszakadt. A félbemaradt magok eredménye nem íródott ki.
- BIZTONSÁG: a requests ConnectionError üzenete a teljes URL-t tartalmazta, így az OpenAlex API-kulcsot is. Ez 5 sorba került be a queries.jsonl-ben és 4 sorba a stdout_pdfrefs_openalex.txt-ben. Kitakarva (<REDACTED>); az ideiglenes másolatok törölve; a kulcs sehol máshol nem szerepel.
  - Javítás: a harvest.py a hibaszövegből kitakarja az api_key paramétert.
  - Javasolt: kulcs-rotáció a hallgató döntése szerint.
- 13:3x UTC: OpenAlex-fázis újraindítva (resumable).
- OpenAlex-fázis (pdf_refs), 2. futás: két hiba javítva.
  - A `*` karakter OpenAlex-keresésben 400-at adott → keresőszöveg-tisztítás (oa_text).
  - Túl hosszú URL → hosszkorlát.
  - Egy tétel 400-as hibája mostantól csak azt a tételt jelöli feloldatlannak.
  - Eredmény: 89/90 mag kész (420 függő tétel → 146 feloldva). A napi keret újra elfogyott, így az SB2_2609_23038 (8 függő tétel) holnapra maradt.
- Build: 11 428 rekord (+1100 a snowballból). Script-triázs: 631 kint, 469 kézi triázsra.
  - Kézi eredmény: 13 bent, 68 talán; ebből 20 talán 2023 előtti alapmű (Physion, IntPhys, CLEVRER, ScanQA, SayCan, Gibson 1977 stb.).
- TELÍTETTSÉG:
  - Az utolsó 20 keresési lekérdezés (OpenAlex B09–E03) 71 új bent/talán rekordot hozott, az összes keresés 2226-ot (3,2%).
  - A 2. snowball-kör viszont 13 új „bent” cikket hozott, amelyeket a kulcsszavas keresés nem ért el. Ok: a model-szókészletből hiányzó nevek, és néhány topikkifejezés.
  - → queries.yaml v2: model_v2 + F01–F05 (protokoll v0.5).
- F01–F05 arXivon: 216 új rekord; script-triázs után 200 kézi → 11 bent, 36 talán. Az OpenAlex F-futás holnap (keret).
- Fuzzy-dedup kiegészítés: P10365→P02371 (LLaVA-3D), P11070→P10922 (ComPhy bővítés). Nem duplikátum: I-PHYRE (P11063) és IPR-1 (P02554).
- Ellenőrző minta a hallgatónak (seed 20260929), rétegzett: 15 bent, 15 talán, 15 kint (Claude), 5 kint (script). Vak munkafájl: data/review_sample_v1_blind.csv; kulcs: data/review_sample_v1_key.csv.

## 2026-09-30
- Ütemezett OpenAlex-futás (00:02 UTC):
  - SB2_2609_23038_pdfoa kész (8 függő → 1 feloldva);
  - F01–F05 OpenAlexen: 797 / 271 / 184 / 67 / 28 találat, csonkolás nincs.
- Build: 11 885 rekord. Script-triázs után 87 kézi → 2 bent, 7 talán. Fuzzy-dedup: P11814 → P11591 (Afford-X).
- Kimenetek: outputs/*_v4 (a keresés tervezett lépései kész). Protokoll 10. pont kitöltve. A hallgatói validálás függőben.
- Hallgatói validálás (review_sample_v1, n=50, vak):
  - egyezés 22/50, Cohen-κ = 0,17 (háromosztályos).
  - Bináris (kint vs bent/talán): Claude-kint → hallgató-bent/talán 11/20 (ebből 2/5 script-kint: P07282 R1, P09689 R2); Claude-bent/talán → hallgató-kint 2/30.
  - A hallgató a „tervezett benchmark szempontjából releváns” kritériumot alkalmazta. Ez tágabb, mint a protokoll 7. pontja (VLM-értékelés térbeli/fizikai/affordance következtetésen); pl. OpenVLA, Qwen3-VL-Seg, VideoNSA, CLIP-szegmentálás → b.
  - Eltérő kritérium, ezért a mintán nem lehet külön mérni a triázshibát; tisztázás kell a hallgatóval.
  - A hallgató „közel a tervhez” jelölése: P02687 (Can-Do), P00439 (CoVT), P00578 (OmniSpatial).
- A hallgató döntése: a „bent” kritérium marad a protokoll 7. pontja szerinti (1. opció).
  - A hallgató szerint a nem VLM-alapú benchmarkok közül is jók bentnek a SpatialUAV-hoz hasonlók.
- Kint-újranézés (a validálás alapján): 712 kint rekord (cím: VLM/MLLM-kifejezés ÉS reasoning/reláció/affordance/térbeli/fizikai stb.; 497 Claude-kint, 215 script-kint), kétes esetben talán.
  - Eredmény: 50 módosítás → 4 bent, 46 talán. Köztük: RelationLMM (script R1, OpenAlex-réteg), perceptual constancy, GVSABench, kompozicionális relációs grounding, kauzális VLM-benchmarkok.
  - A hallgatói mintából a P00451 is talánra került.
- Fuzzy-dedup: P11375 → P04840 (SEED-Bench), P06607 → P06601 (OpenSeeSimE).
- outputs/closest_precedents_v1.md: P00848, P02687 (Can-Do), P00439 (CoVT), P00578 (OmniSpatial).
- outputs/*_v5: bent 718, talán 1695.
- 2. validálási minta (seed 20260930, 40 elem; 8 bent, 8 talán, 14 Claude-kint, 10 script-kint; az 1. minta elemei kizárva): data/review_sample_v2_blind.csv, kulcs: data/review_sample_v2_key.csv.

## 2026-10-02
- 2. hallgatói validálás (review_sample_v2, n=40, egyeztetett kritérium): egyezés 23/40, κ = 0,33.
  - Claude bent/talán → hallgató kint: 2/16 (95% Wilson-CI 0,03–0,36).
  - Claude-kint → hallgató bent/talán: 7/14 (0,27–0,73), ebből bent 3/14 (0,08–0,48).
  - Script-kint → hallgató bent/talán: 2/10 (0,06–0,51).
  - Torzítás: a hallgatónak adott „kétes esetben az enyhébbet” szabály felfelé viszi a talán arányát. Több talánnál a hallgatói megjegyzés is „nem releváns”-t mond (P05271, P05358).
  - Kritérium-csúszás: P04299 (CAPTCHA) és P09387 (visual grounding) „benchmark-ötlet” indoklással.
  - Valódi kihagyási minta: kint maradt beágyazott/robotikai és fizikai benchmark (AeroVerse P11539, Lift3D P07786, TPBench P11065).
- Hiba: a GitHub Awesome-gyűjtemények pótlását 09-30-án jeleztem, de nem indítottam el.
- Kint-újranézés v2:
  - Kör: 193 kint rekord, amelynek címében benchmark-, kiértékelés- vagy adathalmaz-szó ÉS embodied, robot, fizikai, 3D, térbeli, affordance vagy UAV kifejezés szerepel; VLM-szó nem kellett.
  - Eredmény: 46 módosítás, ebből 3 bent (Benchmarks for Physical Reasoning AI survey, SpatialLogic-Bench, ET-Plan-Bench) és 43 talán (szöveges és generatív fizika-benchmarkok, embodied benchmarkok, VoE).
  - Fuzzy-dedup: P11723 → P11539 (AeroVerse), P05141 → P05140 (SpatialLogic-Bench).
  - outputs/design_ideas_v1.md: P04299, P09387.
- GitHub Awesome-listák (gh search repos 5+5 lekérdezés, 2026-10-02; találatok: scratchpad, kiválasztás: raw/awesome/_sources.txt): BradyFU/Awesome-Multimodal-Large-Language-Models, mll-lab-nu/Awesome-Spatial-Intelligence-in-VLM, arijitray1993/awesome-spatial-reasoning, jiafei1224/awesome-intuitive-physics-ai, hq-King/Awesome-Affordance-Learning.
  - 789 arXiv-azonosító → arXiv API → 780 rekord. Build: 12 331 rekord (+446 új).
  - Kézi triázs: 254 → 4 bent (MMVP/Eyes Wide Shut, MIRAGE, Can Transformers Capture Spatial Relations, fej- vs tekintetirány), 37 talán.
  - LEFEDETTSÉGI ELLENŐRZÉS: a listák releváns (bent/talán) tételeiből ennyi volt már a korpuszban:
    - mll-lab-nu spatial: 134/145 (92%);
    - BradyFU: 24/28 (86%);
    - arijitray1993: 7/9 (78%);
    - hq-King affordance: 41/60 (68%);
    - jiafei1224 intuitive physics: 6/11 (55%).
  - A releváns besorolás a saját triázsunk, ezért ez nem független visszahívás-becslés.
- outputs/*_v6.

## 2026-10-03 – TASK_02 (hiányelemzés), 1–3. lépés
- docs/TASK_02_gap_analysis.md vázlat (a hallgató jóváhagyta a lefedettségi térképet).
- Benchmark-pool: a 725 bent közül címregex alapján 248 (gap/benchmark_pool_v1.txt), kiegészítve 142, cím alapján értékelőnek ítélt cikkel (gap/benchmark_pool_v1b.txt), amelyeket a regex nem fogott meg (pl. VSI-Bench, BLINK-szerű, „VLMs are blind”).
  - Kódolás absztrakt-szinten: 390 cikk (281 B, 72 D, 24 M, 13 X) → gap/coverage_map_v1.csv. A nem kiderülő mezők értéke `?`.
- Korlát: a 725 bent minden tagja nincs kódolva. A kimaradtak cím alapján döntően módszer-cikkek.
- Célzott hiány-ellenőrző keresések (arXiv, abs, 2023–, queries.jsonl: GAP1–GAP4); találatok / nem a korpuszban:
  - GAP1 perspektíva×fizika: 30 / 8, ebből releváns új nincs;
  - GAP2 orientáció×fizika: 222 / 56, zajos;
  - GAP3 forgatás×fizika: 9 / 0;
  - GAP4 tartalmazás/folyadék×térbeli: 221 / 30, zajos.
  - Átnézendő új: 2610.01999 („From Reasoning Failures to Composable Video Spatial Intelligence”), 2609.36219 (LeRF), 2609.03690 (MetaStructAtlas).
- Teljes szöveges ellenőrzés (gap/fulltext_notes_v1.md): P00848, P00007 FlipSet, P00384 EscherVerse, P01446 TouchSafeBench, P03198, P02545 PhysicsMind, P02456 SpaCE-10, P00690 SPHERE (az utóbbit a korpusz regex-szkennelése hozta elő), 2610.01999.
  - Fő tanulságok:
    - a FlipSet faktoriális (ToM × MR) előrejelzése miatt a C jelölt **módszere nem új**;
    - A és B legjobb tudomásunk szerint nyitott;
    - a P03198 absztrakt-szintű skálázási állítása pontatlan volt → known_findings_v2.md.
- A GAP-keresések új rekordjai: build 12 424 rekord; 67 kézi triázs → 7 talán.
- docs/TASK_02_gap_analysis_v2.md: a „Nyitott tervezési döntések” résszel bővítve; D1 a „könnyű” harmadik összetevő (a hallgató ötlete). A v1 változatlan.
- data/scholar_check_v1.csv sablon a hallgató Google Scholar-ellenőrzéséhez.
- Google Scholar kézi ellenőrzés (hallgató, 2026-10-04): 8 keresés × 20 találat; nyers szöveg: data/scholar_raw_v1.ipynb.
  - 151 tételt dolgoztam fel; a többségük már a korpuszban volt, vagy témán kívüli.
  - Gyanús 1-es pontszámú tételek: POPKI (A közeli: láthatóság + fizikai 3D környezet, de mentális-állapot ítélet), WPIS (B közeli: billentett tartály kiömlés; absztrakt nem elérhető), 2505.19406 (C: tréning-alapú kompozíciós rés). Egyik sem 2-es.
  - Rögzítve: data/scholar_check_v1.csv.
  - A „Cited by” listák nem szerepeltek a beillesztett anyagban.
  - A POPKI nyílt elérésű, de a kiadói oldal (403) blokkolja az automatikus letöltést. Nem kerültem meg: a hallgatótól kérem.
- POPKI és WPIS teljes szövege (a hallgató töltötte le): egyik sem fedi le A-t vagy B-t → gap/fulltext_notes_v2.md.
- „Cited by” listák (hallgató): 3 × 20 tétel, ebből 58 már a korpuszban volt (97%).
  - Új: PhysVista (2610.00559) → bent (csak fizikai, A/B/C-t nem érinti). „Walk in others' shoes… top-view” perspektíva-grounding (csak térbeli; arXiv-változatot nem találtam).
  - FIGYELEM: a listák az eredeti cikket és nála régebbi munkákat is tartalmaznak (pl. What'sUp 2023 a FlipSet listáján). Ezek valószínűleg címre futtatott keresések, nem valódi hivatkozó-listák. Újrafuttatás kérve az „Idézetek száma: N” linkről.
- Pontosítás: a hallgató a „Kapcsolódó cikkek” linket használta, nem az „Idézetek száma” linket. A scholar_raw_v1.ipynb „# Cited by” szakasza tehát valójában kapcsolódó-cikk listákat tartalmaz (lefedettségi ellenőrzésként érvényes: 58/60 a korpuszban). A valódi idéző-listák külön szakaszba kerülnek.
- Valódi idéző-listák (hallgató, „Idézetek száma” link; a notebook „# Cited by” szakaszát a hallgató ezekre cserélte, a korábbi kapcsolódó-cikk listák feldolgozott eredménye fentebb van naplózva):
  - FlipSet: 5 idéző; P00848: 2 idéző; SPHERE: 37 idéző, ebből 20 átnézve.
  - Egyik idéző sem kombinálja a perspektívaváltást vagy orientációt fizikai előrejelzéssel, és nem végez faktoriális térbeli × fizikai kompozíciós mérést.
  - → A Google Scholar-ellenőrzés lezárva (data/scholar_check_v1.csv). A, B és C (térbeli × fizikai pár) legjobb tudomásunk szerint nyitott; C módszere nem új (FlipSet).

## 2026-10-30 – statisztikai módszerek a kapcsolódó munkákban
- Kérdés (hallgató): hogyan kezelik a hasonló kutatások a seedet, az ismétléseket és a bootstrapet.
- Keresés: helyi, a `raw/pdf/` 98 teljes szövegében (pdftotext). Kulcsszavak: bootstrap, confidence interval / 95% CI, seed(s), temperature, „N runs/trials/repetitions/samples”, standard deviation/error/±, significance/p-value/t-test/Wilcoxon/McNemar/binomial test. Külső API-t nem hívtam, új rekord nem lett.
- Olvasottsági szint: a találatok szövegkörnyezete (±220 karakter), nem a teljes cikkek.
- Kimenet: gap/stat_methods_notes_v1.md. Szkriptek és számlálás: scratchpad `lit_stats/`.
- Eredmény: a 98 szövegben kétirányú (item × ismétlés) bootstrap nincs. A legközelebbi a csoportos bootstrap (P02507). Az ismétléses munkák (SPHERE, PhysicsMind) mean ± SD-t közölnek, a többség temperature 0-val vagy greedy dekódolással, egy futással dolgozik.

## 2026-11-01 – itemtervezés a hasonló benchmarkokban
- Kérdés (hallgató): hogyan készültek a hasonló benchmarkok itemei (a plafon gyanúja miatt).
- Keresés: helyi, a `raw/pdf/` teljes szövegein és a két korábbi összefoglalón.
  - A címszűrés (stab|tower|block|perspective|viewpoint|rotation|orientation|egocentric|balance|topple|intuitive physics|center of mass|support) 7 helyi cikket adott.
  - Ezekhez hozzávettem a legközelebbi előzményeket (P00848, FlipSet, MechBench, PhysicsMind).
  - Külső API-t nem hívtam.
- Olvasottsági szint: kulcsszavas bekezdések, illetve a korábbi összefoglalók.
- Kimenet: gap/item_design_notes_v1.md.

## 2026-11-29 – Hivatkozás-pótlás a szakdolgozat 2. fejezetéhez (nem korpuszbővítés)
- Cél: a `doga/terv/fejezet2_cikklista_v1.md` „keresendő” tételeinek bibliográfiai adatai (symbol grounding, embodied cognition, CoT, reasoning modellek, CoT-hűség, Efron, Cohen, Wilson), valamint a Yin-survey megjelenési helye.
- Script: `scripts/ref_lookup.py` (új; a harvest.Http-t használja, a kulcs nem kerül naplóba – ellenőrizve: a kulcs értéke 0-szor szerepel a queries.jsonl-ben).
- Hívások (`queries.jsonl`, found_via = "hivatkozás-pótlás"): OpenAlex 13 cím szerinti keresés (REF_*), 1 ismételt keresés (REF_R1_B: az első 0 találatot adott), 1 DOI szerinti biblio-lekérés (REF_BIBLIO); Crossref 1 (REF_YIN_NSR). Nyers: `raw/openalex/REF_*.json`, `raw/crossref/REF_YIN_NSR.json`.
- Kimenet: `data/ref_lookup_v1.csv` (36 + a REF_R1_B találatai csak a nyers válaszban), összefoglaló: `doga/terv/hivatkozasok_keresendo_v1.md`.
- Eredmény: mind a 13 tétel megvan DOI-val. Yin-survey: National Science Review 11(12), nwae403 (Crossref); TPAMI-változat nem található.
- A találatok nem kerültek a candidates.csv-be; a PRISMA-számok változatlanok. Olvasottsági szint: csak bibliográfiai adat.

## 2026-11-29 – irodalomjegyzék-mesterlista: megjelenési adatok ellenőrzése (nem korpuszbővítés)
- Cél: a szakdolgozat vázlataiban hivatkozott korpusztételek megjelent változata, kötet- és oldalszáma. Hívások (`queries.jsonl`, found_via = "irodalomjegyzék-mesterlista"): OpenAlex 19 cím szerinti keresés (ML_*), 5 ismételt rövidebb címmel (ML_*_B), 1 arXiv-DOI szerinti (ML_ARXIVDOI). Nyers: `raw/openalex/ML_*.json`. A kulcs értéke a naplóban 0-szor szerepel (ellenőrizve).
- Új megjelenési adat: PhysBench – ICLR 2025; SpaCE-10 – ICLR 2026; 2602.06033 – ICML 2026; CoT Degrades – ACL 2026 short, pp. 862–876, doi 10.18653/v1/2026.acl-short.71; MechBench – Proc. CogSci 47 (OpenAlex-év 2024, ellentmondásos); What's up – EMNLP 2023 pp. 9161–9175; VSR – TACL 11, pp. 635–651; ViewSpatial – LNCS pp. 95–111; DORI – LNCS pp. 584–608; Dewantoro – Applied Sciences 15(20) 11253, IEEE CoG 2025 pp. 1–8.
- Megjelent változat nem található: FlipSet (2602.15892), Mind the Gap (2503.19707), Han et al. (2508.10770), Seeing Through Their Eyes (2409.12969), PhysicsMind, EscherVerse (2601.01547), Pixels to Principles, New Evidence Same Choice → arXiv-hivatkozás.
- Kimenet: `doga/terv/irodalomjegyzek_mesterlista_v1.md`.

## 2026-12-02 – 2.1. ábra (PRISMA-szerű folyamatábra)
- Script: `literature/scripts/prisma_figure_v1.py` (pilot/.venv matplotlib). A számokat a `data/candidates.csv`, `data/dedup_fuzzy_v1.csv` és `data/triage.csv` fájlokból számolja (ezek 2026-10-04 óta nem változtak).
- Kimenet: `outputs/prisma_abra_v1/` (abra_2_1.png 300 dpi, abra_2_1.svg, prisma_szamok_v1.csv). Másolat: `doga/vegso_terv_2026-11-29/abrak/abra_2_1.*`.
- Számok: 12 427 egyedi → −41 címváltozat → 12 386; script kint 5 114; absztrakt-szűrés 7 272 → bent 726 / talán 1 783 / kint 4 763. Egyezik a `process_history_v1.md` 8. pontjával. A `prisma_v6.md` (12 290 / 725) a korábbi v6 állapot.

## 2026-12-02 – PDF letöltés a ledgerhez

- `literature/raw/pdf/2604.16060.pdf` (Kancheti et al., „Chain-of-Thought Degrades Visual Spatial Reasoning Capabilities of Multimodal LLMs”, arXiv v1, 14 oldal) letöltve az arXivról, a 2. fejezet C2-03 állításának ellenőrzéséhez (ledger_2_v3).

- **2026-12-08 – forráskör, 1–2. pont (irodalomjegyzék):** Crossref (DOI): Wei 2022 → NeurIPS 35, Turpin 2023 → NeurIPS 36, SPHERE → ACL 2025 (63rd, Vol. 1: Long Papers), pp. 11591–11609; Kancheti 2026 → ACL 2026 (64th, Vol. 2: Short Papers), pp. 862–876. OpenAlex: Holm 1979, Scand. J. Stat. 6, 65–70 (DOI nincs). Preprintek újraellenőrzése (OpenAlex cím-keresés): FlipSet, EscherVerse, Chen 2025, Saha 2026 továbbra is preprint; Mind the Gap, Han 2025: nincs találat. Webes források: Ollama v0.40.0 kiadási oldal és ollama.com/library/muse-glimmer elérhető (kiadó az oldal szerint: Meta); docs.blender.org 403 (automatikus lekérés tiltva) → a hallgató ellenőrzi böngészőben. Eredmény: `doga/terv/irodalomjegyzek_mesterlista_v2.md` (a v1 változatlan). Lekérdezések: `queries.jsonl` FK_* sorok.
