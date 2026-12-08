"""6.1. ábra (vázlat, 2026-12-08): a V1–V4 különbségtesztje forest plotként. Forrás: analysis/stats_v3/differences.csv
(stats_v3.py). Kimenet: analysis/figures_v4/abra_6_1_v4.{png,svg}; ha létezik, leáll. Stílus: figures_v3 (paletta, betű)."""
import csv, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figures_v3 as F

SRC = F.AN / "stats_v3" / "differences.csv"
OUT = F.AN / "figures_v4"
if (OUT / "abra_6_1_v4.png").exists():
    sys.exit("Leállás: az ábra már létezik")
LAB = {"V1": "V1: A-K − A-P", "V2": "V2: A-S, 180° − 0°", "V3a": "V3a: A-P, nehéz − könnyű",
       "V3b": "V3b: B-P, nehéz − könnyű", "V4": "V4: B-S − B-PC-2"}
rows = [r for r in csv.DictReader(open(SRC, encoding="utf-8")) if r["family"] == "V1–V4"]

def verdict(r):
    d, p = float(r["diff"]), float(r["p_holm"])
    if p >= 0.05: return "nem dönti el"
    return "megfelel" if d < 0 else "ellentétes"

def pfmt(p):
    p = float(p)
    return "p < 0,001" if p < 0.001 else f"p = {p:.2f}".replace(".", ",")

fig, ax = plt.subplots(figsize=(6.3, 2.9))
ax.grid(axis="x"); ax.grid(axis="y", visible=False)
n = len(rows)
for i, r in enumerate(rows):
    y = n - 1 - i
    d, lo, hi = float(r["diff"]), float(r["lo"]), float(r["hi"])
    ax.plot([lo, hi], [y, y], color=F.C[0], lw=2, solid_capstyle="round", zorder=2)
    ax.plot(d, y, "o", color=F.C[0], ms=7, mec="white", mew=1.2, zorder=3)
    ax.text(0.62, y, f"{verdict(r)}  ({pfmt(r['p_holm'])})", va="center", ha="left", fontsize=8, color=F.INK)
ax.axvline(0, color=F.INK2, lw=0.9, zorder=1)
ax.set_yticks(range(n)); ax.set_yticklabels([LAB[r["key"]] for r in reversed(rows)], fontsize=8)
ax.set_xlim(-0.6, 0.6)
ax.set_xticks([-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6])
ax.set_xticklabels(["−0,6", "−0,4", "−0,2", "0", "0,2", "0,4", "0,6"])
ax.set_xlabel("a pontosságok különbsége, 95%-os intervallummal\n← a várakozás iránya")
ax.set_ylim(-0.6, n - 0.4)
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
fig.subplots_adjust(right=0.72)
F.OUT = OUT
F.save(fig, "abra_6_1_v4")
