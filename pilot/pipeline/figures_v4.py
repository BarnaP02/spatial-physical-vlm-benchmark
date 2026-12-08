"""PILOT_02 – az 5. fejezet ábrái magyar elnevezésekkel (2026-12-08). Adat és forma azonos a figures_v3-mal.

Ok: a konzulens kommentjei (2026-12-06, #54, #55, #61, #70, #78, #83): angol és magyar ne keveredjen. Hallgatói döntés:
easy/hard/l3 → könnyű/nehéz/elágazó; csali → becsapós toronyszint; hibakódok magyarul; reasoning → következtetési;
-trap → -csapda, A-PC-facing → A-PC-irány, A-PC-figure → A-PC-bábu.
Az 5.1, 5.2, 5.4 a figures_v3 függvényeivel készül (csak a szintcímke változik); az 5.3, 5.5, 5.7 és a leképezés-ábra
(5.7_uj) feliratai itt. Az 5.6-on nincs érintett felirat, nem készül újra.
Kimenet: analysis/figures_v4/ (abra_5_X_v4.png, .svg, manifest.json). Ha létezik, leáll.
Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával): python figures_v4.py
"""
import csv
import json
import sys
from collections import Counter, defaultdict

import figures_v3 as F
from figures_v3 import plt, matplotlib, FuncFormatter, C, INK, INK2, GRID, DARK
from score import sha256

F.OUT = F.AN / "figures_v4"
F.LEVEL = {"easy": "könnyű", "hard": "nehéz", "l3": "elágazó", "összevont": "összevont"}
CODE = {"SCENE": "JELENET", "FIGURE": "BÁBU", "PHYS": "FIZ", "FRAME": "NÉZŐPONT", "ROT": "FORG", "GUESS": "TIPP",
        "OTHER": "EGYÉB"}


def tl(t):
    """Itemtípus-címke magyarul."""
    return (t.replace("-trap", "-csapda").replace("A-PC-facing", "A-PC-irány").replace("A-PC-figure", "A-PC-bábu")
             .replace("A-PC-cube", "A-PC-kocka"))


def save(fig, name):
    F.save(fig, name + "_v4")


def fig_5_3():
    rows = [r for r in F.read(F.SC / "main_v3" / "factors.csv")
            if r["model"] == F.MODEL and r["variant"] == "main" and r["factor"] == "decoys"]
    idx = {(r["type"], r["value"]): r for r in rows}
    groups = ["A-S", "A-P", "A-P-o", "A-K"]
    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    F.dots(ax, groups, [("nincs becsapós toronyszint", "0"), ("1 becsapós toronyszint", "1")], lambda g, v: idx.get((g, v)))
    ax.set_xticklabels(groups)
    ax.legend(loc="lower left", ncol=2, fontsize=8)
    save(fig, "abra_5_3")


def fig_5_5():   # a figures_trap_v3 (abra_5_5_uj) feliratai, magyar típusnevekkel
    rows = [r for r in F.read(F.SC / "trap_v3" / "factors.csv")
            if r["model"] == F.MODEL and r["variant"] == "main" and r["factor"] == "facing"]
    idx = {(r["type"], r["value"]): r for r in rows}
    groups = ["A-S-trap", "A-K-trap", "A-P-trap", "A-P-o-trap", "A-PC-facing"]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    F.dots(ax, groups, [("a torony felé néz", "toward"), ("háttal ül a toronynak", "away")], lambda g, v: idx.get((g, v)))
    ax.set_xticklabels([tl(g) for g in groups], fontsize=8)
    ax.legend(loc="lower left", ncol=2, fontsize=8, bbox_to_anchor=(0, 1.0))
    save(fig, "abra_5_5")


