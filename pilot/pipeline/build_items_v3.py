"""PILOT_02 – az új A item bank (items/v3) összeállítása egy kötegből.

Bemenet: a szűrő 1. szakaszának mappája (targets, pairs, candidates_manifest) és a sim_select kimenete
(a kiválasztott jelenetek és a fizika: statikai + szimulációs eredmény).
Kimenet: scenes.jsonl (a fő kör 72 jelenete + a csapdakör 12 fordított jelenete), physics.jsonl,
items.jsonl (fő: 72 × 6; csapda: 24 × 5), pairs.jsonl (realizált párok, G1), trap_pairs.jsonl,
questions.json (questions_v3), manifest.json. A képeket utána a render_v3.py készíti (külön lépés).
Csak az A irány; a B a v2 itemjeivel fut (hallgató, 2026-11-22).

Futtatás (a pipeline/ mappából): python3 build_items_v3.py <stage1 mappa> <sim_select mappa> <kimenet>
Ha a kimenet létezik, leáll. Terv: docs/PILOT_02_generator_plan_v6.md, 7. pont 8.
"""
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

from a_pairs_v3 import G3, TYPES, answers, check_pairs, realize_pairs
from a_targets_v3 import A_SEED, check_batch
from a_trap_v3 import (G3_TURN, TRAP_TYPES, answers_trap, check_trap, select_trap, trap_scenes,
                       trap_targets)

HERE = Path(__file__).parent
QUESTIONS = HERE / "questions_v3.json"
MAIN_TYPES = ("S", "P", "K", "P-o", "PC-cube", "PC-figure")        # A-K minden jeleneten (hallgató, 2026-11-22)
TRAP_ITEM_TYPES = ("S-trap", "P-trap", "K-trap", "P-o-trap", "PC-facing")   # a csapdakörben nincs PC-cube / PC-figure
TRAP_ANSWER_KEY = {"S-trap": "A-S", "P-trap": "A-P", "K-trap": "A-K", "P-o-trap": "A-P-o", "PC-facing": "A-PC-facing"}


def load_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def write_jsonl(path, records):
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _item(target, typ, answer, questions, variant, pair_id):
    q = "A-" + typ
    return {"item_id": f"{target['scene_id']}-{typ}", "scene_id": target["scene_id"], "group": target["scene_id"],
            "direction": "A", "type": typ, "difficulty": target["level"], "question": q,
            "options": questions[q]["options"], "answer": answer, "variant": variant, "pair_id": pair_id,
            "batch": target["batch"]}


def build_batch_items(stage1, select_dir, questions):
    """Egy köteg itemjei. Visszatérés: dict (scenes, physics, items, pairs, trap_pairs, targets, trap_targets)."""
    targets, pairs = load_jsonl(stage1 / "targets.jsonl"), load_jsonl(stage1 / "pairs.jsonl")
    scenes, physics = load_jsonl(select_dir / "scenes.jsonl"), load_jsonl(select_dir / "physics.jsonl")
    batch = targets[0]["batch"]
    pair_of = {s: p["pair_id"] for p in pairs for s in (p["base"], p["derived"])}

    items = []
    for t in sorted(targets, key=lambda t: t["scene_id"]):
        ans = answers(t)
        items += [_item(t, typ, ans["A-" + typ], questions, "main", pair_of[t["scene_id"]]) for typ in MAIN_TYPES]

    chosen = select_trap(targets, pairs, batch)
    ttargets, tpairs = trap_targets(targets, chosen, batch)
    tpair_of = {s: p["pair_id"] for p in tpairs for s in (p["base"], p["derived"])}
    for t in ttargets:
        ans = answers_trap(t)
        items += [_item(t, typ, ans[TRAP_ANSWER_KEY[typ]], questions, "trap", tpair_of[t["scene_id"]])
                  for typ in TRAP_ITEM_TYPES]
    # a csapdakör eredeti jelenetének itemjei ugyanarra a képre mutatnak, de más az azonosítójuk:
    # "<scene_id>-S-trap" (a fő kör itemje "<scene_id>-S"), így nem ütköznek

    turned = trap_scenes(ttargets, scenes)
    phy = {r["scene_id"]: r for r in physics}
    turned_phys = [{**phy[s["scene_id"][:-2]], "scene_id": s["scene_id"], "inherited_from": s["scene_id"][:-2]}
                   for s in turned]
    tt_by = {t["scene_id"]: t for t in ttargets}
    realized_trap = [{**p, "expect": {typ: ("same" if answers_trap(tt_by[p["base"]])[typ]
                                             == answers_trap(tt_by[p["derived"]])[typ] else "flip")
                                      for typ in TRAP_TYPES}} for p in tpairs]
    return {"scenes": sorted(scenes + turned, key=lambda s: s["scene_id"]),
            "physics": sorted(physics + turned_phys, key=lambda r: r["scene_id"]),
            "items": items, "pairs": realize_pairs(targets, pairs), "trap_pairs": realized_trap,
            "targets": targets, "raw_pairs": pairs, "trap_targets": ttargets, "trap_raw_pairs": tpairs,
            "batch": batch}


