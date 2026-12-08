"""PILOT_02 – ábra a leképezés-ellenőrzés eredményéből (mapping_v3): a rossz válaszok kategóriajelöltjei.

Döntés (hallgató, 2026-11-29): D5 (a) – ez az ábra kerül a főszövegbe a 10-es mintás 5.7 helyett (az a függelékbe).
Forma: mint a figures_v3: vízszintes, 100%-ra halmozott oszlop; a közös kódok színe megegyezik az 5.7-ével
(FIGURE narancs, FRAME sárga, PHYS türkiz, egyéb sötétzöld), a „nem eldönthető” szürke. Oszloponként az n kiírva.
Bemenet: analysis/mapping_v3/calls.csv. Kimenet: analysis/figures_mapping_v3/abra_5_7_uj.png/.svg, manifest.json.
Ha a kimenet létezik, leáll. Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával): python figures_mapping_v3.py
"""
import csv
import json
import sys
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from run import PILOT  # noqa: E402
from score import sha256  # noqa: E402

SRC = PILOT / "analysis" / "mapping_v3" / "calls.csv"
OUT = PILOT / "analysis" / "figures_mapping_v3"
INK, INK2, GRID = "#191919", "#666666", "#e3e3e3"
CATS = [("FIGURE", "FIGURE – a bábu iránya", "#f47230"), ("FRAME", "FRAME – a nézőpont átfordítása", "#f2a600"),
        ("PHYS", "PHYS – a dőlés iránya", "#00b894"), ("egyéb", "egyéb – minden kimondott lépés helyes", "#008a17"),
        ("nem eldönthető", "nem eldönthető", "#bdbdbd")]
DARK = {"#008a17"}
ROWS = [("A-S", 0), ("A-S", 1), ("A-K", 0), ("A-K", 1), ("A-S-trap", 0), ("A-S-trap", 1), ("A-K-trap", 0), ("A-K-trap", 1)]

plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "axes.axisbelow": True, "svg.hashsalt": "pilot02", "svg.fonttype": "none"})


def main():
    if OUT.exists():
        sys.exit(f"{OUT} már létezik – nem írom felül")
    rows = [r for r in csv.DictReader(SRC.open(encoding="utf-8")) if r["correct"] == "0"]
    labels, shares, ns = [], [], []
    for qtype, fc in ROWS:
        sel = [r for r in rows if r["type"] == qtype and r["faces_camera"] == str(fc)]
        c = Counter(r["category"] for r in sel)
        labels.append(f"{qtype} – {'a kamera felé néz' if fc else 'háttal a kamerának'}")
        shares.append([c[k] / len(sel) for k, _, _ in CATS])
        ns.append(len(sel))

    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    left = [0.0] * len(ROWS)
    for i, (_, lab, col) in enumerate(CATS):
        vals = [s[i] for s in shares]
        ax.barh(range(len(ROWS)), vals, left=left, color=col, edgecolor="white", linewidth=1.5, height=0.7, label=lab)
        for y, (l, v) in enumerate(zip(left, vals)):
            if v >= 0.08:
                ax.text(l + v / 2, y, f"{v * 100:.0f}%", ha="center", va="center", fontsize=7,
                        color="white" if col in DARK else INK)
        left = [l + v for l, v in zip(left, vals)]
    for y, n in enumerate(ns):
        ax.text(1.01, y, f"n = {n}", va="center", ha="left", fontsize=7.5, color=INK2)
    ax.set_yticks(range(len(ROWS)))
    ax.set_yticklabels(labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v * 100:.0f}%"))
    ax.set_xlabel("a rossz válaszok aránya (minden rossz válasz, fő megfogalmazás)")
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, fontsize=7.5)
    fig.tight_layout()
    OUT.mkdir(parents=True)
    fig.savefig(OUT / "abra_5_7_uj.png", dpi=300, metadata={"Software": None})
    fig.savefig(OUT / "abra_5_7_uj.svg", metadata={"Date": None})
    (OUT / "manifest.json").write_text(json.dumps({"script_sha256": sha256(__file__), "input": str(SRC.relative_to(PILOT)),
                                                   "input_sha256": sha256(SRC)}, indent=1) + "\n", encoding="utf-8")
    print(f"kész: {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