def fig_5_7():
    rows = F.read(F.AN / "error_codes_v3" / "codes_v3.csv")
    count = defaultdict(Counter)
    for r in rows:
        count[r["type"]][r["primary"]] += 1
    cat = {"SCENE": "percepciós", "FIGURE": "percepciós", "PHYS": "tudásalapú", "FRAME": "következtetési",
           "ROT": "következtetési", "GUESS": "következtetési"}
    codes = [(c, f"{CODE[c]} ({cat[c]})") for c in ("SCENE", "FIGURE", "PHYS", "FRAME", "ROT", "GUESS")]
    types = ["A-PC-figure", "A-S", "A-P", "A-P-o", "A-K", "A-S-trap", "A-K-trap", "A-PC-facing", "B-S", "B-P", "B-K"]
    unknown = {c for t in count for c in count[t]} - {c for c, _ in codes}
    if unknown:
        raise ValueError(f"ismeretlen kód: {unknown}")
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    left = [0] * len(types)
    for i, (code, label) in enumerate(codes):
        vals = [count[t][code] for t in types]
        ax.barh(range(len(types)), vals, left=left, color=C[i], edgecolor="white", linewidth=1.5, height=0.7, label=label)
        for y, (l, v) in enumerate(zip(left, vals)):
            if v >= 2:
                ax.text(l + v / 2, y, str(v), ha="center", va="center", fontsize=7, color="white" if C[i] in DARK else INK)
        left = [l + v for l, v in zip(left, vals)]
    ax.set_yticks(range(len(types)))
    ax.set_yticklabels([tl(t) for t in types], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 10)
    ax.set_xlabel("kódolt rossz válaszok száma (típusonként 10)")
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, fontsize=7.5)
    save(fig, "abra_5_7")


def fig_5_7_uj():   # a figures_mapping_v3 ábrája magyar kódokkal
    src = F.PILOT / "analysis" / "mapping_v3" / "calls.csv"
    F.SOURCES.append(src)
    cats = [("FIGURE", "BÁBU – a bábu iránya", "#f47230"), ("FRAME", "NÉZŐPONT – a nézőpont átfordítása", "#f2a600"),
            ("PHYS", "FIZ – a dőlés iránya", "#00b894"), ("egyéb", "egyéb – minden kimondott lépés helyes", "#008a17"),
            ("nem eldönthető", "nem eldönthető", "#bdbdbd")]
    dark = {"#008a17"}
    order = [("A-S", 0), ("A-S", 1), ("A-K", 0), ("A-K", 1), ("A-S-trap", 0), ("A-S-trap", 1), ("A-K-trap", 0), ("A-K-trap", 1)]
    rows = [r for r in csv.DictReader(src.open(encoding="utf-8")) if r["correct"] == "0"]
    labels, shares, ns = [], [], []
    for qtype, fc in order:
        sel = [r for r in rows if r["type"] == qtype and r["faces_camera"] == str(fc)]
        c = Counter(r["category"] for r in sel)
        labels.append(f"{tl(qtype)} – {'a kamera felé néz' if fc else 'háttal a kamerának'}")
        shares.append([c[k] / len(sel) for k, _, _ in cats])
        ns.append(len(sel))
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    ax.grid(False)
    left = [0.0] * len(order)
    for i, (_, lab, col) in enumerate(cats):
        vals = [s[i] for s in shares]
        ax.barh(range(len(order)), vals, left=left, color=col, edgecolor="white", linewidth=1.5, height=0.7, label=lab)
        for y, (l, v) in enumerate(zip(left, vals)):
            if v >= 0.08:
                ax.text(l + v / 2, y, f"{v * 100:.0f}%", ha="center", va="center", fontsize=7, color="white" if col in dark else INK)
        left = [l + v for l, v in zip(left, vals)]
    for y, n in enumerate(ns):
        ax.text(1.01, y, f"n = {n}", va="center", ha="left", fontsize=7.5, color=INK2)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v * 100:.0f}%"))
    ax.set_xlabel("a rossz válaszok aránya (minden rossz válasz, fő megfogalmazás)")
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, fontsize=7.5)
    save(fig, "abra_5_7_uj")


def main():
    if F.OUT.exists():
        sys.exit(f"{F.OUT} már létezik – nem írom felül")
    F.OUT.mkdir(parents=True)
    _save = F.save
    F.save = lambda fig, name: _save(fig, name + "_v4")      # az 5.1, 5.2, 5.4 is _v4 néven
    for f in (F.fig_5_1, F.fig_5_2, F.fig_5_4):
        f()
    F.save = _save
    for f in (fig_5_3, fig_5_5, fig_5_7, fig_5_7_uj):
        f()
    manifest = {"script_sha256": sha256(__file__), "figures_v3_sha256": sha256(F.__file__), "matplotlib": matplotlib.__version__,
                "inputs": {str(p.relative_to(F.PILOT)): sha256(p) for p in sorted(set(F.SOURCES))}}
    (F.OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"kész: {F.OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
