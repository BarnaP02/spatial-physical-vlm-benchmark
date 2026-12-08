# PRISMA-szerű összesítő – v2 (KÖZBENSŐ)

> Közbenső állapot: az S2-keresés, a PhysBench és a Mind the Gap snowballja, a 2. snowball-kör és a telítettségi ellenőrzés még hátravan (lásd „Korlátok”). A számok ezért nem végleges számok.

## Azonosítás

| forrás | állapot |
|---|---|
| arXiv API | 40/40 lekérdezés |
| OpenAlex API | 40/40 lekérdezés (4 csonkolt, lásd run_log) |
| Semantic Scholar | 0/40 – API-kulcsra vár |
| Snowball 1. kör | Yin-survey (NSR, OpenAlex, back+fwd); PhysBench, Mind the Gap: hiányos |
| Snowball 2. kör | nem futott |

Egyedi rekord a determinisztikus dedup (arXiv ID > DOI > normalizált cím) után: **10328**

Forrás szerint: openalex: 5486, arxiv;openalex: 4003, arxiv: 839

Megtalálás módja: keresés: 9406, snowball: 860, mindkettő: 62

Fuzzy-cím duplikátum (kézi ellenőrzés, `data/dedup_fuzzy_v1.csv`): **34** eltávolítva → **10294** rekord

## Szűrés

1. lépcső (script, cím+absztrakt szabályok): **4137** kint

| ok | db |
|---|---|
| script-R1: gyenge témajel | 1700 |
| script: nincs vizuális/multimodális jel | 1042 |
| script-R2: nincs absztrakt, nincs címjel | 769 |
| script: nincs térbeli/fizikai/affordance jel | 523 |
| script: se vizuális/multimodális, se tématerm | 98 |
| script: időablakon kívül, témajel nélkül | 5 |

2. lépcső (absztrakt-alapú kézi triázs, `triaged_by=claude`): **6157** rekord → bent 689, talán 1542, kint 3926

**Beválogatva (bent): 689**, **talán: 1542** (a talán kategóriát nem dobtuk el; a teljes szöveges fázisban dől el)

## Kategóriák (egy cikk több címkét kaphat)

| relevancia | címke | db |
|---|---|---|
| bent | affordance | 31 |
| bent | combined | 13 |
| bent | combined? | 1 |
| bent | embodied | 67 |
| bent | physical | 112 |
| bent | spatial | 612 |
| talán | (nincs) | 20 |
| talán | affordance | 156 |
| talán | embodied | 491 |
| talán | physical | 203 |
| talán | spatial | 1094 |

## Korlátok

- A keresés **nem teljes**: a Semantic Scholar még nem futott, a snowballing hiányos (lásd fent). A friss preprintek hivatkozási hálója az OpenAlexben részleges (a preprint-rekordoknak nincs referencialistája).
- A 2. lépcsős triázst egyetlen értékelő (Claude) végezte absztrakt alapján (sokszor 170–700 karakteres kivonat alapján), független második értékelő nélkül; a hallgató ellenőrzése nélkül a bent/talán határ szubjektív.
- Az R1/R2 script-szabály validálása mintán történt (R1 arXiv-réteg: 5/63 bent → a hallgató döntése alapján ott kézi triázs; OpenAlex-réteg 0/87; R2 0/50). A csak OpenAlexből jövő, R1-gyel kizárt rekordok között maradhat releváns cikk (a 0/87 felső konfidenciahatára nem nulla).
- Négy OpenAlex-lekérdezés csonkolt (A01, A05, B04, E03); az arXiv párjaik nem csonkoltak.
- Csak angol nyelvű, cím+absztrakt alapú kulcsszavas keresés; az API-k relevanciamodelljei eltérnek.
- Az évszámok és venue-k az API-metaadatokból származnak, nincsenek egyenként ellenőrizve.
- A fuzzy-dedup csak a bent/talán halmazon futott; a „valószínű” jelölésű párok ellenőrzendők.
