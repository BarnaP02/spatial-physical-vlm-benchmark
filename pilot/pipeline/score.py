"""PILOT_01 – 5. lépés: pontozás egy szakaszra (pc / pc_v2 / pc_alt / main), minden modellre.
PILOT_02: a második kör szakaszai is (pc_r2 / pc_alt_r2 / main_r2), terv: docs/PILOT_02_score_plan_v1.md (N1–N10).

Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával):
    python score.py pc_v2     → pilot/analysis/score_v2/pc_v2/
    python score.py main      → pilot/analysis/score_v2/main/
    python score.py main_r2   → pilot/analysis/score_v3/main_r2/     (N1)
    python score.py main --out <mappa>   → máshová ír (a tesztekhez, N1)
Második kör (N2–N4): a modellt a név és a think-szint együtt azonosítja; az időtúllépés (T-a) és a
levágás (D3) rossz válasz, külön állapottal; szeletes fájlnál leáll (a szeletelés be van fagyasztva).
A régi szakaszok kimenete változatlan: ott a levágott sort is az első sora alapján pontozzuk, mint a v1-ben.
A score v1 (jelenetenkénti bootstrap, kimenet: analysis/score_pc_v1/) a dokumentált első változat;
a v2-ben a bootstrap kétirányú: jelenetek × ismétlések (PREREG-eltérés E2).

Bemenet: pilot/runs/<szakasz>/<modell>.jsonl és .meta.json (csak olvassa), items v2, questions_v2.json.
Kimenet (SC3–SC4, SC6):
    calls.csv     – hívásonként egy sor: kinyert válasz, helyes-e, kinyerés állapota, magyarázat
    items.csv     – modell × item × változat: p_i
    summary.csv   – modell × típus × változat: pontosság, k, 95% bootstrap-intervallum, nem értelmezhető, válaszeloszlás
    pc_gate.md    – csak a PC-szakaszoknál: a percepciós kapu modellenként és irányonként (2. kör: jelölés, N7)
    band.md       – csak a main_r2-nél: sávjelzés irányonként, nehézségenként és összevontan (N8)
    manifest.json – a bemenetek, a PREREG és a szkript lenyomata
Ha a kimeneti mappa létezik, leáll. Bájtra reprodukálható (nincs időbélyeg, a bootstrap seedje rögzített).
Szabályok: PREREG_v1.md 6–7. pont (PR6, J1–J4); terv: impl_plan, 5. lépés (SC1–SC6).
"""
import argparse
import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from run import ITEMS, OUT_DIRS, PILOT, QUESTIONS, read_jsonl, reps_for, units

PREREG = PILOT / "PREREG_v1.md"
ANALYSIS = PILOT / "analysis" / "score_v2"
ANALYSIS_V3 = PILOT / "analysis" / "score_v3"                   # N1: a második kör kimenete
OLD_PHASES = ("pc", "pc_v2", "pc_alt", "main")
R2_PHASES = ("pc_r2", "pc_alt_r2", "main_r2")                    # N2 (a calib_r2 kimarad)
PC_PHASES = ("pc", "pc_v2", "pc_alt", "pc_r2", "pc_alt_r2")
BOOT_N = 10_000                     # J3
BOOT_SEED = 1                       # J3
MARKDOWN = str.maketrans("", "", "*_#`")
PUNCT = ".,;:!?\"'()[]"
# PC-kapu (PREREG 6. pont): (típus, részhalmaz) → küszöb; a részhalmaz a helyes válasz szerinti szűrés
GATE = {"A": [("A-PC-cube", None, 0.90), ("A-PC-figure", None, 0.90), ("A-PC-figure", "away", 0.80)],
        "B": [("B-PC-2", None, 0.90)]}
