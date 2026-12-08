"""PILOT_02 – a nagy futtatás pontozása (items/v3 az A-hoz, items/v2 a B-hez).

A score.py változatlan marad; ez a modul a segédfüggvényeit hívja (kinyerés, sorválasztás, stat, summary_r2).
Terv: docs/PILOT_02_generator_plan_v6.md G7, G9 (+ v5); J7, V1–V4: PILOT_01_struktura_v2 3.6–3.7.
Döntések (hallgató, 2026-11-23): D1 (a) várható érték az R × R kombinációra; D2 a szimulációs oszlopok a 0,5-ös
súrlódásnál (a súrlódás nem tényező, csak robusztussági szűrő volt); D3 (a) PC helyes = p_i > 0,5;
D4 (a) keresztezés: nehézség × bábuhely × bábuirány × típus; D5 (a) az A-PC-facing tájékoztató, nem kapu;
V1–V4: az előre rögzített várakozások alkalmazása új adaton, leíró.

Két lépés (a pipeline/ mappából, a pilot/.venv Pythonjával):
    python score_v3.py <szakasz>   → analysis/score_v3/<szakasz>/   (a hét V3 szakasz egyenként)
    python score_v3.py joint       → analysis/score_v3/joint/       (a hét szakasz kimenetéből)

Szakaszonként:
    calls.csv, items.csv (+ tényezőoszlopok), summary.csv, manifest.json
    factors.csv        – G9: tényezőnként külön (egy tényező × típus × változat): átlag, k, intervallum, n
    factors_cross.csv  – G9: teljes keresztezés (CROSS × típus), csak leíró (a kicsi n-et az n-oszlop mutatja)
    pairs.csv, pairs_summary.csv – G7 jelenetek között (pc_v3, main_v3: P3-párok; trap_v3: T3-párok)
    pc_gate.md         – pc_v3, b_pc_v3 (a PREREG 6. pontjának küszöbeivel; jelölés, nem szűrő)
    trap.md            – csak trap_v3: típusonként toward / away bontásban, az A-PC-facing tájékoztató
joint:
    within_scene.csv   – G7 jeleneten belül: A-S / A-K pontossága a jelenet PC-helyessége szerint
    intro_effect.csv   – a csapdakör „toward” jelenetei (= a fő kör képei) a fő kör ugyanazon itemjeivel
    prompt_sens.csv    – J7: alt − fő, ugyanazokon az itemeken
    expectations.md    – V1–V4 modellenként (leíró, nem döntenek)
Ha a kimeneti mappa létezik, leáll. Bájtra reprodukálható (nincs időbélyeg, rögzített bootstrap-seed).
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from a_towers_v3 import decoy_levels
from run import OUT_DIRS, PILOT, V3_PHASES, bank_for, read_jsonl, reps_for, units
from score import (BOOT_N, BOOT_SEED, GATE, INFO_ONLY, fail_counts, load_model, parse,
                   sha256, summary_r2, write_csv)

OUT = PILOT / "analysis" / "score_v3"
A_BANK = PILOT / "items" / "v3"
B_SCENES = PILOT / "items" / "v2" / "scenes.jsonl"
PAIR_PHASES = {"pc_v3": "pairs.jsonl", "main_v3": "pairs.jsonl", "trap_v3": "trap_pairs.jsonl"}
GATE_PHASES = ("pc_v3", "b_pc_v3")
SIM_FRICTION = "0.5"                 # D2
J7_LIMIT = 0.15                      # struktura_v2 3.6
META_MATCH = ("order_sha256", "items_sha256", "questions_sha256", "images_sha256", "system", "format")

# G9: az items.csv tényezőoszlopai. A folytonosak (szórás, napirány, extra forgatás, képkocka) csak az items.csv-ben
# vannak; a factors.csv a kategóriás oszlopok szerint csoportosít (a napirányból és a forgatásból is kategória lesz).
A_COLS = ("n_blocks", "figure_base", "facing", "figure_offset", "figure_yaw_extra", "yawed", "fall_direction",
          "red_side", "sun_turn_deg", "sun_side", "tricky", "fall", "transform", "pair_id",
          "onset_frame", "onset_n_blocks", "chain", "split", "slid", "decoys")
A_FACTORS = ("difficulty", "n_blocks", "figure_base", "facing", "yawed", "fall_direction", "red_side", "sun_side",
             "tricky", "fall", "transform", "onset_n_blocks", "chain", "split", "slid", "decoys")
B_COLS = ("scene_kind",)
B_FACTORS = ("difficulty", "scene_kind")
CROSS = ("difficulty", "figure_base", "facing")                 # D4 (× típus × változat)


def label_of(meta):
    """A modellt a név és a think-szint együtt azonosítja (mint a score.py N3-ja a második körben)."""
    return f"{meta['model']} {meta['think']}"


def score_call(row, options):
    """Egy kiválasztott sor → (kinyert opció vagy None, állapot, magyarázat, sorok száma). Sorrend (mint a
    score.py N4-e a második körben): hiba → időtúllépés (T-a) → levágás (D3) → kinyerés."""
    if row["error"] is not None:
        return parse(None, options)
    answer, status, expl, n_lines = parse(row["response"], options)
    if row.get("timed_out"):
        return None, "időtúllépés", expl, n_lines
    if row.get("done_reason") == "length":
        return None, "levágva", expl, n_lines
    return answer, status, expl, n_lines


# ------------------------------------------------------------------ bootstrap (gyors, a score.boot_ci-vel azonos)
def boot_ci(by_group):
    """Ugyanaz, mint a score.boot_ci (jelenet × ismétlés, E2), ugyanabban a sorrendben húz a generátorból, így
    bitre ugyanazt adja; de jelenetenként előre összegzi az ismétlésoszlopokat, így körönként jelenetenként
    egy R hosszú szorzatösszeg kell, nem itemenként."""
    groups = sorted(by_group)
    n_reps = len(by_group[groups[0]][0])
    col = {g: [sum(x[r] for x in by_group[g]) for r in range(n_reps)] for g in groups}
    size = {g: len(by_group[g]) for g in groups}
    rng = random.Random(BOOT_SEED)
    means = []
    for _ in range(BOOT_N):
        weight = [0] * n_reps
        for r in rng.choices(range(n_reps), k=n_reps):
            weight[r] += 1
        total, n_items = 0, 0
        for g in rng.choices(groups, k=len(groups)):
            total += sum(w * v for w, v in zip(weight, col[g]))
            n_items += size[g]
        means.append(total / (n_items * n_reps))
    means.sort()
    return means[int(0.025 * BOOT_N)], means[int(0.975 * BOOT_N) - 1]


def stat(item_rows):
    """Mint a score.stat: (pontosság, k, alsó, felső, n), a gyors bootstrappal."""
    if len({len(r["reps"]) for r in item_rows}) != 1:
        raise ValueError("egy cellán belül eltérő ismétlésszám")
    by_group = defaultdict(list)
    for r in item_rows:
        by_group[r["group"]].append(r["reps"])
    acc = sum(r["p_i"] for r in item_rows) / len(item_rows)
    lo, hi = boot_ci(by_group)
    return acc, (acc - 0.5) / 0.5, lo, hi, len(item_rows)


def boot_mean(values):
    """95%-os percentilis intervallum egy átlagra, az egységek (itt: párok) visszatevéses húzásával (G9)."""
    rng = random.Random(BOOT_SEED)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(BOOT_N))
    return means[int(0.025 * BOOT_N)], means[int(0.975 * BOOT_N) - 1]


def stat_cols(item_rows):
    """A stat() eredménye csv-oszlopokként (a táblák közös formája)."""
    acc, k, lo, hi, n = stat(item_rows)
    return {"n_items": n, "n_scenes": len({r["group"] for r in item_rows}), "accuracy": round(acc, 4),
            "k": round(k, 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4)}


# ------------------------------------------------------------------ G9: tényezők
def sim_factors(physics):
    """A szimuláció leíró adatai (G9 kiegészítés), D2 szerint mind a SIM_FRICTION-ös szimulációból: az első
    billenés képkockája, az elsőként billenő hasábok száma, láncreakció / szétválás / csúszás (0/1);
    decoys: a csali szintek száma a statikai eredményből (a_towers_v3.decoy_levels, l3-ra is)."""
    sim = physics["sim"]["frictions"][SIM_FRICTION]
    static = physics["static"]
    return {"onset_frame": sim["onset"]["frame"], "onset_n_blocks": len(sim["onset"]["blocks"]),
            "chain": int(bool(sim["chain"])), "split": int(bool(sim["split"])), "slid": int(bool(sim["slid"])),
            "decoys": len(decoy_levels(static)) if static["verdict"] == "falls" else 0}


def scene_factors(scene, physics, pair):
    """Egy A jelenet tényezői (A_COLS): a jelenetmezők, a hasábszám, a dőlésirány (a fizikából), a pár
    transzformációja és azonosítója, plusz sim_factors. A hiányzó érték (pl. l3-nál a tricky) üres szöveg.
    A fordított (csapda) jelenet fizikája az eredetié (öröklött)."""
    sun = scene["sun_turn_deg"]
    out = {"n_blocks": len(scene["blocks"]), "figure_base": scene["figure_base"],
           "facing": scene.get("figure_facing", "toward"), "figure_offset": scene["figure_offset"],
           "figure_yaw_extra": scene["figure_yaw_extra"], "yawed": int(scene["figure_yaw_extra"] != 0),
           "fall_direction": physics["direction"], "red_side": scene["red_side"], "sun_turn_deg": sun,
           "sun_side": "neg" if sun < 0 else "pos" if sun > 0 else "zero",
           "tricky": "" if scene["tricky"] is None else int(scene["tricky"]), "fall": scene["fall"] or "",
           "transform": pair["transform"], "pair_id": pair["pair_id"], **sim_factors(physics)}
    return {k: out[k] for k in A_COLS}


def a_factor_lookup():
    """item → tényezők az A bankból (a pár a fő vagy a csapda pár-fájlból, az item pair_id-je szerint)."""
    scenes = {s["scene_id"]: s for s in read_jsonl(A_BANK / "scenes.jsonl")}
    physics = {p["scene_id"]: p for p in read_jsonl(A_BANK / "physics.jsonl")}
    pairs = {p["pair_id"]: p for f in ("pairs.jsonl", "trap_pairs.jsonl") for p in read_jsonl(A_BANK / f)}
    return lambda it: scene_factors(scenes[it["scene_id"]], physics[it["scene_id"]], pairs[it["pair_id"]])


def b_factor_lookup():
    kind = {s["scene_id"]: s["kind"] for s in read_jsonl(B_SCENES)}
    return lambda it: {"scene_kind": kind.get(it["scene_id"], kind.get(it["group"], ""))}


def factor_table(item_rows, by):
    """Egyetlen csoportosító (G9): modell × típus × változat × a `by` oszlopok értékei; minden csoportra stat()."""
    cells = defaultdict(list)
    for r in item_rows:
        cells[(r["model"], r["type"], r["variant"], tuple(str(r[b]) for b in by))].append(r)
    return [{"model": m, "type": t, "variant": v, "factor": " × ".join(by), "value": " × ".join(val),
             **stat_cols(rs)} for (m, t, v, val), rs in sorted(cells.items())]


# ------------------------------------------------------------------ G7: jelenetek között
def option_dist(cs):
    """Egy item hívássoraiból: {opció: arány az összes hívás közül}; a nem értelmezhető válasz egyikhez sem."""
    c = Counter(x["parsed"] for x in cs if x["parsed"])
    return {o: n / len(cs) for o, n in c.items()}


def pair_metrics(dist_b, dist_d, truth_b, truth_d, expect):
    """D1 (a): egy pár egy típusán a három G7 mutató, az R × R ismétléskombináció átlagaként:
        both_correct = P(alap helyes) · P(származtatott helyes)
        relation_ok  = P(a két válasz viszonya = expect) (flip: különböző, same: azonos; mindkettő értelmezhető)
        stuck        = P(azonos válasz), csak expect = flip esetén (rövidítésre utaló minta); same-nél None"""
    same = sum(p * dist_d.get(o, 0.0) for o, p in dist_b.items())
    differ = sum(dist_b.values()) * sum(dist_d.values()) - same
    return {"both_correct": dist_b.get(truth_b, 0.0) * dist_d.get(truth_d, 0.0),
            "relation_ok": differ if expect == "flip" else same,
            "stuck": same if expect == "flip" else None}


def expect_key(item):
    """A pár expect-kulcsa az item kérdéséből: "A-S-trap" → "A-S", "A-PC-facing" marad."""
    return item["question"].removesuffix("-trap")


def pair_rows(pairs, calls, items):
    """pairs.csv: modell × pár × típus (csak a fő szöveg) → pair_metrics + p_alap, p_származtatott, szint."""
    by_item = defaultdict(list)
    for c in calls:
        if c["variant"] == "main":
            by_item[(c["model"], c["item_id"])].append(c)
    models = sorted({c["model"] for c in calls})
    types = sorted({it["type"] for it in items.values() if it["direction"] == "A"})
    out = []
    for model in models:
        for p in pairs:
            for typ in types:
                ib, id_ = f"{p['base']}-{typ}", f"{p['derived']}-{typ}"
                cb, cd = by_item.get((model, ib)), by_item.get((model, id_))
                if not cb or not cd:
                    continue
                expect = p["expect"][expect_key(items[ib])]
                m = pair_metrics(option_dist(cb), option_dist(cd), items[ib]["answer"], items[id_]["answer"], expect)
                out.append({"model": model, "pair_id": p["pair_id"], "transform": p["transform"],
                            "level": p["level"], "type": f"A-{typ}", "expect": expect,
                            "p_base": round(sum(x["correct"] for x in cb) / len(cb), 4),
                            "p_derived": round(sum(x["correct"] for x in cd) / len(cd), 4),
                            **{k: ("" if v is None else round(v, 4)) for k, v in m.items()}})
    return out


def pair_summary(rows):
    """pairs_summary.csv: modell × típus × szint (+ összevont, tájékoztató) → a három mutató átlaga és
    95% intervalluma a párok bootstrapjával (a pár az egység, G9). A same-típusok kontrollsorok."""
    cells = defaultdict(list)
    for r in rows:
        cells[(r["model"], r["type"], r["level"])].append(r)
        cells[(r["model"], r["type"], "összevont")].append(r)
    out = []
    for (model, typ, level), rs in sorted(cells.items()):
        row = {"model": model, "type": typ, "expect": rs[0]["expect"], "level": level,
               "role": "kontroll" if rs[0]["expect"] == "same" else "fő", "n_pairs": len(rs)}
        for key in ("both_correct", "relation_ok", "stuck"):
            vals = [r[key] for r in rs if r[key] != ""]
            if vals:
                lo, hi = boot_mean(vals)
                row |= {key: round(sum(vals) / len(vals), 4), f"{key}_lo": round(lo, 4), f"{key}_hi": round(hi, 4)}
            else:
                row |= {key: "", f"{key}_lo": "", f"{key}_hi": ""}
        out.append(row)
    return out


# ------------------------------------------------------------------ kapu és csapdakör
def gate_report_v3(phase, item_rows, model_names):
    """A PREREG 6. pontjának küszöbei (score.GATE), csak a szakaszban szereplő irányokra. Jelölés, nem szűrő
    (K2); a pontbecslésen múlik (J2), az intervallum tájékoztató; az időtúllépés és a levágás hibás válasz."""
    lines = [f"# PC-kapu – {phase}", "",
             "Jelölés, nem szűrő (K2). A küszöb a pontbecslésre vonatkozik (J2), a 95%-os bootstrap-intervallum "
             "(jelenet × ismétlés) tájékoztató. A nem értelmezhető, az időtúllépéses és a levágott válasz hibás.", ""]
    present = {r["type"] for r in item_rows}
    for model in model_names:
        lines += [f"## {model}", "", "| irány | típus | részhalmaz | pontosság | 95% CI | n | küszöb | teljesül |",
                  "|---|---|---|---|---|---|---|---|"]
        verdicts = {}
        for direction, checks in GATE.items():
            if not any(t in present for t, _, _ in checks):
                continue
            results = []
            for typ, subset, threshold in checks:
                rs = [r for r in item_rows if r["model"] == model and r["type"] == typ and r["variant"] == "main"
                      and (subset is None or r["truth"] == subset)]
                if not rs:
                    results.append(None)
                    continue
                acc, _, lo, hi, n = stat(rs)
                results.append(acc >= threshold)
                lines.append(f"| {direction} | {typ} | {subset or 'mind'} | {acc:.3f} | {lo:.3f}–{hi:.3f} | {n} | "
                             f"≥ {threshold:.2f} | {'igen' if results[-1] else '**nem**'} |")
            verdicts[direction] = None if None in results else all(results)
        for typ in INFO_ONLY:
            rs = [r for r in item_rows if r["model"] == model and r["type"] == typ and r["variant"] == "main"]
            if rs:
                acc, _, lo, hi, n = stat(rs)
                lines.append(f"| B | {typ} (tájékoztató) | mind | {acc:.3f} | {lo:.3f}–{hi:.3f} | {n} | – | – |")
        word = {True: "teljesül", False: "**nem teljesül**", None: "nem értékelhető (hiányzó típus)"}
        lines += ["", "Kapu (jelölés): " + ", ".join(f"{d}: {word[v]}" for d, v in verdicts.items()), ""]
    return "\n".join(lines)


def trap_report(item_rows, pair_sum, model_names):
    """trap.md: modellenként típusonként a pontosság toward / away bontásban (fő szöveg); az A-PC-facing
    tájékoztató (D5); utána a T3-párok összevont mutatói (stuck: nem változott, pedig kellett volna)."""
    lines = ["# Csapdakör – trap_v3", "",
             "Fő szöveg. Toward: az eredeti jelenet (ugyanaz a kép, mint a fő körben, csapda-bevezetővel); away: a "
             "helyben megfordított bábu. Az A-PC-facing tájékoztató, nem kapu (D5). Intervallum: jelenet × ismétlés "
             "bootstrap; a pármutatóknál a pár az egység.", ""]
    for model in model_names:
        lines += [f"## {model}", "", "| típus | bábuirány | pontosság | 95% CI | n |", "|---|---|---|---|---|"]
        mine = [r for r in item_rows if r["model"] == model and r["variant"] == "main"]
        for typ in sorted({r["type"] for r in mine}):
            name = f"{typ} (tájékoztató)" if typ == "A-PC-facing" else typ
            for facing in ("toward", "away", None):
                rs = [r for r in mine if r["type"] == typ and facing in (r["facing"], None)]
                acc, _, lo, hi, n = stat(rs)
                lines.append(f"| {name} | {facing or 'mind'} | {acc:.3f} | {lo:.3f}–{hi:.3f} | {n} |")
        lines += ["", "| típus | várt | szerep | mindkettő helyes | viszony a várt | nem változott (stuck) | n pár |",
                  "|---|---|---|---|---|---|---|"]
        for p in pair_sum:
            if p["model"] == model and p["level"] == "összevont":
                fmt = lambda k: f"{p[k]:.3f} ({p[k + '_lo']:.3f}–{p[k + '_hi']:.3f})" if p[k] != "" else "–"  # noqa: E731
                lines.append(f"| {p['type']} | {p['expect']} | {p['role']} | {fmt('both_correct')} | "
                             f"{fmt('relation_ok')} | {fmt('stuck')} | {p['n_pairs']} |")
        lines.append("")
    return "\n".join(lines)


# ------------------------------------------------------------------ szakasz
def load_phase(phase, run_dir, items, questions_path, items_path):
    """A futási fájlok beolvasása és ellenőrzése (mint a score.main): modellenként a várt (pozíció, ismétlés)
    párok, azonos meta minden modellnél, a lenyomat a mostani item bankkal. Visszatérés: [(meta, chosen, raw, mp)]."""
    metas = sorted(run_dir.glob("*.meta.json"))
    if not metas:
        sys.exit(f"Leállás: nincs futás itt: {run_dir}")
    if any("__shard-" in mp.name for mp in metas):
        sys.exit("Leállás: szeletes futás; a score_v3 nem fűzi össze a szeleteket.")
    problems, models = [], []
    for mp in metas:
        raw = mp.with_name(mp.name.replace(".meta.json", ".jsonl"))
        meta = json.loads(mp.read_text(encoding="utf-8"))
        expected = [(p, r) for p, _, v in units(phase, meta["types"])
                    for r in range(1, reps_for(phase, v, meta["repeats"]) + 1)]
        meta, chosen = load_model(raw, mp, "main_r2", expected, problems)    # "main_r2": csak a hibaüzenet modellcímkéje (N3)
        models.append((meta, chosen, raw, mp))
    first = models[0][0]
    for meta, *_ in models[1:]:
        diff = [k for k in META_MATCH if meta.get(k) != first.get(k)]
        if diff:
            problems.append(f"{label_of(meta)}: eltérő meta ({', '.join(diff)})")
    if first["items_sha256"] != sha256(items_path) or first["questions_sha256"] != sha256(questions_path):
        problems.append("a meta lenyomata nem egyezik a mostani items.jsonl / kérdésfájl lenyomatával")
    if problems:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(problems))
    return models


def score_phase(phase, out, run_dir=None):
    """A score.main() menete a V3 szakaszra (bank_for(phase) szerinti itemek és kérdések), plusz G9
    tényezőoszlopok, factors(.cross).csv, és ahol van: pairs, pc_gate, trap."""
    items_dir, _, questions_path, _ = bank_for(phase)
    items = {it["item_id"]: it for it in read_jsonl(items_dir / "items.jsonl")}
    questions = json.loads(Path(questions_path).read_text(encoding="utf-8"))["questions"]
    is_a = not phase.startswith("b_")
    models = load_phase(phase, run_dir or OUT_DIRS[phase], items, questions_path, items_dir / "items.jsonl")
    factors_of = a_factor_lookup() if is_a else b_factor_lookup()

    calls = []
    for meta, chosen, *_ in models:
        for (pos, rep), r in sorted(chosen.items()):
            it = items[r["item_id"]]
            answer, status, expl, n_lines = score_call(r, questions[it["question"]]["options"])
            calls.append({"model": label_of(meta), "position": pos, "rep": rep, "item_id": it["item_id"],
                          "group": it["group"], "type": f"{it['direction']}-{it['type']}", "variant": r["variant"],
                          "difficulty": it["difficulty"], "truth": it["answer"], "parsed": answer or "",
                          "correct": int(answer == it["answer"]), "parse_status": status, "lines": n_lines,
                          "done_reason": r.get("done_reason") or "", "explanation": expl})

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
                          **fail_counts(cs), **factors_of(it)})

    model_names = [label_of(m[0]) for m in models]
    factors = []
    for f in (A_FACTORS if is_a else B_FACTORS):
        factors += factor_table(item_rows, (f,))

    out.mkdir(parents=True)
    write_csv(out / "calls.csv", calls)
    write_csv(out / "items.csv", [{**{k: v for k, v in r.items() if k != "reps"}, "p_i": round(r["p_i"], 4)}
                                  for r in item_rows])
    write_csv(out / "summary.csv", summary_r2(item_rows, calls))
    write_csv(out / "factors.csv", factors)
    if is_a:
        write_csv(out / "factors_cross.csv", factor_table(item_rows, CROSS))
    if phase in PAIR_PHASES:
        prs = pair_rows(read_jsonl(A_BANK / PAIR_PHASES[phase]), calls, items)
        psum = pair_summary(prs)
        write_csv(out / "pairs.csv", prs)
        write_csv(out / "pairs_summary.csv", psum)
        if phase == "trap_v3":
            (out / "trap.md").write_text(trap_report(item_rows, psum, model_names), encoding="utf-8")
    if phase in GATE_PHASES:
        (out / "pc_gate.md").write_text(gate_report_v3(phase, item_rows, model_names), encoding="utf-8")
    manifest = {"phase": phase, "boot_n": BOOT_N, "boot_seed": BOOT_SEED, "sim_friction": SIM_FRICTION,
                "score_v3_sha256": sha256(__file__), "score_py_sha256": sha256(Path(__file__).with_name("score.py")),
                "items_sha256": sha256(items_dir / "items.jsonl"), "questions_sha256": sha256(questions_path),
                "raw": {label_of(m[0]): {"jsonl": sha256(m[2]), "meta": sha256(m[3])} for m in models}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out} ({len(calls)} hívás, {len(item_rows)} item-sor, {len(models)} modell)")


# ------------------------------------------------------------------ joint
def load_scored(d):
    """Egy szakasz kimenetéből az item-sorok, a calls.csv-ből visszaépített ismétléslistával (reps)."""
    reps = defaultdict(list)
    with open(d / "calls.csv", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            reps[(c["model"], c["item_id"], c["variant"])].append((int(c["rep"]), int(c["correct"])))
    with open(d / "items.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["reps"] = [v for _, v in sorted(reps[(r["model"], r["item_id"], r["variant"])])]
        r["p_i"] = sum(r["reps"]) / len(r["reps"])
    return rows


def pick(rows, model, typ, variant="main", **eq):
    return [r for r in rows if r["model"] == model and r["type"] == typ and r["variant"] == variant
            and all(str(r[k]) == str(v) for k, v in eq.items())]


def within_scene(main, pc, trap):
    """G7 jeleneten belül (D3: PC helyes = p_i > 0,5), modellenként: fő kör A-S, A-K az A-PC-figure szerint
    (pc_v3); csapdakör A-S-trap, A-K-trap az A-PC-facing szerint (ugyanabban a szakaszban)."""
    out = []
    models = sorted({r["model"] for r in main})
    for model in models:
        for rnd, src, cond, targets, rows in (("fő", pc, "A-PC-figure", ("A-S", "A-K"), main),
                                              ("csapda", trap, "A-PC-facing", ("A-S-trap", "A-K-trap"), trap)):
            ok = {r["group"]: r["p_i"] > 0.5 for r in pick(src, model, cond)}
            for typ in targets:
                for pc_ok in (True, False):
                    rs = [r for r in pick(rows, model, typ) if ok.get(r["group"]) is pc_ok]
                    base = {"model": model, "round": rnd, "condition": cond, "type": typ,
                            "pc_correct": "igen" if pc_ok else "nem"}
                    out.append(base | (stat_cols(rs) if rs else {"n_items": 0, "n_scenes": 0, "accuracy": "",
                                                               "k": "", "ci_low": "", "ci_high": ""}))
    return out


def intro_effect(main, trap):
    """A csapdakör eredeti („toward”) jelenetei ugyanazok a képek, mint a fő körben: típusonként a két bevezető
    pontossága ugyanazokon a jeleneteken, és Δ = p(csapda) − p(fő)."""
    out = []
    for model in sorted({r["model"] for r in main}):
        for typ in ("A-S", "A-P", "A-K", "A-P-o"):
            t_rows = [r for r in pick(trap, model, f"{typ}-trap") if not r["group"].endswith("-t")]
            scenes = {r["group"] for r in t_rows}
            m_rows = [r for r in pick(main, model, typ) if r["group"] in scenes]
            if not t_rows or not m_rows:
                continue
            sm, st = stat(m_rows), stat(t_rows)
            out.append({"model": model, "type": typ, "n_scenes": len(scenes),
                        "p_main": round(sm[0], 4), "main_lo": round(sm[2], 4), "main_hi": round(sm[3], 4),
                        "p_trap": round(st[0], 4), "trap_lo": round(st[2], 4), "trap_hi": round(st[3], 4),
                        "delta": round(st[0] - sm[0], 4)})
    return out


J7_SOURCES = (("pc", "pc_v3", "pc_alt_v3"), ("b_pc", "b_pc_v3", "b_pc_alt_v3"), ("main", "main_v3", "main_v3"),
              ("b_main", "b_main_v3", "b_main_v3"), ("trap", "trap_v3", "trap_v3"))


def prompt_sensitivity(scored):
    """J7: modellenként, forrásonként és típusonként (+ összes) Δ = átlag p_i(alt) − átlag p_i(fő) ugyanazokon az
    itemeken; |Δ| ≥ 0,15 → jelzés. Az R itt egyenlő (alt és fő ugyanannyi ismétlés), így nincs csonkolás."""
    out = []
    for name, main_ph, alt_ph in J7_SOURCES:
        alt = [r for r in scored[alt_ph] if r["variant"] == "alt"]
        main = {(r["model"], r["item_id"]): r for r in scored[main_ph] if r["variant"] == "main"}
        for model in sorted({r["model"] for r in alt}):
            mine = [r for r in alt if r["model"] == model]
            for typ in sorted({r["type"] for r in mine}) + ["összes"]:
                a = [r for r in mine if typ in (r["type"], "összes")]
                m = [main[(model, r["item_id"])] for r in a]
                d = sum(r["p_i"] for r in a) / len(a) - sum(r["p_i"] for r in m) / len(m)
                out.append({"model": model, "source": name, "type": typ, "n_items": len(a),
                            "p_main": round(sum(r["p_i"] for r in m) / len(m), 4),
                            "p_alt": round(sum(r["p_i"] for r in a) / len(a), 4), "delta": round(d, 4),
                            "sensitive": "igen" if abs(d) >= J7_LIMIT else "nem"})
    return out


def expectations(scored):
    """V1–V4 (struktura_v2 3.7) az új adatokon, modellenként, fő szöveggel: teljesül-e az állított irány
    (az első pontossága kisebb), és fedik-e egymást a 95%-os intervallumok. Leíró."""
    m, bm, bpc = scored["main_v3"], scored["b_main_v3"], scored["b_pc_v3"]
    claims = (("V1", "A-K < A-P", lambda mo: (pick(m, mo, "A-K"), pick(m, mo, "A-P"))),
              ("V2", "A-S, bábu 180° < 0°", lambda mo: (pick(m, mo, "A-S", figure_base=180),
                                                        pick(m, mo, "A-S", figure_base=0))),
              ("V3a", "A-P nehéz < könnyű", lambda mo: (pick(m, mo, "A-P", difficulty="hard"),
                                                       pick(m, mo, "A-P", difficulty="easy"))),
              ("V3b", "B-P nehéz < könnyű", lambda mo: (pick(bm, mo, "B-P", difficulty="hard"),
                                                       pick(bm, mo, "B-P", difficulty="easy"))),
              ("V4", "B-S < B-PC-2", lambda mo: (pick(bm, mo, "B-S"), pick(bpc, mo, "B-PC-2"))))
    lines = ["# Várakozások (V1–V4) – a nagy futtatás", "",
             "Az előre rögzített várakozások (PILOT_01_struktura_v2 3.7) alkalmazása új adaton, leíró; nem döntenek, "
             "és nem hipotézistesztek. Teljesül: a különbség az állított irányba esik (pontbecslés). Az intervallumok "
             "(95%, jelenet × ismétlés bootstrap) fedése külön jelölve. Fő szöveg; az l3 a V1–V2-ben benne van, a "
             "V3 a könnyű és a nehéz szintet veti össze, mint eredetileg.", ""]
    models = sorted({r["model"] for r in m})
    summary = Counter()
    for model in models:
        lines += [f"## {model}", "", "| várakozás | állítás | első | 95% CI | n | második | 95% CI | n | teljesül | "
                  "intervallumok |", "|---|---|---|---|---|---|---|---|---|---|"]
        for key, text, get in claims:
            a, b = get(model)
            if not a or not b:
                lines.append(f"| {key} | {text} | – | – | – | – | – | – | nem értékelhető | – |")
                continue
            (pa, _, la, ha, na), (pb, _, lb, hb, nb) = stat(a), stat(b)
            holds = pa < pb
            summary[key] += holds
            sep = "nem fedik egymást" if ha < lb or hb < la else "fedik"
            lines.append(f"| {key} | {text} | {pa:.3f} | {la:.3f}–{ha:.3f} | {na} | {pb:.3f} | {lb:.3f}–{hb:.3f} | "
                         f"{nb} | {'igen' if holds else 'nem'} | {sep} |")
        lines.append("")
    lines += ["## Összesítés", "", *(f"- {k}: {summary[k]} / {len(models)} modellnél teljesült" for k, *_ in claims), ""]
    return "\n".join(lines)


def score_joint(out, src=OUT):
    """A szakaszonkénti kimenetekből (előbb mind a hétnek meg kell lennie) a joint kimenetek."""
    missing = [p for p in V3_PHASES if not (src / p / "items.csv").exists()]
    if missing:
        sys.exit(f"Leállás: előbb ezeket kell pontozni: {', '.join(missing)}")
    scored = {p: load_scored(src / p) for p in V3_PHASES}
    out.mkdir(parents=True)
    write_csv(out / "within_scene.csv", within_scene(scored["main_v3"], scored["pc_v3"], scored["trap_v3"]))
    write_csv(out / "intro_effect.csv", intro_effect(scored["main_v3"], scored["trap_v3"]))
    write_csv(out / "prompt_sens.csv", prompt_sensitivity(scored))
    (out / "expectations.md").write_text(expectations(scored), encoding="utf-8")
    manifest = {"boot_n": BOOT_N, "boot_seed": BOOT_SEED, "score_v3_sha256": sha256(__file__),
                "inputs": {p: {f: sha256(src / p / f) for f in ("calls.csv", "items.csv", "manifest.json")}
                           for p in V3_PHASES}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out}")


def main():
    ap = argparse.ArgumentParser(description="PILOT_02 nagy futtatás: pontozás.")
    ap.add_argument("phase", choices=V3_PHASES + ("joint",))
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    out = a.out or OUT / a.phase
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    if a.phase == "joint":
        score_joint(out)
    else:
        score_phase(a.phase, out)


if __name__ == "__main__":
    main()
