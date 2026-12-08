"""PILOT_02 – kompozíciós elemzés a nagy futtatáson (5.3 a dolgozatban).

Kérdés: a kombinált item (K) pontossága eléri-e azt, amit a két részfeladat (S: térbeli, P: fizikai) alapján
várnánk, ha a modell a két lépést egymástól függetlenül hajtaná végre?

Döntések (hallgató, 2026-11-29):
    D1 (c) két mutató:
        fő:        k(K) − k(S)·k(P)          k = 2·pontosság − 1 (kétopciós itemek: véletlenre korrigált)
        kiegészítő: p(K) − p(S)·p(P)          nyers pontosságok, a FlipSet módján (Wang et al. 2026)
    az előrejelzés a cellaátlagok szorzata (FlipSet-logika), nem a jelenetenkénti szorzatok átlaga;
    különbséget közlünk, arányt nem (az arány instabil, ha az előrejelzés 0 közelében van);
    a B irányt is számoljuk (B-S, B-P, B-K), padlóhatás-jelöléssel.
Címke: a spec v5 7. pontja tervezte, de az adat ismeretében számoljuk → „tervezett, utólag számolt”.

Bootstrap: jelenet × ismétlés, mint a score_v3.boot_ci (BOOT_N, BOOT_SEED a score.py-ból), de **párosítva**:
egy körben a jeleneteket egyszer húzzuk újra, és egy jelenet mindhárom típusa együtt kerül be (ugyanazon a
jeleneten a három válasz nem független). Az ismétlés-súlyok a három típusra közösek (az ismétlések felcserélhetők).
Percentilis intervallum (2,5% – 97,5%).

Bemenet:  analysis/score_v3/main_v3/calls.csv, analysis/score_v3/b_main_v3/calls.csv (csak variant = main)
Kimenet:  analysis/composition_v3/composition.csv, composition.md, manifest.json
Ha a kimeneti mappa létezik, leáll. Bájtra reprodukálható (nincs időbélyeg, rögzített seed).
Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával):  python composition_v3.py
"""
import csv
import json
import random
import sys
from collections import defaultdict

from run import PILOT
from score import BOOT_N, BOOT_SEED, sha256

SCORE = PILOT / "analysis" / "score_v3"
OUT = PILOT / "analysis" / "composition_v3"
DIRECTIONS = {                       # irány: (bemenet, S, P, K)
    "A": (SCORE / "main_v3" / "calls.csv", "A-S", "A-P", "A-K"),
    "B": (SCORE / "b_main_v3" / "calls.csv", "B-S", "B-P", "B-K"),
}
FLOOR_K = 0.2                        # ha k(S) vagy k(P) ez alatt van, a cella „padló” jelölést kap


def load(path, types):
    """calls.csv → {jelenet: {típus: [helyes-e, ismétlésenként]}}, szint jelenetenként.
    Csak a fő megfogalmazás; csak azok a jelenetek, ahol mindhárom típus megvan (a B-ben a jelenetek fele)."""
    reps = defaultdict(lambda: defaultdict(dict))
    level = {}
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["variant"] != "main" or row["type"] not in types:
                continue
            reps[row["group"]][row["type"]][int(row["rep"])] = int(row["correct"])
            level[row["group"]] = row["difficulty"]
    data = {}
    for g, by_type in reps.items():
        if set(by_type) != set(types):
            continue
        data[g] = {t: [by_type[t][r] for r in sorted(by_type[t])] for t in types}
    n_reps = {len(v) for g in data for v in data[g].values()}
    if len(n_reps) != 1:
        raise ValueError(f"{path}: eltérő ismétlésszám {n_reps}")
    return data, level


def metrics(acc_s, acc_p, acc_k):
    """A két mutató (és összetevőik) három pontosságból."""
    k_s, k_p, k_k = (2 * a - 1 for a in (acc_s, acc_p, acc_k))
    return {"pred_k": k_s * k_p, "obs_k": k_k, "diff_k": k_k - k_s * k_p,
            "pred_p": acc_s * acc_p, "obs_p": acc_k, "diff_p": acc_k - acc_s * acc_p}


