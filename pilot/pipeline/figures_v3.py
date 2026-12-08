"""PILOT_02 – a dolgozat 5. fejezetének ábrái (5.1–5.7) a meglévő kimenetekből. Új számítás nincs: csak olvas.

Döntés (hallgató, 2026-11-29): D3 (a) – matplotlib, egy script, PNG (300 dpi) + SVG; a hallgató Wordben újra is
elkészítheti őket, az adat ábránként a forrás-CSV-ben van.

Ábrák (forrás):
    5.1 A irány: pontosság típus × szint                      score_v3/main_v3/summary.csv
    5.2 kompozíció: különbség (megfigyelt − előrejelzett)    composition_v3/composition.csv
    5.3 csalik hatása (0 vs. 1 csali)                         score_v3/main_v3/factors.csv
    5.4 a bábu iránya (0° vs. 180°) szintenként               score_v3/main_v3/factors_cross.csv
    5.5 csapdakör: toward / away                              score_v3/trap_v3/factors.csv
    5.6 B irány                                               score_v3/b_main_v3, b_pc_v3 summary.csv
    5.7 hibakódok típusonként                                 error_codes_v3/codes_v3.csv

Forma (dataviz-útmutató): pont + 95%-os intervallum (nem oszlop, mert a pontosság nem nulláról induló mennyiség);
legfeljebb 3 szín ábránként a referenciapaletta első slotjaiból, mindig ugyanabban a sorrendben; másodlagos kódolás
jelölőalakkal (fekete-fehér nyomtatásra); halvány rács; a véletlenszint szaggatott vonallal; tizedesvessző.
Kimenet: analysis/figures_v3/ (abra_5_X.png, .svg, manifest.json). Ha létezik, leáll.
Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával):  python figures_v3.py
"""
import csv
import json
import sys
from collections import Counter, defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from run import PILOT  # noqa: E402
from score import sha256  # noqa: E402

AN = PILOT / "analysis"
SC = AN / "score_v3"
OUT = AN / "figures_v3"
MODEL = "muse-glimmer:30b low"

# referenciapaletta (dataviz references/palette.md, light), fix sorrend
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
MARK = ["o", "s", "D"]
INK, INK2, GRID = "#191919", "#666666", "#e3e3e3"
DARK = {"#257de0", "#008a17"}       # ezeken fehér a szám (kontraszt)
LEVEL = {"easy": "könnyű", "hard": "nehéz", "l3": "l3", "összevont": "összevont"}
SOURCES = []

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
    "axes.axisbelow": True, "svg.hashsalt": "pilot02", "svg.fonttype": "none", "figure.dpi": 100,
})
COMMA = FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ","))


def read(path):
    SOURCES.append(path)
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ci_err(rows, key="accuracy", lo="ci_low", hi="ci_high"):
    y = [float(r[key]) for r in rows]
    return y, [[a - float(r[lo]) for a, r in zip(y, rows)], [float(r[hi]) - a for a, r in zip(y, rows)]]


def dots(ax, groups, series, get, chance=0.5, ylim=(0.0, 1.03), ylabel="pontosság"):
    """Csoportosított pont + intervallum ábra. series: [(címke, kulcs)], get(csoport, kulcs) → sor vagy None."""
    width = 0.22 if len(series) > 2 else 0.18
    for i, (label, key) in enumerate(series):
        xs, rows = [], []
        for j, g in enumerate(groups):
            r = get(g, key)
            if r is not None:
                xs.append(j + (i - (len(series) - 1) / 2) * width)
                rows.append(r)
        y, err = ci_err(rows)
        ax.errorbar(xs, y, yerr=err, fmt=MARK[i], color=C[i], ms=6, mec="white", mew=1.2, elinewidth=1.6,
                    capsize=0, label=label, zorder=3)
    if chance is not None:
        ax.axhline(chance, color=INK2, lw=0.9, ls=(0, (4, 3)), zorder=1)
        ax.text(len(groups) - 0.5, chance, " véletlen", va="center", ha="left", fontsize=8, color=INK2)
    ax.set_xticks(range(len(groups)))
    ax.set_xlim(-0.5, len(groups) - 0.5)
    ax.set_ylim(*ylim)
    ax.yaxis.set_major_formatter(COMMA)
    ax.set_ylabel(ylabel)


