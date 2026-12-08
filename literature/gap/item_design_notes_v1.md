# Itemtervezés a hasonló benchmarkokban – jegyzetek v1 (2026-11-01)

**Kérdés (hallgató):** hogyan készültek a hasonló tulajdonságot vizsgáló benchmarkok itemei? Ez segít megérteni, miért lehetnek a mi eredményeink (főleg a K és a Claude plafonja) ennyire jók.

**Olvasottsági szint:**
- P00848, FlipSet, MechBench, PhysicsMind, 2602.06033: célzott bekezdések a teljes szövegből (pdftotext, kulcsszavas kivágás).
- Mind the Gap, PhysBench: a szakdolgozat mappájában lévő korábbi összefoglalók (`Mind_the_Gap_osszefoglalo.md`, `PhysBench_osszefoglalo.md`).
- Egyik cikket sem olvastam végig ebben a körben.

## Összevetés

| benchmark | feladat | válaszforma | nehézség és csapda | eredmények (a cikk szerint) |
|---|---|---|---|---|
| P00848 (2508.10770), ShapeStacks | halom stabilitása (MuJoCo), 2–6 test, több nézet | True/False (2 opció) | „hard samples involve large misalignment in both stable and unstable cases”: a nehéz itemeknél a nagy eltolás stabil esetben is előfordul | „none of the open-source models achieve accuracy above 0.6”; o3: 0,641; „human expert performance of 0.779” |
| P00007 (2602.15892), FlipSet | L2 VPT: mit lát a majom a kártya hátoldalán (180°-os forgatás, 2D karakterlánc) | feleletválasztós; opciók: helyes, **egocentrikus** (a kamera nézete), **összetéveszthető** (vizuálisan hasonló), véletlen | célzott csapdaopciók, minden opció egy-egy hibatípushoz tartozik | a ToM 90,4%, a MR 26,1%, az L2 VPT 10,3% (24 modellen); „the vast majority perform below chance” (103 modell) |
| Mind the Gap (2503.19707) | mentális forgatás (MRT-szerű polycube) és más térbeli komponensek | 3 (könnyű) vagy 4 (nehéz) jelölt, a nem helyesek **tükrözött vagy hibás** formák | a tükörkép mint csapda | véletlenszint 32,37%, a legjobb modell 48,83% |
| PhysBench (2501.16411) | fizikai világértés (videó és kép), sokféle | feleletválasztós | — | a legjobb (GPT-4o) 49,49%, ember kb. 96% |
| MechBench (2410.00318) | 6 domén, köztük a stabilitás; klasszikus kognitív feladatok egyképes változatai | feleletválasztós | — | az emberek minden doménben jobbak |
| PhysicsMind (2601.16007) | tömegközéppont, emelő, Newton I.; szimulált és valós | VQA | kritika más benchmarkokról: „question formats highly regular … allowing methods to exploit linguistic or visual shortcuts” | — |
| P02581 (2602.06033) | tornyok stabilitása és építése (fizikai motor) | — | — | a stabilitás jól dekódolható az aktivációkból, de ez nem válik megbízható teljesítménnyé |

## Különbségek a mi itemeinkhez képest (PILOT_01)

1. **Két opció, csapda nélkül.** A miénk kétválasztós (véletlen: 50%). A FlipSet és a Mind the Gap 3–4 opciót használ, és minden rossz opció egy konkrét hibát fog meg (egocentrikus, tükörkép, hasonló alak). Nálunk az A-S-ben a rossz opció egyben a kamera nézete is, tehát egy egocentrikus csapda van, de csak ez az egy.
2. **A határeseteket kiszűrtük.**
   - A irány: a `tower_sampler` elveti a határeseteket („borderline”, `pilot/run_log.md`).
   - B irány: a margó |m| ∈ [0,15; 0,4].
   - A ShapeStacks éppen a határesetek és a megtévesztő eltolás miatt nehéz. Ott az ember is csak 0,779-et ér el.
3. **Kicsi, tiszta jelenetek.** Nálunk 2–4 hasáb, illetve 6–10 kocka, egyszínű render. A ShapeStacksben 2–6 test, több nézet; a PhysBench és a PhysicsMind valós felvételeket is használ.
4. **A K itemek kombinációja egyetlen bit.** A K válasza a P válaszából és egy fordításból adódik (a bábu szemközt ül → az oldalak felcserélődnek). Ha egy modell az S-t és a P-t is jól tudja, a K-hoz csak ezt a cserét kell elvégeznie. A FlipSetben a kombináció egy teljes karakterlánc elforgatása, és sokféleképpen el lehet rontani.
5. **Rendszeres sablon.** Kevés kérdésforma, kiegyensúlyozott 50–50%. A PhysicsMind szerint az ilyen formáknál lehetnek nyelvi vagy vizuális rövidítések. Egy korábbi megfigyelésünk (B irány, `run_log`): a 10 kockás tárgyaknál a kiralitás egyetlen kockán múlhat, így a B-S forgatás helyett „egy kocka megkeresése” lehet.
6. **Modellgeneráció.** A fenti cikkek főleg 2024–2025-ös modelleket mértek (GPT-4o, o3, InternVL2.5). Mi egy 2026-os Claude-ot is. A plafon tehát részben a modellek fejlődését is tükrözheti. Ezt a mi adatainkból nem lehet elválasztani az itemek könnyűségétől.

## Ami ebből még nem következik

A fenti különbségek magyarázhatják a plafont, de egyiket sem teszteltük. Az pedig, hogy a helyi modellek thinking nélkül a véletlen közelében voltak, inkább egybevág a fenti eredményekkel.
