# Statisztikai módszerek a kapcsolódó munkákban – jegyzetek v1 (2026-10-30)

**Kérdés:** hogyan kezelik a hasonló VLM-benchmarkok a mintavételi véletlent (temperature, seed, ismétlések), és hogyan számolnak bizonytalanságot (bootstrap, CI)?

**Forrás és olvasottsági szint:** a `raw/pdf/` 98 helyben elérhető teljes szövege (pdftotext). Ez a 2501 tételes korpusznak csak kis része. Célzott kulcsszavas keresés volt (bootstrap, confidence interval, seed, temperature, runs, standard deviation/error, significance). A találatok **környezetét** olvastam, nem a teljes cikkeket. A címek az `outputs/included_v6.csv`-ből valók. Szkriptek: scratchpad `lit_stats/` (count.py, ctx.py).

## 1. Egyetlen futás, determinisztikus dekódolás, nincs ismétlés

| id | arXiv | cím (rövid) | mit írnak |
|---|---|---|---|
| P02681 | 2501.16411 | PhysBench | „setting the temperature to 0” (VLMEvalKit protokoll) |
| P01279 | 2511.20937 | ENACT | „the decoding temperature for all models was set to 0” a determinisztikusság miatt. Seedeket csak egy zajrobusztussági ablációban használnak (3 seed, mean ± SD). |
| P02507 | 2609.11022 | New Evidence, Same Choice | „greedy decoding”. A bizonytalanságot ld. a 3. pontban. |
| P02530 | 2605.29585 | World Models in Words | „Temperature is set to 0.0 where the endpoint accepts it”; a rerankinghez 0,7. |
| P00027 | 2609.21493 | PolyBridgeBench | „fixed low-temperature protocol” egy futással. Korlátként rögzítik: „confidence intervals would require repeated complete runs”. |
| P02509 | 2609.00658 | Label-Free Equivariance Training | Megjegyzik, hogy az API „is not deterministic at temperature zero”, ezért párosított itemeken hasonlítanak. |

## 2. Ismétlés több seeddel, átlag (± szórás a futások között)

| id | arXiv | cím (rövid) | mit írnak |
|---|---|---|---|
| P00690 | 2412.12693 | SPHERE | „we evaluate each question 5 times using different random seeds and average the validity and accuracy scores across these runs”. MCQ-nál seedenként keverik az opciók sorrendjét. **Nem derül ki, hogy a seed kérdésenként más-e, vagy futásonként közös.** Intervallum nincs. |
| P02545 | 2601.16007 | PhysicsMind | „Values after ± represent standard deviation across multiple runs (n = 5)”. A modellcsoportokat kétmintás t-próbával hasonlítják össze. |
| P00116 | 2607.00491 | MindEdit-Bench | „with three runs each” |

## 3. Bootstrap

| id | arXiv | cím (rövid) | mit húznak újra | részletek |
|---|---|---|---|---|
| P02530 | 2605.29585 | World Models in Words | példákat (itemeket), egyirányúan | „resample examples with replacement B = 1,000 times using seed 2026 … report the 2.5th and 97.5th percentiles” |
| P02507 | 2609.11022 | New Evidence, Same Choice | **teljes családokat (klaszter-bootstrap)** | „2,000 seeded bootstrap resamples of complete families”; „Linked observations remain together, and variant differences use matched subsets”; „pointwise and do not provide joint coverage”. Efron (1981)-re hivatkoznak. |
| P02543 | 2602.13294 | VisPhyWorld | jeleneteket, párosítva | „paired bootstrap confidence intervals over per-scene differences” (N = 209) |
| P02509 | 2609.00658 | Label-Free Equivariance Training | itemeket, párosított különbségre | „95% bootstrap intervals over items” |
| P00519 | 2509.08270 | Interpretable Physics Reasoning … | nem írják le | „bootstrap resampling with 1000 iterations”; a mintavételi egységet nem adják meg |
| P02585 | 2502.15678 | Limits of Fine-Tuning … | κ-eloszlást | 10 000 újramintavétel, a középső 95 percentilis |

## 4. Modellalapú becslés

| id | arXiv | cím (rövid) | mit írnak |
|---|---|---|---|
| P00848 | 2508.10770 | Probing Spatio-Physical Reasoning | „linear mixed-effects model”, fix hatású meredekség 95%-os CI-vel és p-értékkel (a magasság hatása a torzításra) |

## Megfigyelések

- **Kétirányú (item × ismétlés) bootstrapet** a 98 helyben elérhető szöveg között nem találtam. Ez csak erre a 98 szövegre igaz, a teljes korpuszra vagy a statisztikai szakirodalomra nem.
- **A legközelebbi minta a P02507:** csoportos (család szerinti) bootstrap, az összetartozó megfigyelések együtt maradnak. Ez a mi csoport = torony/tárgy megoldásunknak felel meg. Ismétlés-dimenziójuk nincs, mert greedy dekódolással futnak.
- **Az ismétléses munkák (SPHERE, PhysicsMind) átlagot és szórást közölnek, intervallum nélkül.** A SPHERE leírása alapján nem dönthető el, hogy a seed kérdésenként vagy futásonként változik-e. Ha futásonként, náluk is fennállhat a közös seed-zaj, amit nálunk a PC-szakaszban láttunk.
- **A temperature 0 vagy a greedy dekódolás a leggyakoribb.** A PolyBridgeBench és a P02509 kifejezetten megjegyzi, hogy ez nem teszi lehetővé a futásközi intervallumot, vagy hogy API-n nem is determinisztikus.
