#!/usr/bin/env python3
"""Kimeneti táblák a triázs után (közbenső, verziózott): outputs/*_v{N}.

  report.py [--v 1]

Bemenet: data/candidates.csv, data/triage.csv, data/dedup_fuzzy_v1.csv (duplikátum -> kanonikus).
A fuzzy-duplikátumokat kihagyja, a kanonikus rekordot tartja meg. Meglévő kimenetet nem ír felül.
"""
import collections
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "outputs"
GROUPS = {"A": "térbeli", "B": "fizikai", "C": "affordance/embodied", "D": "kombinált", "E": "hibaelemzés", "F": "kiegészítő (v2)"}


def rd(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(v):
    paths = {k: OUT / f"{k}_v{v}.{ext}" for k, ext in
             [("prisma", "md"), ("bent_by_group", "csv"), ("combined_candidates", "md"), ("included", "csv")]}
    if any(p.exists() for p in paths.values()):
        sys.exit(f"már létezik v{v} kimenet; adj meg új verziót (--v)")
    cand = {c["id"]: c for c in rd(DATA / "candidates.csv")}
    dup = {r["duplicate_id"]: r for r in rd(DATA / "dedup_fuzzy_v1.csv")}
    tri_all = rd(DATA / "triage.csv")
    tri = [r for r in tri_all if r["id"] not in dup]

    def groups(c):
        g = sorted({q[0] for q in c["query_ids"].split(";") if q[:1] in GROUPS})
        return "".join(g) or "-"

    # --- beválogatott (bent + talán) teljes lista
    inc = [r for r in tri if r["relevance"] in ("bent", "talán")]
    cols = ["id", "relevance", "category_tags", "query_groups", "year", "arxiv_id", "doi", "title",
            "venue", "found_via", "source_found_in", "note"]
    rows = []
    for r in sorted(inc, key=lambda r: (r["relevance"] != "bent", r["id"])):
        c = cand[r["id"]]
        rows.append({"id": r["id"], "relevance": r["relevance"], "category_tags": r["category_tags"],
                     "query_groups": groups(c), "year": c["year"], "arxiv_id": c["arxiv_id"], "doi": c["doi"],
                     "title": c["title"], "venue": c["venue"], "found_via": c["found_via"],
                     "source_found_in": c["source_found_in"], "note": r["note"]})
    for key, sel in [("included", rows), ("bent_by_group", [x for x in rows if x["relevance"] == "bent"])]:
        if key == "bent_by_group":
            prim = lambda x: next((t for t in ["combined", "physical", "affordance", "embodied", "spatial"]
                                   if t in x["category_tags"]), "egyéb")
            sel = sorted(sel, key=lambda x: (prim(x), x["year"], x["id"]))
            for x in sel:
                x["primary_group"] = prim(x)
        with open(paths[key], "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=(["primary_group"] if key == "bent_by_group" else []) + cols)
            w.writeheader()
            w.writerows(sel)

    # --- PRISMA-szerű számok
    cnt = collections.Counter(r["relevance"] for r in tri)
    by = collections.Counter((r["triaged_by"], r["relevance"]) for r in tri)
    excl = collections.Counter(r["exclusion_reason"].split(":")[0] + ": " +
                               r["exclusion_reason"].split(":", 1)[1].strip()[:45]
                               for r in tri if r["triaged_by"] == "script")
    src = collections.Counter(cand[r["id"]]["source_found_in"] for r in tri_all)
    def via_of(v):
        k = "keresés" in v
        o = any(x in v for x in ("snowball", "awesome"))
        return "mindkettő" if k and o else ("keresés" if k else "snowball/Awesome-lista")
    via = collections.Counter(via_of(cand[r["id"]]["found_via"]) for r in tri_all)
    tagc = collections.Counter()
    for x in rows:
        for t in x["category_tags"].split(";"):
            tagc[(x["relevance"], t or "(nincs)")] += 1
    L = [f"# PRISMA-szerű összesítő – v{v}", "",
         "> Állapot: a tervezett keresési lépések lefutottak (a protokoll v0.5 szerint). A 2. lépcsős triázs "
         "hallgatói validálása (data/review_sample_v1_blind.csv) még hátravan; ennek eredménye módosíthatja a számokat.", "",
         "## Azonosítás", "",
         "| forrás | állapot |", "|---|---|",
         "| arXiv API | 45/45 lekérdezés (queries.yaml v2: A–E + F01–F05) |",
         "| OpenAlex API | 45/45 lekérdezés (4 csonkolt: A01, A05, B04, E03; lásd run_log) |",
         "| Semantic Scholar | nem használt: kulcs nem szerezhető, kulcs nélkül 429 (protokoll v0.4) |",
         "| Snowball 1. kör | Yin-survey: OpenAlex (NSR-rekord, back+fwd); PhysBench, Mind the Gap: PDF-irodalomjegyzék (back), OpenAlex (fwd) |",
         "| GitHub Awesome-listák | 5 lista arXiv-hivatkozásai (BradyFU MLLM, mll-lab-nu spatial, arijitray1993 spatial, jiafei1224 intuitive physics, hq-King affordance) |",
         "| Snowball 2. kör | korlátozott: 112 mag (bent + combined/physical); fwd OpenAlex; back OpenAlex (19 mag) + PDF-irodalomjegyzék témaszűrővel (89 mag) |", "",
         f"Egyedi rekord a determinisztikus dedup (arXiv ID > DOI > normalizált cím) után: **{len(tri_all)}**", "",
         "Forrás szerint: " + ", ".join(f"{k}: {n}" for k, n in src.most_common()), "",
         "Megtalálás módja: " + ", ".join(f"{k}: {n}" for k, n in via.most_common()), "",
         f"Fuzzy-cím duplikátum (kézi ellenőrzés, `data/dedup_fuzzy_v1.csv`): **{len(dup)}** eltávolítva "
         f"→ **{len(tri)}** rekord", "",
         "## Szűrés", "",
         f"1. lépcső (script, cím+absztrakt szabályok): **{sum(v for (b, _), v in by.items() if b == 'script')}** kint", "",
         "| ok | db |", "|---|---|"] + [f"| {k} | {n} |" for k, n in excl.most_common()] + [
         "", f"2. lépcső (absztrakt-alapú kézi triázs, `triaged_by=claude`): "
         f"**{sum(v for (b, _), v in by.items() if b == 'claude')}** rekord → "
         f"bent {by[('claude', 'bent')]}, talán {by[('claude', 'talán')]}, kint {by[('claude', 'kint')]}", "",
         f"**Beválogatva (bent): {cnt['bent']}**, **talán: {cnt['talán']}** "
         "(a talán kategóriát nem dobtuk el; a teljes szöveges fázisban dől el)", "",
         "## Kategóriák (egy cikk több címkét kaphat)", "", "| relevancia | címke | db |", "|---|---|---|"] + [
         f"| {a} | {b} | {n} |" for (a, b), n in sorted(tagc.items())] + [
         "", "## Korlátok", "",
         "- A keresés **nem teljes**: Semantic Scholar nélkül, korlátozott 2. snowball-körrel (csak 112 mag; a PDF-ből kinyert, témajel nélküli hivatkozások kimaradtak). "
         "A friss preprintek hivatkozási hálója az OpenAlexben részleges (a preprint-rekordoknak nincs referencialistája).",
         "- A 2. lépcsős triázst egyetlen értékelő (Claude) végezte absztrakt alapján (sokszor 170–700 karakteres "
         "kivonat alapján), független második értékelő nélkül; a hallgató ellenőrzése nélkül a bent/talán határ szubjektív.",
         "- Az R1/R2 script-szabály validálása mintán történt (R1 arXiv-réteg: 5/63 bent → a hallgató döntése "
         "alapján ott kézi triázs; OpenAlex-réteg 0/87; R2 0/50). A csak OpenAlexből jövő, R1-gyel kizárt rekordok "
         "között maradhat releváns cikk (a 0/87 felső konfidenciahatára nem nulla).",
         "- Négy OpenAlex-lekérdezés csonkolt (A01, A05, B04, E03); az arXiv párjaik nem csonkoltak.",
         "- Csak angol nyelvű, cím+absztrakt alapú kulcsszavas keresés; az API-k relevanciamodelljei eltérnek.",
         "- Az évszámok és venue-k az API-metaadatokból származnak, nincsenek egyenként ellenőrizve.",
         "- A fuzzy-dedup csak a bent/talán halmazon futott; a „valószínű” jelölésű párok ellenőrzendők.", ""]
    paths["prisma"].write_text("\n".join(L), encoding="utf-8")

    # --- kombinált lista
    comb = [x for x in rows if "combined" in x["category_tags"]]
    sp = [x for x in rows if "combined" not in x["category_tags"] and "spatial" in x["category_tags"]
          and ("physical" in x["category_tags"] or "affordance" in x["category_tags"])]
    fmt = lambda x: (f"| {x['id']} | {x['relevance']} | {x['year']} | {x['arxiv_id'] or x['doi']} | "
                     f"{x['title'].replace('|', '/')} | {x['category_tags']} |")
    head = ["| id | rel. | év | arXiv/DOI | cím | címkék |", "|---|---|---|---|---|---|"]
    M = [f"# Kombinált (térbeli × fizikai/affordance) jelöltek – v{v}", "",
         "Olvasottsági szint: **csak cím + absztrakt** (teljes szöveget nem olvastunk). "
         "A „combined” címke azt jelenti, hogy az absztrakt alapján a munka térbeli ÉS fizikai/affordance "
         "következtetést **együtt, egy feladatban** vizsgál. Ez a teljes szöveges fázisban ellenőrzendő.", "",
         f"## A) Explicit „combined” címke ({len(comb)})", ""] + head + [fmt(x) for x in comb] + [
         "", f"## B) Térbeli és fizikai/affordance címke együtt, „combined” nélkül ({len(sp)})", "",
         "Ezek többnyire egy benchmarkon belül két külön dimenziót mérnek, vagy módszert/rendszert írnak le, "
         "nem célzottan kombinált itemeket.", ""] + head + [fmt(x) for x in sp] + [""]
    paths["combined_candidates"].write_text("\n".join(M), encoding="utf-8")
    for p in paths.values():
        print("írva:", p.relative_to(ROOT))


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[a.index("--v") + 1]) if "--v" in a else 1)
