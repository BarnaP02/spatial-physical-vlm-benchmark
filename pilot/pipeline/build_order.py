"""PILOT_01 – 4.3 lépés: a promptérzékenységi itemek kiválasztása és a futtatási sorrendek.

Futtatás (a pipeline/ mappából):
    python build_order.py              → pilot/runs/order_v1/
    python build_order.py <mappa>      → a megadott mappába (pl. próbához a scratchpadbe)

Bemenet: pilot/items/v2/ (items.jsonl, scenes.jsonl) és pipeline/questions_v2.json.
Kimenet:
    ps_items.json          – a 20 promptérzékenységi item (4.2, PS1–PS2)
    run_order_pc.jsonl     – a PC-szakasz sorrendje: 130 PC-item (RO1)
    run_order.jsonl        – a fő futás sorrendje: 240 nem-PC item + 20 alt változat = 260 egység
    run_order_probe.jsonl  – a próba sorrendje (EP2): a PC-sorrend első 10 + a fő sorrend első 10 egysége
    manifest.json          – seedek, darabszámok, a bemenetek lenyomata
Egy sor: position, item_id, variant (main/alt), type. Minden más az items.jsonl-ből és a
questions_v2.json-ból jön. Ha a célmappa létezik, leáll. Bájtra reprodukálható.
Terv: docs/PILOT_01_impl_plan_v1.md, 4.2 (PS1–PS5), 4.3 (RO1–RO7), 4.5 (EP2).
"""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

PS_SEED = 1                     # PS2: a 20 item kiválasztása
ORDER_SEED = 1                  # RO4: a sorrend a cellákon belül; külön a PS_SEED-től
HERE = Path(__file__).parent
ITEMS = HERE.parent / "items" / "v2"
QUESTIONS = HERE / "questions_v2.json"
DEFAULT_OUT = HERE.parent / "runs" / "order_v1"

# rögzített típussorrend: a holtversenyt ez dönti el (RO2)
PC_TYPES = ["A-PC-cube", "A-PC-figure", "B-PC-2", "B-PC-1"]
MAIN_TYPES = ["A-S", "A-P", "A-P-o", "A-K", "B-S", "B-P", "B-K"]
PS_TYPES = ["A-S", "A-P", "A-K", "B-S", "B-P", "B-K"]          # PS1: csak a hat fő típusnak van alt szövege
WITH_FIGURE = {"A-S", "A-K", "A-PC-figure"}                      # RO3: itt a bábu helyzete is réteg
PROBE_SIZE = 10                                                  # EP2: 10 + 10 egység


# ------------------------------------------------------------------ segédfüggvények
def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def type_of(it):
    """A típus az irány előtaggal, pl. "A-S", "B-PC-2"."""
    return f"{it['direction']}-{it['type']}"


def rotation_of(it):
    """A B-S forgatásiránya a kérdéskulcsból (pl. B-S-cw → cw)."""
    return it["question"].rsplit("-", 1)[1]


def interleave(groups):
    """RO2: arányos váltakozás. A g-edik csoport j-edik eleme a (j + 0,5) / n kulcsot kapja,
    a rendezés a kulcs, holtversenynél a csoport sorszáma szerint. Így bármely ponton
    minden csoport közel ugyanakkora hányada van már a listában."""
    keyed = [((j + 0.5) / len(g), gi, x) for gi, g in enumerate(groups) for j, x in enumerate(g)]
    return [x for _, _, x in sorted(keyed, key=lambda k: (k[0], k[1]))]


def cell_of(it, figure_base):
    """RO3: a réteg (cella) egy típuson belül: nehézség × helyes válasz, egyes típusoknál + bábu."""
    cell = (str(it["difficulty"]), it["answer"])
    if type_of(it) in WITH_FIGURE:
        cell += (figure_base[it["scene_id"]],)
    return cell


# ------------------------------------------------------------------ 4.2: a 20 promptérzékenységi item
def select_ps(items, figure_base, rng):
    """PS1–PS2: irányonként S 4, P 4, K 2. Visszaadja a kiválasztott itemeket típusonként."""
    by_type = {}
    for it in items:
        by_type.setdefault(type_of(it), []).append(it)

    def pick(candidates, **want):
        pool = [it for it in candidates if all(it[k] == v for k, v in want.items())]
        if not pool:
            raise RuntimeError(f"nincs jelölt: {want}")
        return rng.choice(pool)

    at_180 = lambda its: [it for it in its if figure_base[it["scene_id"]] == 180]   # noqa: E731
    chosen = {}
    for t in ("A-S", "A-P", "B-P"):                       # 4 item: nehézség 2/2 × helyes válasz 2/2
        cand = at_180(by_type[t]) if t == "A-S" else by_type[t]
        options = cand[0]["options"]
        chosen[t] = [pick(cand, difficulty=d, answer=a) for d in ("easy", "hard") for a in options]
    # B-S: nehézség, válasz és forgatás is 2/2 → minden (nehézség, válasz) cellában más a forgatás
    cand = by_type["B-S"]
    chosen["B-S"] = []
    for di, d in enumerate(("easy", "hard")):
        for ai, a in enumerate(cand[0]["options"]):
            rot = "cw" if (di + ai) % 2 == 0 else "ccw"
            chosen["B-S"].append(pick([it for it in cand if rotation_of(it) == rot], difficulty=d, answer=a))
    for t in ("A-K", "B-K"):                               # 2 item: 1 könnyű + 1 nehéz, eltérő válasszal
        cand = at_180(by_type[t]) if t == "A-K" else by_type[t]
        easy = pick(cand, difficulty="easy")
        other = [o for o in cand[0]["options"] if o != easy["answer"]][0]
        chosen[t] = [easy, pick(cand, difficulty="hard", answer=other)]
    return chosen