INFO_ONLY = ["B-PC-1"]              # tájékoztató, a kapuban nem szerepel
# N8 (D6): sávjelzés irányonként a S és a P típus k-jából, a fő szöveggel
BAND_TYPES = {"A": ("A-S", "A-P"), "B": ("B-S", "B-P")}
BAND_LOW, BAND_HIGH = 0.30, 0.85    # véletlen közelében: k_S vagy k_P < 0,30; plafonon: min(k_S, k_P) > 0,85
META_MATCH = ("order_sha256", "items_sha256", "questions_sha256", "images_sha256", "system", "format")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ SC2: kinyerés (PR6)
def parse(response, options):
    """A válasz első sorából: (kinyert opció vagy None, állapot, magyarázat, sorok száma)."""
    if response is None:
        return None, "hiba", "", 0
    lines = [l for l in response.strip().splitlines() if l.strip()]
    if not lines:
        return None, "üres", "", 0
    explanation = ""
    for l in lines[1:]:
        clean = l.translate(MARKDOWN).strip()
        if clean.lower().startswith("explanation:"):
            explanation = clean[len("explanation:"):].strip()
            break
    first = lines[0].lower().translate(MARKDOWN).strip()
    if not first.startswith("answer:"):
        return None, "nincs answer", explanation, len(lines)
    word = first[len("answer:"):].strip().strip(PUNCT).strip()
    if word not in options:
        return None, "nem opció", explanation, len(lines)
    return word, "ok", explanation, len(lines)


def score_row(row, options, phase):
    """N4: egy kiválasztott sor → (kinyert opció vagy None, állapot, magyarázat, sorok száma).
    Sorrend: hiba → időtúllépés (T-a) → levágás (D3) → kinyerés. A régi szakaszokban csak hiba → kinyerés,
    mert ott a levágott sort is az első sora alapján pontoztuk (N1: a régi kimenet változatlan)."""
    if row["error"] is not None:
        return parse(None, options)
    answer, status, expl, n_lines = parse(row["response"], options)
    if phase in R2_PHASES:
        if row.get("timed_out"):
            return None, "időtúllépés", expl, n_lines
        if row.get("done_reason") == "length":
            return None, "levágva", expl, n_lines
    return answer, status, expl, n_lines


def model_label(meta, phase):
    """N3: a második körben a modellnév és a think-szint együtt azonosít (pl. "muse-glimmer:30b low")."""
    return f"{meta['model']} {meta['think']}" if phase in R2_PHASES else meta["model"]


# ------------------------------------------------------------------ SC5 + J1: a számító sorok kiválasztása
def select_rows(rows, expected):
    """J1: (pozíció, ismétlés) → az utolsó nem-hibás sor; ha nincs, az utolsó hibasor.
    Visszaad: kiválasztott sorok, hiányzó párok, csak-hibás párok, amelyekre még nem futott --retry-errors."""
    by_pair = defaultdict(list)
    for r in rows:
        by_pair[(r["position"], r["rep"])].append(r)
    chosen, missing, unretried = {}, [], []
    for pair in expected:
        group = by_pair.get(pair)
        if not group:
            missing.append(pair)
            continue
        ok = [r for r in group if r["error"] is None]
        chosen[pair] = ok[-1] if ok else group[-1]
        if not ok and not any(r["pass"] == "retry" for r in group):
            unretried.append(pair)
    return chosen, missing, unretried


# ------------------------------------------------------------------ J3 + E2: kétirányú bootstrap
def boot_ci(by_group):
    """95%-os percentilis intervallum a pontosságra. by_group: jelenet → itemek, egy item = helyes (0/1)
    ismétlésenként, az ismétlés sorszáma szerint. Minden körben a jeleneteket ÉS az ismétléseket is húzza
    visszatevéssel (E2): így a seedenként közös zaj is az intervallumba kerül. Minden statisztika saját,
    azonos seedű generátort kap, így az eredmény nem függ a számítás sorrendjétől."""
    groups = sorted(by_group)
    n_reps = len(by_group[groups[0]][0])
    rng = random.Random(BOOT_SEED)
    means = []
    for _ in range(BOOT_N):
        weight = [0] * n_reps                                   # hányszor került be egy ismétlés
        for r in rng.choices(range(n_reps), k=n_reps):
            weight[r] += 1
        total, n_items = 0, 0
        for g in rng.choices(groups, k=len(groups)):
            for x in by_group[g]:
                total += sum(w * v for w, v in zip(weight, x))
                n_items += 1
        means.append(total / (n_items * n_reps))
    means.sort()
    return means[int(0.025 * BOOT_N)], means[int(0.975 * BOOT_N) - 1]


