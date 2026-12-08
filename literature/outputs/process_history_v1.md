# A szakirodalmi keresés és a hiányelemzés teljes folyamata – v1 (2026-10-04)

Ez az összefoglaló a TASK_01 (szisztematikus keresés) és a TASK_02 (hiányelemzés) lépéseit és számait rögzíti, időrendben. Részletes, időbélyeges napló: `logs/run_log.md`. Minden API-lekérés: `logs/queries.jsonl` (nyers válaszok: `raw/`). A protokoll változásai: `protocol/search_protocol.md` (v0.1 → v0.6, módosítási napló a fájl végén).

## 0. Kiindulás (2026-09-28)
- Magok: Mind the Gap (arXiv 2503.19707), PhysBench (2501.16411), Yin MLLM survey (2306.13549).
- Hipotézisek H1–H3 (nem véglegesek). Időablak: 2023-01-01-től; régebbi cikk csak alapműként.
- Források: arXiv API, OpenAlex API. A Semantic Scholar **kimaradt**, mert kulcs nem szerezhető, és kulcs nélkül folyamatosan 429-et ad. A Google Scholar automatikusan nem kérdezhető (ToS), ezért csak kézi ellenőrzés lett belőle (lásd 7. lépés).

## 1. Kulcsszavas keresés (queries.yaml v1, 40 lekérdezés: A térbeli, B fizikai, C affordance/embodied, D kombinált, E hibaelemzés)
| lépés | eredmény |
|---|---|
| arXiv, 40/40 | 4842 egyedi rekord (8427 előfordulás), csonkolás nincs |
| OpenAlex, 40/40 | 14 784 találat, 4627 új; 4 lekérdezés csonkolt (A01, A05, B04, E03) |
| Determinisztikus dedup (arXiv ID > DOI > normalizált cím) | 10 328 rekord (a snowball 1. körrel együtt) |

## 2. Snowball 1. kör (a 3 mag)
- Yin-survey: az OpenAlex publikált NSR-rekordján (W4404356490), backward + forward, `corpus=all`; 193 referenciából csak 101 oldódott fel.
- PhysBench és Mind the Gap: az OpenAlexben az arXiv-preprinteknek nincs referencialistájuk → **PDF-irodalomjegyzék** (`scripts/pdf_refs.py`).
  - Mind the Gap: 50 tételből 35 feloldva.
  - PhysBench: 230 tétel; arXiv-feloldás után 64 OpenAlex-pótlásra várt.

## 3. Triázs, 1. kör (10 328 rekordon)
- **Script-szabályok:** nincs vizuális jel / nincs témajel / időablakon kívül; az R1 (gyenge témajel) és az R2 (nincs absztrakt + nincs címjel) szigorítás.
  - Az R1 validálása mintán (seed 20260928): az arXiv-rétegben 5/63 rekord tévesen került ki (7,9%), az OpenAlex-rétegben 0/87; az R2-nél 0/50.
  - → A hallgató döntése („B”): **az R1 csak a kizárólag OpenAlexből jövő rekordokra vonatkozik**.
- **Kézi, absztrakt-alapú triázs (Claude):** 6191 döntés → bent 696, talán 1569, kint 3926.
- **Fuzzy-dedup** (preprint ↔ publikált): 33 pár.
- Kimenet v1–v2: **689 bent, 1543 talán**.

## 4. Snowball 2. kör (korlátozott, a hallgató döntése)
- Magok: bent + (combined VAGY physical) címke → 112 mag.
- Forward: OpenAlex `cites:` (összesen kb. 214 hivatkozó).
- Backward: OpenAlex `referenced_works` 19 magnál. **89 mag PDF-irodalomjegyzékkel**, témaszűrővel (a hallgató döntése):
  - 4782 tétel, ebből 3020 kiszűrve (nincs témajel);
  - 525 már a korpuszban; 857 feloldva arXiv API-val; 428 OpenAlex-pótlásra várt, ebből 146 feloldva.
  - Közben az OpenAlex napi kerete (10 000 kredit) kétszer elfogyott.
