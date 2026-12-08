"""Különbségtesztek a dolgozat statisztikai köréhez (konzulensi kommentek #45, #80, #91, #92; 2026-12-08).
Csak a meglévő pontozott hívástáblákat (és a gondolkodási próba nyers futását) olvassa; modellt nem futtat.
Kimenet: ../analysis/stats_v3/ (differences.csv, differences.md, manifest.json); ha a mappa létezik, leáll.

Módszer: a két pontosság különbségére (első − második) 95%-os percentilis-intervallum és kétoldali bootstrap-p,
ugyanazzal a jelenet × ismétlés húzással, mint a score_v3.boot_ci (BOOT_N, BOOT_SEED a score.py-ból).
- párosított: a jeleneteket közösen húzom (a két kar ugyanazon jeleneteiről), az ismétléseket karonként külön;
- független: a két kar jeleneteit egymástól függetlenül húzom.
Pontbecslés: az itemenkénti p_i átlaga karonként (mint a stat()). p = 2 · min(P*(d ≤ 0), P*(d ≥ 0)), legfeljebb 1;
a felbontás 1/BOOT_N. Holm-korrekció családonként: V1–V4 (5 összevetés), csapdakör-bevezető (4 kérdéstípus),
öt modell (3 összevetés). A gondolkodási próba és a jeleneten belüli elemzés egyedi összevetés.
"""
import csv, hashlib, json, random, sys
from collections import defaultdict
from pathlib import Path
from score import BOOT_N, BOOT_SEED, ITEMS, QUESTIONS, parse, read_jsonl

A = Path(__file__).resolve().parent.parent / "analysis"
S = A / "score_v3"
RUNS = Path(__file__).resolve().parent.parent / "runs"
OUT = A / "stats_v3"
if OUT.exists():
    sys.exit(f"Leállás: a kimeneti mappa már létezik: {OUT}")
GLIMMER = "muse-glimmer:30b low"


def load_calls(path, model=None, variant="main"):
    """item_id → {'group', 'type', 'reps': [0/1 ismétlésenként], és a többi oszlop}."""
    items = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if (model and r["model"] != model) or r["variant"] != variant:
            continue
        it = items.setdefault((r["model"], r["item_id"]), {**r, "reps": {}})
        it["reps"][int(r["rep"])] = int(r["correct"])
    for it in items.values():
        it["reps"] = [it["reps"][k] for k in sorted(it["reps"])]
    return list(items.values())


def item_meta(path):
    return {(r["model"], r["item_id"]): r for r in csv.DictReader(open(path, encoding="utf-8"))}


def arm(rows):
    """Egy kar: jelenet → ismétlésoszlopok összege és itemszám; egyenlő R kell."""
    rs = {len(r["reps"]) for r in rows}
    if len(rs) != 1:
        raise ValueError(f"eltérő ismétlésszám egy karon belül: {rs}")
    R = rs.pop()
    col, size = defaultdict(lambda: [0] * R), defaultdict(int)
    for r in rows:
        for k, v in enumerate(r["reps"]):
            col[r["group"]][k] += v
        size[r["group"]] += 1
    acc = sum(sum(r["reps"]) / R for r in rows) / len(rows)
    return {"col": dict(col), "size": dict(size), "R": R, "acc": acc, "n": len(rows), "scenes": len(col)}


def draw_mean(a, groups, rng):
    w = [0] * a["R"]
    for k in rng.choices(range(a["R"]), k=a["R"]):
        w[k] += 1
    tot = n = 0
    for g in groups:
        tot += sum(x * y for x, y in zip(w, a["col"][g])); n += a["size"][g]
    return tot / (n * a["R"])


def diff_test(rows1, rows2, paired):
    a, b = arm(rows1), arm(rows2)
    rng = random.Random(BOOT_SEED)
    if paired:
        common = sorted(set(a["col"]) & set(b["col"]))
        if set(a["col"]) != set(b["col"]):
            raise ValueError("párosított teszt: a két kar jelenetei eltérnek")
    ds = []
    for _ in range(BOOT_N):
        if paired:
            g = rng.choices(common, k=len(common)); ga = gb = g
        else:
            ga = rng.choices(sorted(a["col"]), k=len(a["col"])); gb = rng.choices(sorted(b["col"]), k=len(b["col"]))
        ds.append(draw_mean(a, ga, rng) - draw_mean(b, gb, rng))
    ds.sort()
    le = sum(d <= 0 for d in ds) / BOOT_N; ge = sum(d >= 0 for d in ds) / BOOT_N
    return {"p1": a["acc"], "n1": a["n"], "s1": a["scenes"], "p2": b["acc"], "n2": b["n"], "s2": b["scenes"],
            "diff": a["acc"] - b["acc"], "lo": ds[int(0.025 * BOOT_N)], "hi": ds[int(0.975 * BOOT_N) - 1],
            "p": min(1.0, 2 * min(le, ge)), "paired": "párosított" if paired else "független"}