def stat(item_rows):
    """item_rows: items.csv-sorok egy cellához (a "reps" mezőben a 0/1 lista) → (pontosság, k, alsó, felső, n)."""
    if len({len(r["reps"]) for r in item_rows}) != 1:
        raise ValueError("egy cellán belül eltérő ismétlésszám")
    by_group = defaultdict(list)
    for r in item_rows:
        by_group[r["group"]].append(r["reps"])
    acc = sum(r["p_i"] for r in item_rows) / len(item_rows)
    lo, hi = boot_ci(by_group)
    return acc, (acc - 0.5) / 0.5, lo, hi, len(item_rows)


FAIL_STATES = ("időtúllépés", "levágva")         # N4: a második kör külön állapotai


def fail_counts(cs):
    """N6: hívássorokból három, egymást kizáró szám: nem értelmezhető (minden más nem-ok), levágott, időtúllépéses."""
    return {"unparsable": sum(c["parse_status"] not in ("ok", *FAIL_STATES) for c in cs),
            "truncated": sum(c["parse_status"] == "levágva" for c in cs),
            "timed_out": sum(c["parse_status"] == "időtúllépés" for c in cs)}


def answer_dist(cs):
    """A kinyert válaszok eloszlása, pl. "left 0.710; right 0.290" (a régi summary.csv formátuma)."""
    dist = Counter(c["parsed"] for c in cs if c["parsed"])
    total = sum(dist.values())
    return "; ".join(f"{o} {dist[o] / total:.3f}" for o in sorted(dist)) if total else ""


def descriptive(rs):
    """N9 (struktúraterv 3.8): többségi szavazás (p_i > 0,5 → 1, p_i = 0,5 → 0,5, különben 0) és
    konzisztencia (a p_i ≤ 0,2 vagy p_i ≥ 0,8 itemek aránya), az itemek átlagaként. R = 3-nál a
    konzisztencia azt jelenti: mindhárom ismétlés ugyanaz (p_i csak 0, 1/3, 2/3 vagy 1 lehet)."""
    majority = sum(1 if r["p_i"] > 0.5 else 0.5 if r["p_i"] == 0.5 else 0 for r in rs) / len(rs)
    consistency = sum(r["p_i"] <= 0.2 or r["p_i"] >= 0.8 for r in rs) / len(rs)
    return {"majority": round(majority, 4), "consistency": round(consistency, 4)}


def summary_v1(item_rows, calls):
    """A régi szakaszok summary.csv-je: modell × típus × változat, a nehézségek összevonva (változatlan, N1)."""
    by_cell = defaultdict(list)
    for r in item_rows:
        by_cell[(r["model"], r["type"], r["variant"])].append(r)
    summary = []
    for (model, typ, variant), rs in sorted(by_cell.items()):
        acc, k, lo, hi, n = stat(rs)
        cs = [c for c in calls if c["model"] == model and c["type"] == typ and c["variant"] == variant]
        summary.append({"model": model, "type": typ, "variant": variant, "n_items": n, "n_calls": len(cs),
                        "accuracy": round(acc, 4), "k": round(k, 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4),
                        "unparsable": sum(c["parse_status"] != "ok" for c in cs), "answer_dist": answer_dist(cs)})
    return summary