- Build: 11 428 rekord (+1100). Kézi triázs 469 → 13 bent, 68 talán.
- **Telítettség:** az utolsó 20 v1-lekérdezés az új releváns rekordok 3,2%-át hozta, de a snowball 13 olyan bent cikket talált, amelyet a keresés nem → szókincs-hiány.

## 5. Kiegészítő keresés (queries.yaml v2: `model_v2` + F01–F05)
- Hiányzó modellnevek: „multimodal LLMs”, „multimodal models”, „LVLM”, „GPT-4o” stb. Hiányzó témaszavak: „spatial visualization”, „geometric perception”.
- arXiv: 216 új rekord → 200 kézi → 11 bent, 36 talán.
- OpenAlex: 87 kézi → 2 bent, 7 talán.
- Kimenet v3–v4: 713 → **715 bent, 1650 talán**.

## 6. Validálás a hallgatóval és javítások
| lépés | eredmény |
|---|---|
| 1. vak minta (n = 50) | egyezés 22/50, κ = 0,17. Fő ok: eltérő kritérium. A hallgató döntése: **a „bent” kritérium a protokoll 7. pontja** (VLM-ek értékelése/vizsgálata térbeli, fizikai vagy affordance reasoningon; hasonló témájú nem-VLM benchmark is bent lehet) |
| Kint-újranézés v1 | 712 kint rekord (VLM-szó + reasoning/reláció stb. a címben) → 50 módosítás: 4 bent, 46 talán |
| 2. vak minta (n = 40, egyeztetett kritérium) | egyezés 23/40, κ = 0,33. Claude bent/talán → hallgató kint: 2/16. Claude kint → hallgató bent/talán: 7/14 (95% CI 0,27–0,73). Script kint → hallgató bent/talán: 2/10 |
| Kint-újranézés v2 | 193 rekord (benchmark/kiértékelés + embodied/fizikai/3D stb. a címben) → 46 módosítás: 3 bent, 43 talán |
| GitHub Awesome-listák (5 lista; ez a TASK_01-ben előírt forrás, eredetileg kimaradt) | 789 arXiv ID → 780 rekord. Kézi triázs 254 → 4 bent (pl. MMVP / Eyes Wide Shut), 37 talán |
| Lefedettségi jelzés (Awesome-listák releváns tételei, amelyek már a korpuszban voltak) | spatial-VLM lista 92%, BradyFU 86%, arijitray 78%, affordance 68%, intuitív fizika 55% |
| Kimenet v5–v6 | v5: 718 bent / 1695 talán; v6: **725 bent / 1776 talán** |

## 7. TASK_02 – hiányelemzés (2026-10-03 → 2026-10-04)
- **Lefedettségi térkép** (absztrakt-szint): 390 értékelő/benchmark-cikk kódolva (281 benchmark, 72 diagnosztika, 24 módszer+benchmark, 13 egyéb) → `gap/coverage_map_v1.csv`. Együttes előfordulások: `gap/cooc_ids_v1.txt`.
- **„Már ismert” lista:** `gap/known_findings_v2.md` (a v1-ben a P03198 skálázási állítása pontatlan volt; a teljes szöveg alapján javítva).
- **Célzott API-keresések** GAP1–GAP4 (arXiv), plusz a kapcsolódó új rekordok: 67 kézi triázs → 7 talán.
- **Teljes szöveges ellenőrzés:** P00848, P00007 FlipSet, P00384 EscherVerse, P01446 TouchSafeBench, P03198, P02545 PhysicsMind, P02456 SpaCE-10, P00690 SPHERE, 2610.01999, POPKI, WPIS → `gap/fulltext_notes_v2.md`.
- **Google Scholar kézi ellenőrzés** (hallgató): 8 keresés × 20 találat + kapcsolódó-cikk listák (58/60 már a korpuszban) + valódi idéző-listák (FlipSet 5, P00848 2, SPHERE 37, ebből 20 átnézve) → `data/scholar_check_v1.csv`, nyers: `data/scholar_raw_v1.ipynb`. Új: PhysVista (bent).
- **Eredmény** (`gap/gap_candidates_v1.md`):
  - **A** (perspektívaváltás × fizikai előrejelzés) és **B** (orientáció/forgatás × stabilitás/tartalmazás): legjobb tudomásunk szerint **nyitott**.
  - **C** (kompozíciós rés): **a módszer nem új** (FlipSet: ToM × MR szorzat-előrejelzés), a térbeli × fizikai párra nem találtuk.
  - Javaslat: A vagy B tartalom C-szerű, szimulációs igazságú kivitelben; Claude az A-t javasolja.