def holm(rows):
    order = sorted(range(len(rows)), key=lambda i: rows[i]["p"])
    m, run = len(rows), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * rows[i]["p"]))
        rows[i]["p_holm"] = run
    return rows


def pick(rows, meta, typ, **kw):
    out = []
    for r in rows:
        if r["type"] != typ:
            continue
        m = meta[(r["model"], r["item_id"])]
        if all(str(m.get(k)) == str(v) for k, v in kw.items()):
            out.append(r)
    return out


results = []
def add(family, key, claim, r):
    results.append({"family": family, "key": key, "claim": claim, **r})

# ---- V1–V4 (#45) – a végső mérés fő szövege
main = load_calls(S / "main_v3/calls.csv", GLIMMER); mm = item_meta(S / "main_v3/items.csv")
bm = load_calls(S / "b_main_v3/calls.csv", GLIMMER); bmm = item_meta(S / "b_main_v3/items.csv")
bpc = load_calls(S / "b_pc_v3/calls.csv", GLIMMER)
fam = []
for key, claim, r1, r2, paired in (
    ("V1", "A-K < A-P", pick(main, mm, "A-K"), pick(main, mm, "A-P"), True),
    ("V2", "A-S, bábu 180° < 0°", pick(main, mm, "A-S", figure_base=180), pick(main, mm, "A-S", figure_base=0), False),
    ("V3a", "A-P nehéz < könnyű", pick(main, mm, "A-P", difficulty="hard"), pick(main, mm, "A-P", difficulty="easy"), False),
    ("V3b", "B-P nehéz < könnyű", pick(bm, bmm, "B-P", difficulty="hard"), pick(bm, bmm, "B-P", difficulty="easy"), False),
    ("V4", "B-S < B-PC-2", pick(bm, bmm, "B-S"), [r for r in bpc if r["type"] == "B-PC-2"], True)):
    fam.append({"family": "V1–V4", "key": key, "claim": claim, **diff_test(r1, r2, paired)})
results += holm(fam)

# ---- csapdakör bevezetője (#80): a torony felé néző jelenetek, csapda − fő, ugyanazokon a jeleneteken
trap = load_calls(S / "trap_v3/calls.csv", GLIMMER)
fam = []
for typ in ("A-S", "A-P", "A-K", "A-P-o"):
    t = [r for r in trap if r["type"] == f"{typ}-trap" and not r["group"].endswith("-t")]
    sc = {r["group"] for r in t}
    m = [r for r in main if r["type"] == typ and r["group"] in sc]
    fam.append({"family": "csapda-bevezető", "key": typ, "claim": "csapda − fő (torony felé néző bábu)", **diff_test(t, m, True)})
results += holm(fam)

# ---- jeleneten belül (5.5): A-S-csapda, ahol az A-PC-irány helyes vs hibás (p_i > 0,5)
tm = item_meta(S / "trap_v3/items.csv")
pc_ok = {}
for r in trap:
    if r["type"] == "A-PC-facing":
        pc_ok[r["group"]] = sum(r["reps"]) / len(r["reps"]) > 0.5
for typ in ("A-S-trap", "A-K-trap"):
    rs = [r for r in trap if r["type"] == typ and r["group"] in pc_ok]
    add("jeleneten belül", typ, "irány helyes − irány hibás", diff_test([r for r in rs if pc_ok[r["group"]]],
                                                                   [r for r in rs if not pc_ok[r["group"]]], False))
for r in results[-2:]:
    r["p_holm"] = r["p"]

