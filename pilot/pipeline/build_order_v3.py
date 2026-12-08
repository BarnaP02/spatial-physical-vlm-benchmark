"""PILOT_02 – a nagy futtatás sorrendfájljai (items/v3 az A-hoz, items/v2 a B-hez).

Futtatás (a pipeline/ mappából): python3 build_order_v3.py [kimeneti mappa, alap: pilot/runs/order_v3]
Kimenet (szakaszonként egy sorrendfájl; egy sor: position, item_id, variant, type):
    run_order_pc_v3.jsonl      A PC (A-PC-cube, A-PC-figure), fő szöveg            (144)
    run_order_pc_alt_v3.jsonl  ugyanez alt szöveggel                               (144)
    run_order_main_v3.jsonl    A fő (S, P, K, P-o) + 24 alt                         (312)
    run_order_trap_v3.jsonl    csapda (S, P, K, P-o, PC-facing) + 12 alt            (132)
    run_order_b_pc_v3.jsonl    B PC (B-PC-2, B-PC-1), fő szöveg                     (50)
    run_order_b_pc_alt_v3.jsonl B-PC-2 alt                                          (40)
    run_order_b_main_v3.jsonl  B fő (S, P, K) + a PILOT_01 10 B alt-iteme           (110)
    alt_items_v3.json, manifest.json
A sorrend a build_order.py arányos rotációja (RO2–RO3): típusok és rétegek (nehézség × helyes válasz,
ahol számít: bábuhely, bábuirány) váltakozva. Ha a mappa létezik, leáll. Bájtra reprodukálható.
Terv: run_log 2026-11-22 (alt terjedelem (a); szakaszok és R).
"""
import hashlib
import json
import random
import sys
from pathlib import Path

from build_order import build_sequence, interleave, read_jsonl

ALT_SEED = 3
ORDER_SEED = 3
HERE = Path(__file__).parent
PILOT = HERE.parent
A_ITEMS, A_QUESTIONS = PILOT / "items" / "v3", HERE / "questions_v3.json"
B_ITEMS, B_QUESTIONS = PILOT / "items" / "v2", HERE / "questions_v2.json"
PS_V1 = PILOT / "runs" / "order_v1" / "ps_items.json"          # a PILOT_01 promptérzékenységi itemjei
DEFAULT_OUT = PILOT / "runs" / "order_v3"

A_PC = ["A-PC-cube", "A-PC-figure"]
A_MAIN = ["A-S", "A-P", "A-P-o", "A-K"]
A_TRAP = ["A-S-trap", "A-P-trap", "A-P-o-trap", "A-K-trap", "A-PC-facing"]
B_PC = ["B-PC-2", "B-PC-1"]
B_MAIN = ["B-S", "B-P", "B-K"]
ALT_A_PER_LEVEL = {"A-S": 3, "A-P": 3, "A-K": 2}                # 3 szint × 8 = 24 (hallgató, 2026-11-22)
ALT_TRAP = {"A-S-trap": 6, "A-K-trap": 6}                       # 12


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def type_of(it):
    return f"{it['direction']}-{it['type']}"


def facing_of(it):
    return "away" if it["scene_id"].endswith("-t") else "toward"


def a_cell(it, figure_base):
    """Réteg az A itemekhez: nehézség × helyes válasz × bábuhely (× bábuirány a csapdakörben)."""
    cell = (it["difficulty"], it["answer"], figure_base[it["scene_id"]])
    return cell + (facing_of(it),) if it["variant"] == "trap" else cell


def pick_cycling(pool, n, cell, keys, rng, start=0):
    """n item a poolból: a megadott rétegsorrendben (keys) körbejárva, a start-tól folytatva, rétegen belül
    véletlenül; üres réteget átugrik. Visszatérés: (itemek, a következő start). A start a hívások között
    továbbvihető, így a rétegek a teljes kiválasztásban is egyenletesen fogynak (nincs ismétlés)."""
    cells = {k: [] for k in keys}
    for it in sorted(pool, key=lambda x: x["item_id"]):
        cells.setdefault(cell(it), []).append(it)
    for k in keys:
        rng.shuffle(cells[k])
    out, i, guard = [], start, 0
    while len(out) < n:
        g = cells[keys[i % len(keys)]]
        if g:
            out.append(g.pop())
        i += 1
        guard += 1
        if guard > 10 * n * len(keys):
            raise RuntimeError("nincs elég jelölt")
    return out, i