def save(fig, name):
    fig.tight_layout()
    for ext in ("png", "svg"):
        kw = {"dpi": 300} if ext == "png" else {"metadata": {"Date": None}}
        if ext == "png":
            kw["metadata"] = {"Software": None}
        fig.savefig(OUT / f"{name}.{ext}", **kw)
    plt.close(fig)
    print(f"  {name}", file=sys.stderr)


def fig_5_1():
    rows = [r for r in read(SC / "main_v3" / "summary.csv") if r["model"] == MODEL and r["variant"] == "main"]
    idx = {(r["type"], r["difficulty"]): r for r in rows}
    groups = ["easy", "hard", "l3", "összevont"]
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    dots(ax, groups, [("A-S (térbeli)", "A-S"), ("A-P (fizikai)", "A-P"), ("A-K (kombinált)", "A-K")],
         lambda g, t: idx.get((t, g)))
    ax.set_xticklabels([LEVEL[g] for g in groups])
    ax.legend(loc="lower left", ncol=3, fontsize=8)
    save(fig, "abra_5_1")


def fig_5_2():
    rows = [r for r in read(AN / "composition_v3" / "composition.csv") if r["direction"] == "A"]
    idx = {r["level"]: r for r in rows}
    groups = ["easy", "hard", "l3", "összevont"]
    fig, ax = plt.subplots(figsize=(6.0, 3.0))
    for i, (label, key) in enumerate([("korrigált (k)", "diff_k"), ("nyers (p), FlipSet-módon", "diff_p")]):
        xs = [j + (i - 0.5) * 0.2 for j in range(len(groups))]
        sel = [idx[g] for g in groups]
        y, err = ci_err(sel, key, f"{key}_lo", f"{key}_hi")
        ax.errorbar(xs, y, yerr=err, fmt=MARK[i], color=C[i], ms=6, mec="white", mew=1.2, elinewidth=1.6,
                    capsize=0, label=label, zorder=3)
    ax.axhline(0, color=INK2, lw=0.9, zorder=1)
    ax.text(len(groups) - 0.5, 0, " előrejelzés", va="center", ha="left", fontsize=8, color=INK2)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([LEVEL[g] for g in groups])
    ax.set_xlim(-0.5, len(groups) - 0.5)
    ax.yaxis.set_major_formatter(COMMA)
    ax.set_ylabel("megfigyelt − előrejelzett")
    ax.legend(loc="upper right", fontsize=8)
    save(fig, "abra_5_2")


def fig_5_3():
    rows = [r for r in read(SC / "main_v3" / "factors.csv")
            if r["model"] == MODEL and r["variant"] == "main" and r["factor"] == "decoys"]
    idx = {(r["type"], r["value"]): r for r in rows}
    groups = ["A-S", "A-P", "A-P-o", "A-K"]
    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    dots(ax, groups, [("nincs csali", "0"), ("1 csali", "1")], lambda g, v: idx.get((g, v)))
    ax.set_xticklabels(groups)
    ax.legend(loc="lower left", ncol=2, fontsize=8)
    save(fig, "abra_5_3")


def fig_5_4():
    rows = [r for r in read(SC / "main_v3" / "factors_cross.csv")
            if r["model"] == MODEL and r["variant"] == "main" and r["factor"] == "difficulty × figure_base × facing"]
    idx = {(r["type"], *r["value"].split(" × ")[:2]): r for r in rows}
    groups = ["easy", "hard", "l3"]
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.9), sharey=True)
    for ax, t in zip(axes, ["A-S", "A-K"]):
        dots(ax, groups, [("0° (háttal a kamerának)", "0"), ("180° (szemben a kamerával)", "180")],
             lambda g, b: idx.get((t, g, b)), ylabel="pontosság" if t == "A-S" else "")
        ax.set_xticklabels([LEVEL[g] for g in groups])
        ax.set_title(t, fontsize=9, loc="left")
    axes[0].legend(loc="lower left", fontsize=8)
    save(fig, "abra_5_4")


