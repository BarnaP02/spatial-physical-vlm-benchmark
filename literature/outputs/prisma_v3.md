# PRISMA-szerű összesítő – v3 (KÖZBENSŐ)

> Közbenső állapot: az F01–F05 kiegészítő lekérdezések OpenAlex-futása és egy snowball-mag (8 hivatkozás) OpenAlex-pótlása a napi API-keret miatt még hátravan. A számok ezért nem véglegesek.

## Azonosítás

| forrás | állapot |
|---|---|
| arXiv API | 45/45 lekérdezés (queries.yaml v2: A–E + F01–F05) |
| OpenAlex API | 40/45 lekérdezés (4 csonkolt, lásd run_log); F01–F05 hátravan |
| Semantic Scholar | nem használt: kulcs nem szerezhető, kulcs nélkül 429 (protokoll v0.4) |
| Snowball 1. kör | Yin-survey: OpenAlex (NSR-rekord, back+fwd); PhysBench, Mind the Gap: PDF-irodalomjegyzék (back), OpenAlex (fwd) |
| Snowball 2. kör | korlátozott: 112 mag (bent + combined/physical); fwd OpenAlex; back OpenAlex (19 mag) + PDF-irodalomjegyzék témaszűrővel (89 mag) |

Egyedi rekord a determinisztikus dedup (arXiv ID > DOI > normalizált cím) után: **11644**

Forrás szerint: openalex: 6106, arxiv;openalex: 4142, arxiv: 1396

Megtalálás módja: keresés: 9399, snowball: 1942, mindkettő: 303

Fuzzy-cím duplikátum (kézi ellenőrzés, `data/dedup_fuzzy_v1.csv`): **36** eltávolítva → **11608** rekord

## Szűrés

1. lépcső (script, cím+absztrakt szabályok): **4784** kint

| ok | db |
|---|---|
| script-R1: gyenge témajel | 1791 |
| script: nincs vizuális/multimodális jel | 1231 |
| script-R2: nincs absztrakt, nincs címjel | 831 |
| script: nincs térbeli/fizikai/affordance jel | 673 |
| script: se vizuális/multimodális, se tématerm | 215 |
| script: időablakon kívül, témajel nélkül | 43 |

2. lépcső (absztrakt-alapú kézi triázs, `triaged_by=claude`): **6824** rekord → bent 713, talán 1644, kint 4467

**Beválogatva (bent): 713**, **talán: 1644** (a talán kategóriát nem dobtuk el; a teljes szöveges fázisban dől el)

## Kategóriák (egy cikk több címkét kaphat)

| relevancia | címke | db |
|---|---|---|
| bent | affordance | 31 |
| bent | combined | 13 |
| bent | combined? | 1 |
| bent | embodied | 68 |
| bent | physical | 121 |
| bent | spatial | 627 |
| talán | (nincs) | 20 |
| talán | affordance | 166 |
| talán | embodied | 508 |
| talán | physical | 236 |
| talán | spatial | 1148 |

## Korlátok

- A keresés **nem teljes**: Semantic Scholar nélkül, korlátozott 2. snowball-körrel (csak 112 mag; a PDF-ből kinyert, témajel nélküli hivatkozások kimaradtak). A friss preprintek hivatkozási hálója az OpenAlexben részleges (a preprint-rekordoknak nincs referencialistája).
- A 2. lépcsős triázst egyetlen értékelő (Claude) végezte absztrakt alapján (sokszor 170–700 karakteres kivonat alapján), független második értékelő nélkül; a hallgató ellenőrzése nélkül a bent/talán határ szubjektív.
- Az R1/R2 script-szabály validálása mintán történt (R1 arXiv-réteg: 5/63 bent → a hallgató döntése alapján ott kézi triázs; OpenAlex-réteg 0/87; R2 0/50). A csak OpenAlexből jövő, R1-gyel kizárt rekordok között maradhat releváns cikk (a 0/87 felső konfidenciahatára nem nulla).
- Négy OpenAlex-lekérdezés csonkolt (A01, A05, B04, E03); az arXiv párjaik nem csonkoltak.
- Csak angol nyelvű, cím+absztrakt alapú kulcsszavas keresés; az API-k relevanciamodelljei eltérnek.
- Az évszámok és venue-k az API-metaadatokból származnak, nincsenek egyenként ellenőrizve.
- A fuzzy-dedup csak a bent/talán halmazon futott; a „valószínű” jelölésű párok ellenőrzendők.