A_KEYS = [("left", 0), ("right", 180), ("right", 0), ("left", 180)]           # (válasz, bábuhely)
TRAP_KEYS = [("away", "left"), ("toward", "right"), ("away", "right"), ("toward", "left")]   # (irány, válasz)


def select_alt_a(items, figure_base, rng):
    """24 A fő alt-item: szintenként S 3, P 3, K 2; a (válasz, bábuhely) rétegeken a teljes kiválasztásban
    körbejárva (24 = 4 × 6, így mindkét válasz és mindkét bábuhely 12–12)."""
    out, i = [], 0
    for level in ("easy", "hard", "l3"):
        for t, n in ALT_A_PER_LEVEL.items():
            pool = [it for it in items if it["variant"] == "main" and type_of(it) == t and it["difficulty"] == level]
            got, i = pick_cycling(pool, n, lambda it: (it["answer"], figure_base[it["scene_id"]]), A_KEYS, rng, i)
            out += got
    return out


def select_alt_trap(items, rng):
    """12 csapda alt-item: S-trap 6, K-trap 6; típusonként a bábu iránya 3–3 és a válasz 3–3."""
    out, i = [], 0
    for t, n in ALT_TRAP.items():
        pool = [it for it in items if it["variant"] == "trap" and type_of(it) == t]
        got, i = pick_cycling(pool, n, lambda it: (facing_of(it), it["answer"]), TRAP_KEYS, rng, i)
        out += got
    return out


def sequence(type_units, cell, rng):
    """Típusonként rétegzett lista (rétegek arányosan váltakozva, rétegen belül véletlen), majd a típusok
    arányos váltakozása (RO2–RO3, mint a build_order.py)."""
    groups = []
    for t, variant, its in type_units:
        cells = {}
        for it in sorted(its, key=lambda x: x["item_id"]):
            cells.setdefault(cell(it), []).append(it)
        layered = []
        for key in sorted(cells):
            g = list(cells[key])
            rng.shuffle(g)
            layered.append(g)
        groups.append([(t, variant, it) for it in interleave(layered)])
    return [{"position": i, "item_id": it["item_id"], "variant": variant, "type": t}
            for i, (t, variant, it) in enumerate(interleave(groups), start=1)]


def build_all():
    """Az összes sorrend és az alt-listák. Visszatérés: (orders dict, alt dict)."""
    a_items = read_jsonl(A_ITEMS / "items.jsonl")
    fb = {s["scene_id"]: s["figure_base"] for s in read_jsonl(A_ITEMS / "scenes.jsonl")}
    b_items = [it for it in read_jsonl(B_ITEMS / "items.jsonl") if it["direction"] == "B"]
    rng_alt, rng = random.Random(ALT_SEED), random.Random(ORDER_SEED)
    alt_a, alt_trap = select_alt_a(a_items, fb, rng_alt), select_alt_trap(a_items, rng_alt)
    ps = json.loads(PS_V1.read_text(encoding="utf-8"))
    alt_b_ids = [p["item_id"] for p in ps if p["item_id"].startswith("B")]
    b_by_id = {it["item_id"]: it for it in b_items}
    alt_b = [b_by_id[i] for i in alt_b_ids]

    def of(items, types, variant):
        return [(t, variant, [it for it in items if type_of(it) == t]) for t in types]

    cell_a = lambda it: a_cell(it, fb)                                  # noqa: E731
    cell_b = lambda it: (str(it["difficulty"]), it["answer"])          # noqa: E731
    a_main = [it for it in a_items if it["variant"] == "main"]
    a_trap = [it for it in a_items if it["variant"] == "trap"]
    orders = {
        "pc_v3": sequence(of(a_main, A_PC, "main"), cell_a, rng),
        "pc_alt_v3": sequence(of(a_main, A_PC, "alt"), cell_a, rng),
        "main_v3": sequence(of(a_main, A_MAIN, "main") + of(alt_a, ["A-S", "A-P", "A-K"], "alt"), cell_a, rng),
        "trap_v3": sequence(of(a_trap, A_TRAP, "main") + of(alt_trap, list(ALT_TRAP), "alt"), cell_a, rng),
        "b_pc_v3": sequence(of(b_items, B_PC, "main"), cell_b, rng),
        "b_pc_alt_v3": sequence(of(b_items, ["B-PC-2"], "alt"), cell_b, rng),
        "b_main_v3": sequence(of(b_items, B_MAIN, "main") + of(alt_b, B_MAIN, "alt"), cell_b, rng),
    }
    alt = {"A": [it["item_id"] for it in alt_a], "trap": [it["item_id"] for it in alt_trap], "B": alt_b_ids}
    return orders, alt


