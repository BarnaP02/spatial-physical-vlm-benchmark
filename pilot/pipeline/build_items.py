"""PILOT_01 – 1. lépés, főprogram: az A és a B irány itemjeinek kiírása a pilot/items/v1/ mappába.

Futtatás (a pipeline/ mappából):
    python build_items.py              → pilot/items/v2/
    python build_items.py <mappa>      → a megadott mappába (pl. próbához a scratchpadbe)

Ha a célmappa már létezik, leáll és nem ír felül (1d). Ugyanazzal a két seeddel bájtra azonos
kimenetet ad; ezért a manifest nem tartalmaz dátumot (a futás ideje a run_log.md-be kerül; MP2).
Terv: docs/PILOT_01_impl_plan_v1.md, 1d; MP1–MP3 (hallgató, 2026-10-24).
"""
import json
import random
import shutil
import sys
from collections import Counter
from pathlib import Path

import a_targets
import b_generator
import b_physics
import b_sampler
import tower_physics
import tower_sampler
from a_generator import generate_a
from b_generator import generate_b

A_SEED = 1               # MP1: külön seed az A és a B iránynak; így a B változtatása nem érinti az A-t
B_SEED = 1
HERE = Path(__file__).parent
QUESTIONS = HERE / "questions_v1.json"
DEFAULT_OUT = HERE.parent / "items" / "v2"   # v2: D6 (a v1-et előállító kód: pilot/archive/pipeline_items_v1/)
EXPECTED = {"A": 220, "B": 150}   # elemszámok (1b): A 40·5 + 20 K; B 40·3 + 20 K + 10 PC-1


def check_output(scenes, items, questions):
    """A kiírás előtti ellenőrzések; a hibák listáját adja (üres = rendben)."""
    errors = []
    scene_ids = [s["scene_id"] for s in scenes]
    item_ids = [it["item_id"] for it in items]
    if len(set(scene_ids)) != len(scene_ids):
        errors.append("ismétlődő scene_id")
    if len(set(item_ids)) != len(item_ids):
        errors.append("ismétlődő item_id")

    known = set(scene_ids)
    for it in items:
        q = questions.get(it["question"])
        if it["scene_id"] not in known:
            errors.append(f"{it['item_id']}: nincs ilyen jelenet ({it['scene_id']})")
        if q is None:
            errors.append(f"{it['item_id']}: nincs ilyen kérdéskulcs ({it['question']})")
        elif q["options"] != it["options"]:
            errors.append(f"{it['item_id']}: a válaszlehetőségek eltérnek a questions.json-tól")
        if it["answer"] not in it["options"]:
            errors.append(f"{it['item_id']}: a helyes válasz nincs a lehetőségek között")

    counts = Counter(it["direction"] for it in items)
    for direction, n in EXPECTED.items():
        if counts[direction] != n:
            errors.append(f"{direction} irány: {counts[direction]} item (elvárt: {n})")
    return errors


def write_jsonl(path, records):
    """Soronként egy JSON rekord, a mezők a megadott sorrendben."""
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def manifest(a, b, items):
    """MP3: seedek, forrás, konstansok, elemszámok, helyes válaszok, elvetések. Dátum nincs benne (MP2)."""
    return {
        "a_seed": A_SEED,
        "b_seed": B_SEED,
        "questions": QUESTIONS.name,
        "plan": "docs/PILOT_01_impl_plan_v1.md",
        "constants": {
            "A": {"margin": tower_physics.MARGIN, "max_margin": tower_sampler.MAX_MARGIN,
                  "w_range": tower_sampler.W_RANGE, "h_range": tower_sampler.H_RANGE,
                  "easy_blocks": a_targets.EASY_BLOCKS, "k_quota": a_targets.K_QUOTA,
                  "figure_offset_max": a_targets.OFFSET_MAX},
            "B": {"margin": b_physics.MARGIN, "max_margin": b_sampler.MAX_MARGIN,
                  "grid": b_sampler.GRID, "pc1_square": b_generator.SQUARE},
        },
        "counts": {
            "items": len(items),
            "by_type": dict(sorted(Counter(f"{it['direction']}-{it['type']}" for it in items).items())),
            "scenes": {"A": len(a["scenes"]), "B": len(b["scenes"])},
        },
        "answer_counts": {"A": a["answer_counts"], "B": b["answer_counts"]},
        "rejects": {"A": a["rejects"], "B": b["rejects"]},
    }


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")

    a = generate_a(random.Random(A_SEED))
    b = generate_b(random.Random(B_SEED))
    scenes = a["scenes"] + b["scenes"]
    physics = a["physics"] + b["physics"]
    items = a["items"] + b["items"]
    with open(QUESTIONS, encoding="utf-8") as f:
        questions = json.load(f)["questions"]

    errors = check_output(scenes, items, questions)
    if errors:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(errors))

    out.mkdir(parents=True)
    write_jsonl(out / "scenes.jsonl", scenes)
    write_jsonl(out / "physics.jsonl", physics)
    write_jsonl(out / "items.jsonl", items)
    shutil.copyfile(QUESTIONS, out / "questions.json")
    with open(out / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest(a, b, items), f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Kész: {out} ({len(scenes)} jelenet, {len(items)} item)")


if __name__ == "__main__":
    main()