def summary_r2(item_rows, calls):
    """N5–N6: a második kör summary.csv-je. Fő bontás: modell × típus × változat × nehézség; ha egy
    (modell, típus, változat) cellában több nehézségi szint van, utána egy összevont, tájékoztató sor."""
    def level(d):
        return d or "–"                                              # a B-PC-1-nek nincs nehézsége
    by_cell = defaultdict(lambda: defaultdict(list))
    for r in item_rows:
        by_cell[(r["model"], r["type"], r["variant"])][level(r["difficulty"])].append(r)
    calls_by = defaultdict(list)
    for c in calls:
        calls_by[(c["model"], c["type"], c["variant"], level(c["difficulty"]))].append(c)
    rows = []
    for (model, typ, variant), levels in sorted(by_cell.items()):
        parts = [(d, levels[d], calls_by[(model, typ, variant, d)], "szint") for d in sorted(levels)]
        if len(levels) > 1:
            parts.append(("összevont", [r for d in sorted(levels) for r in levels[d]],
                          [c for d in sorted(levels) for c in calls_by[(model, typ, variant, d)]], "tájékoztató"))
        for d, rs, cs, kind in parts:
            acc, k, lo, hi, n = stat(rs)
            rows.append({"model": model, "type": typ, "variant": variant, "difficulty": d, "row": kind,
                         "n_items": n, "n_calls": len(cs), "accuracy": round(acc, 4), "k": round(k, 4),
                         "ci_low": round(lo, 4), "ci_high": round(hi, 4), **descriptive(rs),          # N9
                         **fail_counts(cs), "answer_dist": answer_dist(cs)})
    return rows


# ------------------------------------------------------------------ fő rész
def load_model(raw_path, meta_path, phase, expected, problems):
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    rows = read_jsonl(raw_path)
    chosen, missing, unretried = select_rows(rows, expected)
    label = model_label(meta, phase)                                              # N3
    if missing:
        problems.append(f"{label}: {len(missing)} hiányzó (pozíció, ismétlés) pár, pl. {missing[:3]}")
    if unretried:
        problems.append(f"{label}: {len(unretried)} csak hibás pár; előbb a --retry-errors kör kell")
    return meta, chosen


