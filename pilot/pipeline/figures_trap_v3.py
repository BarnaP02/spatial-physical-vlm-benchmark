"""Az 5.5 ábra javított feliratokkal (2026-11-30). Ugyanaz az adat és forma, mint figures_v3.fig_5_5.

Ok: a csapdakör bevezetője semleges („may or may not be facing the tower”), ezért a „premissza igaz / hamis”
felirat téves volt. Új felirat: a bábu a torony felé néz / háttal ül a toronynak.
Kimenet: analysis/figures_trap_v3/ (abra_5_5_uj.png, .svg). Ha létezik, leáll.
"""
import sys

import figures_v3 as F

F.OUT = F.AN / "figures_trap_v3"
if F.OUT.exists():
    sys.exit(f"létezik: {F.OUT}")
F.OUT.mkdir()
rows = [r for r in F.read(F.SC / "trap_v3" / "factors.csv")
        if r["model"] == F.MODEL and r["variant"] == "main" and r["factor"] == "facing"]
idx = {(r["type"], r["value"]): r for r in rows}
groups = ["A-S-trap", "A-K-trap", "A-P-trap", "A-P-o-trap", "A-PC-facing"]
fig, ax = F.plt.subplots(figsize=(6.2, 3.0))
F.dots(ax, groups, [("a torony felé néz", "toward"), ("háttal ül a toronynak", "away")], lambda g, v: idx.get((g, v)))
ax.set_xticklabels(groups, fontsize=8)
ax.legend(loc="lower left", ncol=2, fontsize=8, bbox_to_anchor=(0, 1.0))
F.save(fig, "abra_5_5_uj")