def check_items(b, questions):
    """Ellenőrzés; a hibák listája (üres = rendben):
    1. darabszámok: fő 72 × 6 = 432, csapda 24 × 5 = 120; egyedi item_id; minden item jelenete létezik
       (a csapdakör eredeti jelenete a fő kör jelenete);
    2. típusonként fele-fele válasz (fő: 36/36; csapda: 12/12);
    3. a realizált párok a G3 / G3_TURN szerint; a kiosztás és a csapdakör ellenőrzése üres;
    4. a fő itemek csak tower bevezetős, a csapda itemek csak tower_trap bevezetős kérdésre mutatnak;
    5. a válasz a kérdés opciói közül való."""
    errors = []
    items, scenes = b["items"], {s["scene_id"]: s for s in b["scenes"]}
    main = [i for i in items if i["variant"] == "main"]
    trap = [i for i in items if i["variant"] == "trap"]
    if len(main) != 72 * len(MAIN_TYPES) or len(trap) != 24 * len(TRAP_ITEM_TYPES):
        errors.append(f"1. {len(main)} fő és {len(trap)} csapda item")
    if len({i["item_id"] for i in items}) != len(items):
        errors.append("1. ismétlődő item_id")
    missing = sorted({i["scene_id"] for i in items} - set(scenes))
    if missing:
        errors.append(f"1. hiányzó jelenet: {missing[:3]}")
    for variant, group, half in (("main", main, 36), ("trap", trap, 12)):
        for typ, c in sorted(Counter(i["type"] for i in group).items()):
            vals = Counter(i["answer"] for i in group if i["type"] == typ)
            if sorted(vals.values()) != [half, half]:
                errors.append(f"2. {variant} {typ}: {dict(vals)}")
    errors += [f"3. {e}" for e in check_pairs(b["pairs"], b["targets"])]
    errors += [f"3. {e}" for e in check_batch(b["targets"], b["raw_pairs"])]
    errors += [f"3. {e}" for e in check_trap(b["targets"], b["raw_pairs"], b["trap_targets"], b["trap_raw_pairs"],
                                             b["scenes"])]
    for p in b["trap_pairs"]:
        if p["expect"] != G3_TURN:
            errors.append(f"3. {p['pair_id']}: a csapdapár nem a G3_TURN szerint")
    for i in items:
        intro = questions[i["question"]]["intro"]
        if intro != ("tower" if i["variant"] == "main" else "tower_trap"):
            errors.append(f"4. {i['item_id']}: {intro} bevezető")
        if i["answer"] not in questions[i["question"]]["options"]:
            errors.append(f"5. {i['item_id']}: a válasz nem opció")
    return errors


def main():
    stage1, select_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    questions = json.load(open(QUESTIONS, encoding="utf-8"))["questions"]
    b = build_batch_items(stage1, select_dir, questions)
    errors = check_items(b, questions)
    if errors:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(errors[:20]))
    out.mkdir(parents=True)
    write_jsonl(out / "scenes.jsonl", b["scenes"])
    write_jsonl(out / "physics.jsonl", b["physics"])
    write_jsonl(out / "items.jsonl", b["items"])
    write_jsonl(out / "pairs.jsonl", b["pairs"])
    write_jsonl(out / "trap_pairs.jsonl", b["trap_pairs"])
    shutil.copyfile(QUESTIONS, out / "questions.json")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    manifest = {
        "a_seed": A_SEED, "batches": [b["batch"]], "questions": QUESTIONS.name, "direction": "A",
        "plan": "docs/PILOT_02_generator_plan_v6.md", "b_items": "items/v2 (változatlan)",
        "inputs": {"stage1": str(stage1), "select": str(select_dir),
                   "candidates_manifest_sha256": sha(stage1 / "candidates_manifest.json"),
                   "select_manifest_sha256": sha(select_dir / "select_manifest.json")},
        "script_sha256": sha(__file__),
        "counts": {"scenes": len(b["scenes"]), "items": len(b["items"]),
                   "by_type": dict(sorted(Counter(f"{i['variant']}:{i['type']}" for i in b["items"]).items())),
                   "pairs": len(b["pairs"]), "trap_pairs": len(b["trap_pairs"])},
        "files": {n: sha(out / n) for n in ("scenes.jsonl", "physics.jsonl", "items.jsonl", "pairs.jsonl",
                                            "trap_pairs.jsonl", "questions.json")},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out} ({len(b['scenes'])} jelenet, {len(b['items'])} item)")


if __name__ == "__main__":
    main()