- **Tervezési opció D1** (a hallgató ötlete): „könnyű” harmadik összetevő → `docs/TASK_02_gap_analysis_v2.md`.
- **Nyitott döntés: A vagy B (a hallgató dönt).**

## 8. Jelenlegi állapot (2026-10-04)
| mutató | érték |
|---|---|
| Rekord (candidates.csv) | 12 427; fuzzy-duplikátum 41 → **12 386 egyedi** |
| Relevancia | **bent 726, talán 1783, kint 9877** |
| Ki döntött | script: 5114 kint; Claude (kézi): 726 bent / 1783 talán / 4763 kint |
| Kézi döntéssorok | 7365 (append-only; azonos id-ra a legutolsó érvényes; 7312 egyedi id) |

Megtalálási mód szerinti bontás (az egyedi rekordokon; az „awesome”, „gap” és „scholar” sor azt jelzi, hogy az adott forrás **is** megtalálta a rekordot):

| forrás | bent | talán | kint |
|---|---|---|---|
| csak kulcsszavas keresés | 426 | 1502 | 7409 |
| keresés + snowball | 121 | 42 | 76 |
| csak snowball | 5 | 85 | 1723 |
| Awesome-lista (is) | 131 | 114 | 535 |
| hiány-ellenőrző keresés (is) | 42 | 40 | 132 |
| Scholar-ellenőrzés | 1 | 0 | 2 |

A bent/talán listák fájlban: `outputs/included_v6.csv`, `outputs/bent_by_group_v6.csv`, `outputs/combined_candidates_v6.md`, `outputs/prisma_v6.md`. Ezek a v6 állapotot tükrözik; a 7. lépés kis kiegészítései a `data/triage.csv`-ben vannak.

## Korlátok (a szakdolgozathoz)
- A keresés **nem teljes**:
  - nincs Semantic Scholar;
  - a 2. snowball-kör korlátozott, és a PDF-ből kinyert, témajel nélküli hivatkozások kimaradtak;
  - a telítettség szigorúan nem teljesült.
- Egyetlen kézi értékelő (Claude), absztrakt alapján; a hallgatói validálás két mintán történt, a kint-oldali hibaarány becslése bizonytalan (kis n).
- A hiányelemzés térképe absztrakt-szintű; csak a 7. lépésben felsorolt cikkek teljes szövegét olvastuk el.

## Fájltérkép
- `docs/`: TASK_01, TASK_02 (v1, v2)
- `literature/protocol/`: search_protocol.md, queries.yaml (v2), queries_v1.yaml
- `literature/scripts/`: harvest.py, manual_triage.py, report.py, pdf_refs.py, awesome_seeds.py
- `literature/data/`:
  - candidates.csv, triage.csv, triage_manual.csv, dedup_fuzzy_v1.csv;
  - validation_sample_v1*, review_sample_v1/v2 (blind + key);
  - scholar_check_v1.csv, scholar_raw_v1.ipynb;
  - sb2_pdf_seeds_v1.txt
- `literature/gap/`: benchmark_pool_v1(b).txt, coding_raw_v1.txt, coverage_map_v1.csv, cooc_ids_v1.txt, known_findings_v1/v2.md, gap_candidates_v1.md, fulltext_notes_v1/v2.md
- `literature/outputs/`: prisma/bent_by_group/included/combined v1–v6, closest_precedents_v1.md, design_ideas_v1.md, process_history_v1.md (ez a fájl)
- `literature/logs/`: run_log.md, queries.jsonl, stdout_*.txt