# ---- gondolkodási próba (#91): Qwen think-low (R=3) vs a v1 fő futás (gondolkodás nélkül) ugyanazon itemeken
items = {it["item_id"]: it for it in read_jsonl(ITEMS / "items.jsonl")}
questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
def raw_rows(path, ids=None):
    by = defaultdict(dict)
    for r in read_jsonl(path):
        if r.get("variant") != "main" or (ids is not None and r["item_id"] not in ids):
            continue
        it = items[r["item_id"]]
        ans = parse(r["response"] if r.get("error") is None else None, questions[it["question"]]["options"])[0]
        by[r["item_id"]][r["rep"]] = int(ans == it["answer"])
    return [{"item_id": k, "group": items[k]["group"], "type": items[k]["type"], "reps": [v[x] for x in sorted(v)]}
            for k, v in by.items()]
probe = raw_rows(RUNS / "think_probe/qwen3.8_27b__think-low.jsonl")
ids = {r["item_id"] for r in probe}
v1 = raw_rows(RUNS / "main/qwen3.8_27b.jsonl", ids)
add("gondolkodási próba", "Qwen", "gondolkodással (low) − nélküle, ugyanazok az itemek", diff_test(probe, v1, True))
results[-1]["p_holm"] = results[-1]["p"]

# ---- öt modell (#92): muse-glimmer (kevés gondolkodás) − gondolkodás nélküli modellek, a pilot közös itemein
g = load_calls(S / "main_r2/calls.csv", GLIMMER)
v2 = load_calls(A / "score_v2/main/calls.csv")
TYPES = ("A-S", "A-P", "A-K", "B-S", "B-P", "B-K")
fam = []
for other in ("qwen3.8:27b", "ornith-1.5:9b", "minicpm-v4.5:8b"):
    o = [r for r in v2 if r["model"] == other and r["type"] in TYPES]
    oid = {r["item_id"] for r in o}
    gg = [r for r in g if r["type"] in TYPES and r["item_id"] in oid]
    gid = {r["item_id"] for r in gg}
    o = [r for r in o if r["item_id"] in gid]
    fam.append({"family": "öt modell", "key": other, "claim": "muse-glimmer − modell, hat fő típus összevonva", **diff_test(gg, o, True)})
results += holm(fam)

OUT.mkdir(parents=True)
cols = ["family", "key", "claim", "paired", "p1", "n1", "s1", "p2", "n2", "s2", "diff", "lo", "hi", "p", "p_holm"]
with open(OUT / "differences.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for r in results:
        w.writerow({k: (round(r[k], 4) if isinstance(r[k], float) else r[k]) for k in cols})
fmt = lambda p: "< 0,0001" if p < 1 / BOOT_N else f"{p:.4f}".replace(".", ",")
lines = ["# Különbségtesztek (stats_v3)", "", f"Bootstrap: {BOOT_N} kör, seed {BOOT_SEED}; jelenet × ismétlés húzás. "
         "Különbség = első − második. p: kétoldali bootstrap-p; p_Holm: családonként.", ""]
fam_now = None
for r in results:
    if r["family"] != fam_now:
        fam_now = r["family"]
        lines += ["", f"## {fam_now}", "", "| kulcs | állítás | párosítás | első (n item / jelenet) | második | különbség (95% CI) | p | p_Holm |",
                  "|---|---|---|---|---|---|---|---|"]
    lines.append(f"| {r['key']} | {r['claim']} | {r['paired']} | {r['p1']:.3f} ({r['n1']}/{r['s1']}) | {r['p2']:.3f} ({r['n2']}/{r['s2']}) | "
                 f"{r['diff']:+.3f} ({r['lo']:+.3f} – {r['hi']:+.3f}) | {fmt(r['p'])} | {fmt(r['p_holm'])} |")
(OUT / "differences.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
src = [S / p for p in ("main_v3/calls.csv", "b_main_v3/calls.csv", "b_pc_v3/calls.csv", "trap_v3/calls.csv", "main_r2/calls.csv")] + \
      [A / "score_v2/main/calls.csv", RUNS / "think_probe/qwen3.8_27b__think-low.jsonl", RUNS / "main/qwen3.8_27b.jsonl"]
(OUT / "manifest.json").write_text(json.dumps({"script": "pipeline/stats_v3.py", "boot_n": BOOT_N, "boot_seed": BOOT_SEED,
    "inputs": {str(p.relative_to(A.parent)): hashlib.sha256(p.read_bytes()).hexdigest() for p in src}}, indent=1, ensure_ascii=False), encoding="utf-8")
print("\n".join(lines))
