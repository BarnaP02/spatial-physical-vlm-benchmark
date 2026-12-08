"""PILOT_02 – új vak minta a kódkönyv v3 megbízhatóságának méréséhez (a 110-es mintán kívüli itemekből).

Futtatás (a pipeline/ mappából): python3 error_blind_v3.py [kimenet, alap: analysis/error_codes_v3/blind2]
Minta: rossz válasz, fő szöveg; a 110-es minta (error_codes_v3/sample.json) itemjei kizárva; típusonként 2,
két (véletlen) típusból 1 → 20 elem; SEED. Kimenet: blind2_20.md (olvasólap, kódok nélkül),
blind2_20_codes.csv (üres kódolólap), blind2_key.json (az elemek azonosítói). Ha a kimenet létezik, leáll.
Terv: hallgató, 2026-11-25 (kalibráció után új vak minta).
"""
import csv
import json
import random
import sys
from pathlib import Path

from error_sample_v3 import TYPES, tower_summary

HERE = Path(__file__).parent
PILOT = HERE.parent
SRC = PILOT / "analysis" / "readable_v3"
SAMPLE = PILOT / "analysis" / "error_codes_v3" / "sample.json"
DEFAULT_OUT = PILOT / "analysis" / "error_codes_v3" / "blind2"
SEED = 25


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    used = {r["item_id"] for r in json.loads(SAMPLE.read_text(encoding="utf-8"))}
    scenes = {s["scene_id"]: s for s in map(json.loads, open(PILOT / "items/v3/scenes.jsonl", encoding="utf-8"))}
    physics = {p["scene_id"]: p for p in map(json.loads, open(PILOT / "items/v3/physics.jsonl", encoding="utf-8"))}
    rng = random.Random(SEED)
    types = list(TYPES)
    rng.shuffle(types)
    pick = []
    for i, typ in enumerate(types):
        recs = [r for r in json.loads((SRC / f"{TYPES[typ]}.json").read_text(encoding="utf-8"))
                if r["type"] == typ and r["variant"] == "main" and not r["correct"] and r["item_id"] not in used]
        items = sorted({r["item_id"] for r in recs})
        for iid in rng.sample(items, 2 if i < 9 else 1):
            pick.append(rng.choice([r for r in recs if r["item_id"] == iid]))
    rng.shuffle(pick)
    out.mkdir(parents=True)
    md = ["# Vak kódolás 2 – 20 elem (kódkönyv v3)", "",
          "Csak a codebook_v3.md alapján kódolj. Elemenként egy fő kód, legfeljebb egy mellék; A-P / A-P-o-nál csali = igen, "
          "ha a modell csali szintre hivatkozik. A kódokat a blind2_20_codes.csv-be írd.", ""]
    key = []
    for i, r in enumerate(pick, 1):
        bid = f"W{i:02d}"
        key.append({"blind_id": bid, "item_id": r["item_id"], "rep": r["rep"], "type": r["type"]})
        md += [f"## {bid} · {r['item_id']} r{r['rep']} · {r['type']}", "",
               f"*{r['question']}* · helyes: **{r['truth']}** · kinyert: **{r['parsed']}**", ""]
        sid = r["item_id"].split("-" + r["type"].split("-", 1)[1])[0] if r["type"].startswith("A") else None
        if sid in scenes:
            s = scenes[sid]
            t = tower_summary(s, physics[sid])
            md += [f"jelenet: szint {s['level']}, csalis: {s['tricky']}, bábu {s['figure_base']}° "
                   f"({s.get('figure_facing', 'toward')}), piros kocka: {s['red_side']}", "",
                   "torony: " + " | ".join(t["blocks"]), "",
                   f"csali szintek: {t['decoys']} · szimulált dőlés (a képen): {t['fall_direction']}", ""]
        md += [f"> {x}  " for x in r["thinking"]] + ["", f"**{r['answer_line']}** — {r['explanation']}", ""]
    (out / "blind2_20.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / "blind2_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(out / "blind2_20_codes.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["blind_id", "item_id", "rep", "type", "primary", "secondary", "decoy", "note"])
        for k in key:
            w.writerow([k["blind_id"], k["item_id"], k["rep"], k["type"], "", "", "", ""])
    print(f"Kész: {out} ({len(pick)} elem)")


if __name__ == "__main__":
    main()
