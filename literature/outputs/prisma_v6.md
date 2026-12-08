# PRISMA-szerű összesítő – v6

> Állapot: a tervezett keresési lépések lefutottak (a protokoll v0.5 szerint). A 2. lépcsős triázs hallgatói validálása (data/review_sample_v1_blind.csv) még hátravan; ennek eredménye módosíthatja a számokat.

## Azonosítás

| forrás | állapot |
|---|---|
| arXiv API | 45/45 lekérdezés (queries.yaml v2: A–E + F01–F05) |
| OpenAlex API | 45/45 lekérdezés (4 csonkolt: A01, A05, B04, E03; lásd run_log) |
| Semantic Scholar | nem használt: kulcs nem szerezhető, kulcs nélkül 429 (protokoll v0.4) |
| Snowball 1. kör | Yin-survey: OpenAlex (NSR-rekord, back+fwd); PhysBench, Mind the Gap: PDF-irodalomjegyzék (back), OpenAlex (fwd) |
| GitHub Awesome-listák | 5 lista arXiv-hivatkozásai (BradyFU MLLM, mll-lab-nu spatial, arijitray1993 spatial, jiafei1224 intuitive physics, hq-King affordance) |
| Snowball 2. kör | korlátozott: 112 mag (bent + combined/physical); fwd OpenAlex; back OpenAlex (19 mag) + PDF-irodalomjegyzék témaszűrővel (89 mag) |

Egyedi rekord a determinisztikus dedup (arXiv ID > DOI > normalizált cím) után: **12331**

Forrás szerint: openalex: 6276, arxiv;openalex: 4415, arxiv: 1640

Megtalálás módja: keresés: 9482, snowball/Awesome-lista: 2385, mindkettő: 464

Fuzzy-cím duplikátum (kézi ellenőrzés, `data/dedup_fuzzy_v1.csv`): **41** eltávolítva → **12290** rekord

## Szűrés

1. lépcső (script, cím+absztrakt szabályok): **5086** kint

| ok | db |
|---|---|
| script-R1: gyenge témajel | 1850 |
| script: nincs vizuális/multimodális jel | 1240 |
| script: nincs térbeli/fizikai/affordance jel | 882 |
| script-R2: nincs absztrakt, nincs címjel | 851 |
| script: se vizuális/multimodális, se tématerm | 221 |
| script: időablakon kívül, témajel nélkül | 42 |

2. lépcső (absztrakt-alapú kézi triázs, `triaged_by=claude`): **7204** rekord → bent 725, talán 1776, kint 4703

**Beválogatva (bent): 725**, **talán: 1776** (a talán kategóriát nem dobtuk el; a teljes szöveges fázisban dől el)

## Kategóriák (egy cikk több címkét kaphat)

| relevancia | címke | db |
|---|---|---|
| bent | affordance | 31 |
| bent | combined | 13 |
| bent | combined? | 1 |
| bent | embodied | 69 |
| bent | physical | 123 |
| bent | spatial | 637 |
| talán | (nincs) | 20 |
| talán | affordance | 188 |
| talán | embodied | 537 |
| talán | physical | 283 |
| talán | spatial | 1200 |

## Korlátok

- A keresés **nem teljes**: Semantic Scholar nélkül, korlátozott 2. snowball-körrel (csak 112 mag; a PDF-ből kinyert, témajel nélküli hivatkozások kimaradtak). A friss preprintek hivatkozási hálója az OpenAlexben részleges (a preprint-rekordoknak nincs referencialistája).
- A 2. lépcsős triázst egyetlen értékelő (Claude) végezte absztrakt alapján (sokszor 170–700 karakteres kivonat alapján), független második értékelő nélkül; a hallgató ellenőrzése nélkül a bent/talán határ szubjektív.
- Az R1/R2 script-szabály validálása mintán történt (R1 arXiv-réteg: 5/63 bent → a hallgató döntése alapján ott kézi triázs; OpenAlex-réteg 0/87; R2 0/50). A csak OpenAlexből jövő, R1-gyel kizárt rekordok között maradhat releváns cikk (a 0/87 felső konfidenciahatára nem nulla).
- Négy OpenAlex-lekérdezés csonkolt (A01, A05, B04, E03); az arXiv párjaik nem csonkoltak.
- Csak angol nyelvű, cím+absztrakt alapú kulcsszavas keresés; az API-k relevanciamodelljei eltérnek.
- Az évszámok és venue-k az API-metaadatokból származnak, nincsenek egyenként ellenőrizve.
- A fuzzy-dedup csak a bent/talán halmazon futott; a „valószínű” jelölésű párok ellenőrzendők.