def fig_5_5():
    rows = [r for r in read(SC / "trap_v3" / "factors.csv")
            if r["model"] == MODEL and r["variant"] == "main" and r["factor"] == "facing"]
    idx = {(r["type"], r["value"]): r for r in rows}
    groups = ["A-S-trap", "A-K-trap", "A-P-trap", "A-P-o-trap", "A-PC-facing"]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    dots(ax, groups, [("a premissza igaz (toward)", "toward"), ("a premissza hamis (away)", "away")],
         lambda g, v: idx.get((g, v)))
    ax.set_xticklabels(groups, fontsize=8)
    ax.legend(loc="lower left", ncol=2, fontsize=8, bbox_to_anchor=(0, 1.0))
    save(fig, "abra_5_5")


def fig_5_6():
    rows = [r for r in read(SC / "b_main_v3" / "summary.csv") + read(SC / "b_pc_v3" / "summary.csv")
            if r["model"] == MODEL and r["variant"] == "main"]
    idx = {(r["type"], r["difficulty"]): r for r in rows}
    groups = ["B-PC-2", "B-S", "B-P", "B-K"]
    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    dots(ax, groups, [("könnyű", "easy"), ("nehéz", "hard"), ("összevont", "összevont")],
         lambda g, d: idx.get((g, d)))
    ax.set_xticklabels(groups)
    ax.legend(loc="lower left", ncol=3, fontsize=8)
    save(fig, "abra_5_6")


def fig_5_7():
    rows = read(AN / "error_codes_v3" / "codes_v3.csv")
    count = defaultdict(Counter)
    for r in rows:
        count[r["type"]][r["primary"]] += 1
    # a kódok a kiírás kategóriái szerint csoportosítva: percepciós | tudásalapú | reasoning
    codes = [("SCENE", "SCENE (percepciós)"), ("FIGURE", "FIGURE (percepciós)"), ("PHYS", "PHYS (tudásalapú)"),
             ("FRAME", "FRAME (reasoning)"), ("ROT", "ROT (reasoning)"), ("GUESS", "GUESS (reasoning)")]
    types = ["A-PC-figure", "A-S", "A-P", "A-P-o", "A-K", "A-S-trap", "A-K-trap", "A-PC-facing", "B-S", "B-P", "B-K"]
    unknown = {c for t in count for c in count[t]} - {c for c, _ in codes}
    if unknown:
        raise ValueError(f"ismeretlen kód: {unknown}")
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    left = [0] * len(types)
    for i, (code, label) in enumerate(codes):
        vals = [count[t][code] for t in types]
        ax.barh(range(len(types)), vals, left=left, color=C[i], edgecolor="white", linewidth=1.5, height=0.7,
                label=label)
        for y, (l, v) in enumerate(zip(left, vals)):
            if v >= 2:
                ax.text(l + v / 2, y, str(v), ha="center", va="center", fontsize=7,
                        color="white" if C[i] in DARK else INK)
        left = [l + v for l, v in zip(left, vals)]
    ax.set_yticks(range(len(types)))
    ax.set_yticklabels(types, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 10)
    ax.set_xlabel("kódolt rossz válaszok száma (típusonként 10)")
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, fontsize=7.5)
    save(fig, "abra_5_7")


def main():
    if OUT.exists():
        sys.exit(f"{OUT} már létezik – nem írom felül")
    OUT.mkdir(parents=True)
    for f in (fig_5_1, fig_5_2, fig_5_3, fig_5_4, fig_5_5, fig_5_6, fig_5_7):
        f()
    manifest = {"script_sha256": sha256(__file__), "matplotlib": matplotlib.__version__,
                "inputs": {str(p.relative_to(PILOT)): sha256(p) for p in sorted(set(SOURCES))}}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"kész: {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