def main():
    ap = argparse.ArgumentParser(description="Pontozás egy szakaszra, minden modellre.")
    ap.add_argument("phase", choices=OLD_PHASES + R2_PHASES)
    ap.add_argument("--out", type=Path, help="kimeneti mappa (alapból analysis/score_v2|v3/<szakasz>), N1")
    a = ap.parse_args()
    phase = a.phase
    out = a.out or (ANALYSIS if phase in OLD_PHASES else ANALYSIS_V3) / phase                   # N1
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")

    items = {it["item_id"]: it for it in read_jsonl(ITEMS / "items.jsonl")}
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    run_dir = OUT_DIRS[phase]
    metas = sorted(run_dir.glob("*.meta.json"))
    if not metas:
        sys.exit(f"Leállás: nincs futás itt: {run_dir}")
    shards = [mp.name for mp in metas if "__shard-" in mp.name]                                 # N2
    if shards:
        sys.exit(f"Leállás: szeletes futás ({shards[0]}); a szeletelés be van fagyasztva "
                 "(docs/PILOT_02_calib_plan_v1.md, 11. pont), a score.py nem fűzi össze a szeleteket.")

    problems, models = [], []
    for mp in metas:
        raw = mp.with_name(mp.name.replace(".meta.json", ".jsonl"))
        meta = json.loads(mp.read_text(encoding="utf-8"))
        expected = [(p, r) for p, _, v in units(phase, meta["types"])
                    for r in range(1, reps_for(phase, v, meta["repeats"]) + 1)]
        meta, chosen = load_model(raw, mp, phase, expected, problems)
        models.append((meta, chosen, raw, mp))
    first = models[0][0]
    for meta, *_ in models[1:]:                                   # SC5: azonos bemenetek minden modellnél
        diff = [k for k in META_MATCH if meta.get(k) != first.get(k)]
        if diff:
            problems.append(f"{model_label(meta, phase)}: eltérő meta ({', '.join(diff)}) "
                            f"a(z) {model_label(first, phase)} modellhez képest")
    if first["items_sha256"] != sha256(ITEMS / "items.jsonl") or first["questions_sha256"] != sha256(QUESTIONS):
        problems.append("a meta lenyomata nem egyezik a mostani items.jsonl / questions_v2.json fájllal")
    if problems:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(problems))

    # SC3: calls.csv
    calls = []
    for meta, chosen, *_ in models:
        for (pos, rep), r in sorted(chosen.items()):
            it = items[r["item_id"]]
            options = questions[it["question"]]["options"]
            answer, status, expl, n_lines = score_row(r, options, phase)                     # N4
            calls.append({"model": model_label(meta, phase), "position": pos, "rep": rep, "item_id": it["item_id"],
                          "group": it["group"], "type": f"{it['direction']}-{it['type']}", "variant": r["variant"],
                          "difficulty": it["difficulty"], "truth": it["answer"], "parsed": answer or "",
                          "correct": int(answer == it["answer"]), "parse_status": status, "lines": n_lines,
                          "done_reason": r.get("done_reason") or "", "explanation": expl})

    # items.csv: p_i (a nem értelmezhető hibás, J1 / PR6)
    cells = defaultdict(list)
    for c in calls:
        cells[(c["model"], c["item_id"], c["variant"])].append(c)
    item_rows = []
    for (model, item_id, variant), cs in sorted(cells.items()):
        cs = sorted(cs, key=lambda c: c["rep"])
        it = items[item_id]
        item_rows.append({"model": model, "item_id": item_id, "group": it["group"],
                          "type": f"{it['direction']}-{it['type']}", "variant": variant,
                          "difficulty": it["difficulty"], "truth": it["answer"], "n": len(cs),
                          "p_i": sum(c["correct"] for c in cs) / len(cs), "reps": [c["correct"] for c in cs],
                          **({"unparsable": sum(c["parse_status"] != "ok" for c in cs)} if phase in OLD_PHASES
                             else fail_counts(cs))})                                       # N6

    if phase in R2_PHASES:                                                                  # N5–N6
        summary = summary_r2(item_rows, calls)
    else:
        summary = summary_v1(item_rows, calls)

    out.mkdir(parents=True)
    write_csv(out / "calls.csv", calls)
    write_csv(out / "items.csv", [{**{k: v for k, v in r.items() if k != "reps"}, "p_i": round(r["p_i"], 4)}
                                  for r in item_rows])
    write_csv(out / "summary.csv", summary)
    if phase in PC_PHASES:
        (out / "pc_gate.md").write_text(gate_report(phase, item_rows, [model_label(m[0], phase) for m in models]),
                                        encoding="utf-8")
    if phase == "main_r2":                                                                     # N8
        (out / "band.md").write_text(band_report(item_rows, [model_label(m[0], phase) for m in models]),
                                     encoding="utf-8")
    manifest = {"phase": phase, "boot_n": BOOT_N, "boot_seed": BOOT_SEED,
                "prereg_sha256": sha256(PREREG), "score_py_sha256": sha256(__file__),
                "items_sha256": sha256(ITEMS / "items.jsonl"), "questions_sha256": sha256(QUESTIONS),
                "raw": {model_label(m[0], phase): {"jsonl": sha256(m[2]), "meta": sha256(m[3])} for m in models}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out} ({len(calls)} hívás, {len(item_rows)} item-sor, {len(models)} modell)")


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


