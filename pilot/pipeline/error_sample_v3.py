"""PILOT_02 – rétegzett minta a rossz válaszokból a hiba-kategóriák kézi kódolásához.

Futtatás (a pipeline/ mappából, a readable_v3.py után): python3 error_sample_v3.py [kimenet, alap: analysis/error_codes_v3]
Minta: csak rossz válasz, fő szöveg; típusonként N_PER_TYPE, egy itemből legfeljebb egy (több jelenet), SEED.
Kimenet: sample.json (a readable_v3 rekordja + jelenet-összefoglaló), sample.md (olvasónézet), codebook.md.
Ha a kimenet létezik, leáll. A kódokat a kódoló a codes.csv-be írja (külön lépés, kézzel).
Terv: hallgató, 2026-11-24 (típusonként 10, a kódkönyv a codebook.md-ben).
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

from a_towers_v3 import decoy_levels

HERE = Path(__file__).parent
PILOT = HERE.parent
SRC = PILOT / "analysis" / "readable_v3"
DEFAULT_OUT = PILOT / "analysis" / "error_codes_v3"
SEED = 1
N_PER_TYPE = 10
TYPES = {"A-S": "main_v3__A-S", "A-P": "main_v3__A-P", "A-P-o": "main_v3__A-P-o", "A-K": "main_v3__A-K",
         "A-S-trap": "trap_v3__A-S-trap", "A-K-trap": "trap_v3__A-K-trap", "A-PC-facing": "trap_v3__A-PC-facing",
         "A-PC-figure": "pc_v3", "B-S": "b_main_v3", "B-P": "b_main_v3", "B-K": "b_main_v3"}

CODEBOOK = """# Kódkönyv – rossz válaszok (hallgató, 2026-11-24)

Esetenként egy fő kód és legfeljebb egy mellék. A jelenet adatai (geometria, csali szintek, kockák, bábu) a
sample.md-ben az elem mellett állnak; a modell állításait ezekkel vetjük össze (a képet a kódoló nem nézi).

| kód | név | mikor |
|---|---|---|
| FRAME | nézőpont-leképezési hiba | a helyzetet és a kamerához viszonyított irányt jól írja le, de rosszul viszi át a bábu / torony nézőpontjába (pl. „a háttal ülő bábu balja a kép jobbja”, „kamera felé néz → háttal a toronynak”) |
| FACING | irány-feltevés | a bábu irányát nem a képből állapítja meg, hanem feltételezi („assume figure faces the tower”) |
| SCENE | félreolvasott jelenet | a leírás ellentmond a jelenet adatainak (melyik oldalon a kocka, hol a bábu, melyik hasáb merre lóg ki) |
| PHYS | hibás fizikai ítélet | a leírt geometria stimmel, de a dőlésről hozott ítélet rossz; mellékjelzés: csali, ha egy csali szint kilógására hivatkozik |
| GUESS | tippelés | nincs döntő érv; kifejezett bizonytalanság után tippel, vagy előfeltevés dönt („typical puzzle”) |
| ROT | forgatási / tükrözési hiba | csak B-S / B-K: a forgatás iránya vagy a tükörkép összekeveredik |
| OTHER | egyéb, nem eldönthető | |

Koordináták: a kamera 0°-ról néz; a kép jobb oldala = +x. 0°-os bábu: a kamera és a torony között, a
torony felé néz (háttal a kamerának) → a bábu balja = a kép bal oldala. 180°-os bábu: a torony mögött,
a torony (és a kamera) felé néz → a bábu balja = a kép jobb oldala. A csapdakör „away” jelenetein fordítva.
"""


def tower_summary(scene, physics):
    """Hasábonként: szülő, x-tartomány, kilógás a szülőhöz képest (bal / jobb); a statikai szintek
    állapota és margója; a csali szintek; a szimulált dőlés iránya és az elsőként billenő hasábok."""
    blocks = scene["blocks"]
    out = []
    for i, b in enumerate(blocks):
        parent = b.get("parent", i - 1 if i else None)
        lo, hi = b["x"] - b["w"] / 2, b["x"] + b["w"] / 2
        line = f"#{i} x {lo:+.2f}…{hi:+.2f}"
        if parent is not None:
            p = blocks[parent]
            plo, phi = p["x"] - p["w"] / 2, p["x"] + p["w"] / 2
            line += f" (szülő #{parent}; kilóg balra {plo - lo:+.2f}, jobbra {hi - phi:+.2f})"
        out.append(line)
    st = physics["static"]
    levels = [f"szint {lv['level']}: {lv['status']}, margó {lv['margin']:+.2f}" for lv in st["levels"]]
    sim = physics["sim"]["frictions"]["0.5"]
    return {"blocks": out, "levels": levels, "decoys": decoy_levels(st) if st["verdict"] == "falls" else [],
            "fall_direction": physics["direction"], "onset_blocks": sim["onset"]["blocks"]}


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    scenes = {s["scene_id"]: s for s in map(json.loads, open(PILOT / "items/v3/scenes.jsonl", encoding="utf-8"))}
    physics = {p["scene_id"]: p for p in map(json.loads, open(PILOT / "items/v3/physics.jsonl", encoding="utf-8"))}
    rng = random.Random(SEED)
    sample = []
    for typ, fname in TYPES.items():
        recs = [r for r in json.loads((SRC / f"{fname}.json").read_text(encoding="utf-8"))
                if r["type"] == typ and r["variant"] == "main" and not r["correct"]]
        by_item = defaultdict(list)
        for r in recs:
            by_item[r["item_id"]].append(r)
        items = sorted(by_item)
        rng.shuffle(items)
        for iid in items[:N_PER_TYPE]:
            r = rng.choice(by_item[iid])
            sid = iid.split("-" + typ.split("-", 1)[1])[0] if typ.startswith("A") else None
            extra = {}
            if sid in scenes:
                s = scenes[sid]
                extra = {"scene_full": {k: s.get(k) for k in ("level", "tricky", "fall", "red_side", "figure_base",
                                                               "figure_facing", "figure_yaw_extra")},
                         "tower": tower_summary(s, physics[sid])}
            sample.append({"code_id": f"E{len(sample) + 1:03d}", **r, **extra})
    out.mkdir(parents=True)
    (out / "sample.json").write_text(json.dumps(sample, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "codebook.md").write_text(CODEBOOK, encoding="utf-8")
    md = ["# Hiba-minta (rossz válaszok, fő szöveg)", ""]
    for r in sample:
        md += [f"## {r['code_id']} · {r['item_id']} r{r['rep']} · {r['type']}", "",
               f"*{r['question']}* · helyes: **{r['truth']}** · kinyert: **{r['parsed']}** · item-pontosság {r['item_p']:.2f}", ""]
        if "scene_full" in r:
            md += [f"jelenet: {r['scene_full']}", ""]
            t = r["tower"]
            md += ["torony: " + " | ".join(t["blocks"]), "", "statika: " + " | ".join(t["levels"]) +
                   f" · csali szintek: {t['decoys']} · szimulált dőlés: {t['fall_direction']}, elsőként billen: {t['onset_blocks']}", ""]
        md += [f"> {s}  " for s in r["thinking"]]
        md += ["", f"**{r['answer_line']}** — {r['explanation']}", ""]
    (out / "sample.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Kész: {out} ({len(sample)} elem)")


if __name__ == "__main__":
    main()