# ------------------------------------------------------------------ 4.3: a sorrendek
def ordered_type(its, figure_base, rng):
    """RO3: egy típus egységei rétegzett sorrendben: cellán belül véletlen, a cellák arányosan váltakoznak."""
    cells = {}
    for it in its:
        cells.setdefault(cell_of(it, figure_base), []).append(it)
    groups = []
    for key in sorted(cells):                              # a cellák rögzített (rendezett) sorrendben
        g = list(cells[key])
        rng.shuffle(g)
        groups.append(g)
    return interleave(groups)


def build_sequence(type_units, figure_base, rng):
    """A típusok (rögzített sorrendben) rétegzett listái, majd ezek arányos váltakozása (RO2)."""
    groups = [[(t, variant, it) for it in ordered_type(its, figure_base, rng)]
              for t, variant, its in type_units]
    return [{"position": i, "item_id": it["item_id"], "variant": variant, "type": t}
            for i, (t, variant, it) in enumerate(interleave(groups), start=1)]


def check(items, pc_order, main_order, ps, questions):
    """Kiírás előtti ellenőrzések (RO7); a hibák listáját adja (üres = rendben)."""
    errors = []
    main_units = [(u["item_id"], u["variant"]) for u in pc_order + main_order]
    if len(set(main_units)) != len(main_units):
        errors.append("ismétlődő egység")
    in_main = Counter(u["item_id"] for u in pc_order + main_order if u["variant"] == "main")
    if set(in_main) != {it["item_id"] for it in items} or set(in_main.values()) != {1}:
        errors.append("nem minden item szerepel pontosan egyszer a fő szöveggel")
    if len(pc_order) != 130 or len(main_order) != 260:
        errors.append(f"darabszám: PC {len(pc_order)} (elvárt 130), fő {len(main_order)} (elvárt 260)")
    if any(u["type"] not in PC_TYPES for u in pc_order):
        errors.append("nem PC-item a PC-sorrendben")
    alt = [u for u in main_order if u["variant"] == "alt"]
    want = {"S": 4, "P": 4, "K": 2}
    for d in "AB":
        got = Counter(u["type"].split("-")[1] for u in alt if u["type"][0] == d)
        if got != want:
            errors.append(f"{d}: alt típuseloszlás {dict(got)} (elvárt {want})")
    by_id = {it["item_id"]: it for it in items}
    for u in alt:
        if questions[by_id[u["item_id"]]["question"]]["alt"] is None:
            errors.append(f"{u['item_id']}: nincs alt szöveg")
    if sorted(u["item_id"] for u in alt) != sorted(it["item_id"] for its in ps.values() for it in its):
        errors.append("az alt egységek nem a kiválasztott 20 item")
    return errors


def write_jsonl(path, records):
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")

    items = read_jsonl(ITEMS / "items.jsonl")
    scenes = read_jsonl(ITEMS / "scenes.jsonl")
    figure_base = {s["scene_id"]: s.get("figure_base") for s in scenes}
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    by_type = {}
    for it in items:
        by_type.setdefault(type_of(it), []).append(it)

    ps = select_ps(items, figure_base, random.Random(PS_SEED))
    rng = random.Random(ORDER_SEED)
    pc_order = build_sequence([(t, "main", by_type[t]) for t in PC_TYPES], figure_base, rng)
    main_order = build_sequence([(t, "main", by_type[t]) for t in MAIN_TYPES]
                                + [(t, "alt", ps[t]) for t in PS_TYPES], figure_base, rng)
    probe = [{**u, "position": i, "source": src}
             for i, (src, u) in enumerate([("pc", u) for u in pc_order[:PROBE_SIZE]]
                                          + [("main", u) for u in main_order[:PROBE_SIZE]], start=1)]

    errors = check(items, pc_order, main_order, ps, questions)
    if errors:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(errors))

    out.mkdir(parents=True)
    ps_list = [{"item_id": it["item_id"], "type": t, "difficulty": it["difficulty"], "answer": it["answer"],
                "question": it["question"], "figure_base": figure_base[it["scene_id"]]}
               for t in PS_TYPES for it in ps[t]]
    (out / "ps_items.json").write_text(json.dumps(ps_list, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_jsonl(out / "run_order_pc.jsonl", pc_order)
    write_jsonl(out / "run_order.jsonl", main_order)
    write_jsonl(out / "run_order_probe.jsonl", probe)
    manifest = {
        "ps_seed": PS_SEED, "order_seed": ORDER_SEED,
        "inputs": {"items.jsonl": sha256(ITEMS / "items.jsonl"), "scenes.jsonl": sha256(ITEMS / "scenes.jsonl"),
                   "questions_v2.json": sha256(QUESTIONS)},
        "type_order": {"pc": PC_TYPES, "main": MAIN_TYPES, "ps": PS_TYPES},
        "counts": {"pc": dict(Counter(u["type"] for u in pc_order)),
                   "main": dict(Counter(f"{u['type']}/{u['variant']}" for u in main_order)),
                   "probe": len(probe)},
        "plan": "docs/PILOT_01_impl_plan_v1.md, 4.2, 4.3, 4.5",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out} (PC {len(pc_order)}, fő {len(main_order)}, próba {len(probe)})")


if __name__ == "__main__":
    main()