# ------------------------------------------------------------------ SC4: PC-kapu
def gate_report(phase, item_rows, model_names):
    """A PREREG 6. pontja szerint; a döntés a pontbecslésen múlik (J2), az intervallum tájékoztató.
    N7: a második körben a kapu jelölés, nem szűrő (K2); a régi szakaszok szövege változatlan."""
    r2 = phase in R2_PHASES
    lines = [f"# PC-kapu – {phase}", "",
             "A küszöb a pontbecslésre vonatkozik (PREREG J2); a 95%-os bootstrap-intervallum (J3, kétirányú: E2) tájékoztató. "
             "A nem értelmezhető válasz hibásnak számít.", ""]
    if r2:
        lines[-1:] = ["Második kör (K2): a kapu **jelölés**, nem szűrő; a modell a fő futást a kapu eredményétől függetlenül "
                      "lefuttatja. Az időtúllépés (T-a) és a levágás (D3) is hibás válasznak számít. Ha egy kapuzó típus nem "
                      "teljesül, az alt újrapróba (D1) a `pc_alt_r2` szakasz, saját pontozással.", ""]
    for model in model_names:
        lines += [f"## {model}", "", "| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |",
                  "|---|---|---|---|---|---|---|---|"]
        verdicts = {}
        for direction, checks in GATE.items():
            results = []
            for typ, subset, threshold in checks:
                rs = [r for r in item_rows if r["model"] == model and r["type"] == typ
                      and (subset is None or r["truth"] == subset)]
                if not rs:
                    results.append(None)
                    continue
                acc, _, lo, hi, n = stat(rs)
                ok = acc >= threshold
                results.append(ok)
                lines.append(f"| {direction} | {typ} | {subset or 'mind'} | {acc:.3f} | {lo:.3f}–{hi:.3f} | {n} | "
                             f"≥ {threshold:.2f} | {'igen' if ok else '**nem**'} |")
            verdicts[direction] = (None if None in results else all(results))
        for typ in INFO_ONLY:
            rs = [r for r in item_rows if r["model"] == model and r["type"] == typ]
            if rs:
                acc, _, lo, hi, n = stat(rs)
                lines.append(f"| B | {typ} (tájékoztató) | mind | {acc:.3f} | {lo:.3f}–{hi:.3f} | {n} | – | – |")
        if r2:                                                                                       # N7
            word = {True: "teljesül", False: "**nem teljesül**", None: "nem értékelhető (hiányzó típus)"}
            lines += ["", "Kapu (jelölés): " + ", ".join(f"{d}: {word[v]}" for d, v in verdicts.items()), ""]
        else:
            word = {True: "átjut", False: "**nem jut át**", None: "nem értékelhető (hiányzó típus)"}
            lines += ["", "Kapu: " + ", ".join(f"{d}: {word[v]}" for d, v in verdicts.items()), ""]
    return "\n".join(lines)



def band(k_s, k_p):
    """N8 (D6): a sáv a két pontbecslésből (J2)."""
    if k_s < BAND_LOW or k_p < BAND_LOW:
        return "véletlen közelében"
    return "plafonon" if min(k_s, k_p) > BAND_HIGH else "sávban"


def band_report(item_rows, model_names):
    """N8: modellenként és irányonként a k_S, a k_P és a sáv; nehézségenként, majd összevontan (tájékoztató)."""
    lines = ["# Sávjelzés (D6) – main_r2", "",
             f"Irányonként a S és a P típus korrigált pontossága (k), a fő szöveggel. „Véletlen közelében”: k_S vagy "
             f"k_P < {BAND_LOW:.2f}; „plafonon”: min(k_S, k_P) > {BAND_HIGH:.2f}; különben „sávban”. Leíró jelzés, döntés "
             "nélkül; a pontbecslésen múlik (J2), az intervallum tájékoztató. Nehézségenként, majd összevontan "
             "(a D6 eredeti definíciója, itt tájékoztató).", ""]
    for model in model_names:
        lines += [f"## {model}", "", "| irány | nehézség | k_S | 95% CI | k_P | 95% CI | sáv |", "|---|---|---|---|---|---|---|"]
        for direction, (t_s, t_p) in BAND_TYPES.items():
            rows = [r for r in item_rows if r["model"] == model and r["variant"] == "main"]
            levels = sorted({r["difficulty"] for r in rows if r["type"] in (t_s, t_p)})
            for level in levels + ["összevont"]:
                ks = []
                for typ in (t_s, t_p):
                    rs = [r for r in rows if r["type"] == typ and level in (r["difficulty"], "összevont")]
                    ks.append(stat(rs) if rs else None)
                if None in ks:
                    lines.append(f"| {direction} | {level} | – | – | – | – | nem értékelhető (hiányzó típus) |")
                    continue
                (_, k_s, lo_s, hi_s, _), (_, k_p, lo_p, hi_p, _) = ks
                lines.append(f"| {direction} | {level} | {k_s:.3f} | {2 * lo_s - 1:.3f}–{2 * hi_s - 1:.3f} | "
                             f"{k_p:.3f} | {2 * lo_p - 1:.3f}–{2 * hi_p - 1:.3f} | {band(k_s, k_p)} |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