def cell(data, groups, types):
    """Pontbecslés és párosított bootstrap-intervallum egy cellára (jelenetek egy halmaza)."""
    groups = sorted(groups)
    n_reps = len(data[groups[0]][types[0]])
    point_acc = [sum(sum(data[g][t]) for g in groups) / (len(groups) * n_reps) for t in types]
    point = metrics(*point_acc)

    rng = random.Random(BOOT_SEED)
    draws = defaultdict(list)
    for _ in range(BOOT_N):
        weight = [0] * n_reps                       # közös ismétlés-súlyok
        for r in rng.choices(range(n_reps), k=n_reps):
            weight[r] += 1
        picked = rng.choices(groups, k=len(groups))  # párosítás: egy jelenet mindhárom típusa együtt
        acc = [sum(sum(w * c for w, c in zip(weight, data[g][t])) for g in picked) / (len(picked) * n_reps)
               for t in types]
        for name, value in metrics(*acc).items():
            draws[name].append(value)
    ci = {}
    for name, values in draws.items():
        values.sort()
        ci[name] = (values[int(0.025 * BOOT_N)], values[int(0.975 * BOOT_N) - 1])
    k_s, k_p = (2 * a - 1 for a in point_acc[:2])
    return {"n_scenes": len(groups), "n_reps": n_reps,
            "acc_s": point_acc[0], "acc_p": point_acc[1], "acc_k": point_acc[2],
            **{name: point[name] for name in point},
            **{f"{name}_lo": ci[name][0] for name in ci}, **{f"{name}_hi": ci[name][1] for name in ci},
            "floor": "igen" if min(k_s, k_p) < FLOOR_K else "nem"}


def fmt(x):
    return f"{x:.3f}".replace(".", ",")


def main():
    if OUT.exists():
        sys.exit(f"{OUT} már létezik – nem írom felül")
    rows = []
    for direction, (path, *types) in DIRECTIONS.items():
        data, level = load(path, types)
        cells = defaultdict(list)
        for g in data:
            cells[level[g]].append(g)
        cells = dict(sorted(cells.items()))
        cells["összevont"] = list(data)
        for name, groups in cells.items():
            print(f"{direction} {name}: {len(groups)} jelenet …", file=sys.stderr)
            rows.append({"direction": direction, "level": name, **cell(data, groups, types)})

    OUT.mkdir(parents=True)
    with (OUT / "composition.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})

    lines = ["# Kompozíciós elemzés – composition_v3", "",
             "Fő mutató: k(K) − k(S)·k(P), k = 2·pontosság − 1. Kiegészítő: p(K) − p(S)·p(P) (FlipSet-módon).",
             "Az előrejelzés a cellaátlagok szorzata. Intervallum: 95%, párosított jelenet × ismétlés bootstrap.",
             "Negatív különbség: a kombinált item az előrejelzés alatt. Tervezett (spec v5 7.), utólag számolt; leíró.",
             f"Padló: k(S) vagy k(P) < {FLOOR_K} – ott az előrejelzés 0 közelében van, a különbség nem informatív.", "",
             "| irány | szint | n jelenet | p(S) | p(P) | p(K) | előrejelzett k | megfigyelt k | különbség k (95% CI) "
             "| különbség p (95% CI) | padló |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['direction']} | {r['level']} | {r['n_scenes']} | {fmt(r['acc_s'])} | {fmt(r['acc_p'])} "
                     f"| {fmt(r['acc_k'])} | {fmt(r['pred_k'])} | {fmt(r['obs_k'])} "
                     f"| {fmt(r['diff_k'])} ({fmt(r['diff_k_lo'])} – {fmt(r['diff_k_hi'])}) "
                     f"| {fmt(r['diff_p'])} ({fmt(r['diff_p_lo'])} – {fmt(r['diff_p_hi'])}) | {r['floor']} |")
    (OUT / "composition.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {"script_sha256": sha256(__file__), "boot_n": BOOT_N, "boot_seed": BOOT_SEED, "floor_k": FLOOR_K,
                "inputs": {d: {"path": str(p.relative_to(PILOT)), "sha256": sha256(p)}
                           for d, (p, *_) in DIRECTIONS.items()}}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"kész: {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