EXPECTED = {"pc_v3": 144, "pc_alt_v3": 144, "main_v3": 312, "trap_v3": 132,
            "b_pc_v3": 50, "b_pc_alt_v3": 40, "b_main_v3": 110}


def check(orders, alt):
    """Darabszámok; egyedi (item_id, variant) szakaszonként; az alt csak alt szöveggel rendelkező kérdésre;
    a pozíciók 1..n; az alt-listák mérete (24, 12, 10)."""
    errors = []
    qa = json.loads(A_QUESTIONS.read_text(encoding="utf-8"))["questions"]
    qb = json.loads(B_QUESTIONS.read_text(encoding="utf-8"))["questions"]
    items = {it["item_id"]: it for it in read_jsonl(A_ITEMS / "items.jsonl") + read_jsonl(B_ITEMS / "items.jsonl")}
    for name, rows in orders.items():
        if len(rows) != EXPECTED[name]:
            errors.append(f"{name}: {len(rows)} egység, {EXPECTED[name]} kellene")
        if len({(r["item_id"], r["variant"]) for r in rows}) != len(rows):
            errors.append(f"{name}: ismétlődő egység")
        if [r["position"] for r in rows] != list(range(1, len(rows) + 1)):
            errors.append(f"{name}: a pozíciók nem 1..n")
        q = qb if name.startswith("b_") else qa
        for r in rows:
            if r["variant"] == "alt" and not q[items[r["item_id"]]["question"]]["alt"]:
                errors.append(f"{name}: {r['item_id']} alt szöveg nélkül")
    if (len(alt["A"]), len(alt["trap"]), len(alt["B"])) != (24, 12, 10):
        errors.append(f"alt-listák mérete: {len(alt['A'])}, {len(alt['trap'])}, {len(alt['B'])}")
    return errors


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    orders, alt = build_all()
    errors = check(orders, alt)
    if errors:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(errors[:20]))
    out.mkdir(parents=True)
    for name, rows in orders.items():
        with open(out / f"run_order_{name}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (out / "alt_items_v3.json").write_text(json.dumps(alt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    manifest = {"alt_seed": ALT_SEED, "order_seed": ORDER_SEED, "script_sha256": sha256(__file__),
                "inputs": {"a_items": sha256(A_ITEMS / "items.jsonl"), "b_items": sha256(B_ITEMS / "items.jsonl"),
                           "a_questions": sha256(A_QUESTIONS), "b_questions": sha256(B_QUESTIONS),
                           "ps_v1": sha256(PS_V1)},
                "counts": {n: len(r) for n, r in orders.items()},
                "files": {f"run_order_{n}.jsonl": sha256(out / f"run_order_{n}.jsonl") for n in orders}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out} ({sum(len(r) for r in orders.values())} egység)")


if __name__ == "__main__":
    main()
