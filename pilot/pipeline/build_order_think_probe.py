"""PILOT_01 – thinking-próba, 1. darab: a próba sorrendfájlja.

Futtatás (a pipeline/ mappából):
    python build_order_think_probe.py      → pilot/runs/order_think_probe_v1/

A 10 próbaitem rögzített szabállyal: minden cellából a legkisebb sorszámú item (terv 4. pont).
A v1 eredményeitől független, nem húzunk véletlent. Csak a fő szöveg, sorrend = a CELLS sorrendje.
Kimenet: run_order_think_probe.jsonl (a run.py sorformátuma) és manifest.json (a bemenetek lenyomata).
Ha a célmappa létezik, leáll. A régi order_v1 mappát nem érinti.
Terv: docs/PILOT_01_think_probe_plan_v1.md, 4. és 8. pont.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ITEMS = HERE.parent / "items" / "v2"
OUT = HERE.parent / "runs" / "order_think_probe_v1"

# cella → szűrő (irány, típus, nehézség vagy a bábu helyzete). A sorrend a terv táblázatáé.
CELLS = [
    ("A-S 180°", lambda it, fb: it["direction"] == "A" and it["type"] == "S" and fb == 180),
    ("A-S 0°",   lambda it, fb: it["direction"] == "A" and it["type"] == "S" and fb == 0),
    ("A-P easy", lambda it, fb: it["direction"] == "A" and it["type"] == "P" and it["difficulty"] == "easy"),
    ("A-P hard", lambda it, fb: it["direction"] == "A" and it["type"] == "P" and it["difficulty"] == "hard"),
    ("A-K",      lambda it, fb: it["direction"] == "A" and it["type"] == "K"),
    ("B-S easy", lambda it, fb: it["direction"] == "B" and it["type"] == "S" and it["difficulty"] == "easy"),
    ("B-S hard", lambda it, fb: it["direction"] == "B" and it["type"] == "S" and it["difficulty"] == "hard"),
    ("B-P easy", lambda it, fb: it["direction"] == "B" and it["type"] == "P" and it["difficulty"] == "easy"),
    ("B-P hard", lambda it, fb: it["direction"] == "B" and it["type"] == "P" and it["difficulty"] == "hard"),
    ("B-K",      lambda it, fb: it["direction"] == "B" and it["type"] == "K"),
]
# a terv 4. pontjában leírt lista; ha a szabály mást adna, leáll (a terv és a kód nem térhet el)
EXPECTED = ["A01-S", "A08-S", "A01-P", "A03-P", "A01-K", "B01-S", "B02-S", "B01-P", "B02-P", "B01-K"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def main():
    if OUT.exists():
        sys.exit(f"Leállás: {OUT} már létezik, nem írok felül.")
    items = sorted(read_jsonl(ITEMS / "items.jsonl"), key=lambda it: it["item_id"])
    figure_base = {s["scene_id"]: s.get("figure_base") for s in read_jsonl(ITEMS / "scenes.jsonl")}

    chosen = []
    for cell, keep in CELLS:
        match = [it for it in items if keep(it, figure_base[it["scene_id"]])]
        chosen.append((cell, match[0]))                     # a lista item_id szerint rendezett → a legkisebb
    ids = [it["item_id"] for _, it in chosen]
    if ids != EXPECTED:
        sys.exit(f"Leállás: a szabály mást ad, mint a terv.\n  kód:  {ids}\n  terv: {EXPECTED}")

    rows = [{"position": i, "item_id": it["item_id"], "variant": "main",
             "type": f"{it['direction']}-{it['type']}", "cell": cell}
            for i, (cell, it) in enumerate(chosen, start=1)]
    OUT.mkdir(parents=True)
    (OUT / "run_order_think_probe.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    manifest = {"rule": "cellánként a legkisebb item_id (terv 4. pont)", "cells": [c for c, _ in CELLS],
                "inputs": {"items.jsonl": sha256(ITEMS / "items.jsonl"), "scenes.jsonl": sha256(ITEMS / "scenes.jsonl")},
                "plan": "docs/PILOT_01_think_probe_plan_v1.md, 4. pont"}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {OUT} ({len(rows)} egység)")
    for r in rows:
        print(f"  {r['position']:>2}  {r['item_id']:<7} {r['cell']}")


if __name__ == "__main__":
    main()
