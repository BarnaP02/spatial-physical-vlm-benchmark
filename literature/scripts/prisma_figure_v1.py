"""A 2.1. ábra: PRISMA-szerű folyamatábra a szisztematikus keresésről (2026-12-02).

A számokat nem kézzel írjuk be: a script a végső adatfájlokból számolja újra őket.
  data/candidates.csv     egyedi rekordok (azonosító, DOI, normalizált cím szerinti dedup után), found_via oszlop
  data/dedup_fuzzy_v1.csv kézzel ellenőrzött címváltozat-duplikátumok (ezeket kihagyjuk)
  data/triage.csv         rekordonként a végső döntés (triaged_by: script / claude; relevance: bent / talán / kint)
Kimenet: outputs/prisma_abra_v1/ (abra_2_1.png 300 dpi, abra_2_1.svg, prisma_szamok_v1.csv). Ha létezik, leáll.
Futtatás: pilot/.venv/bin/python literature/scripts/prisma_figure_v1.py
"""
import csv
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

LIT = Path(__file__).resolve().parents[1]
DATA = LIT / "data"
OUT = LIT / "outputs" / "prisma_abra_v1"
if OUT.exists():
    sys.exit(f"létezik: {OUT}")

csv.field_size_limit(10**9)          # a candidates.csv absztraktjai hosszúak


def rows(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --- számolás ---------------------------------------------------------------
cand = rows("candidates.csv")
dups = {r["duplicate_id"] for r in rows("dedup_fuzzy_v1.csv")}
tri = {r["id"]: r for r in rows("triage.csv")}

n_all = len(cand)                                   # 12 427
kept = [r for r in cand if r["id"] not in dups]
n_kept = len(kept)                                  # 12 386
assert n_all - n_kept == len(dups)
assert all(r["id"] in tri for r in kept), "van rekord döntés nélkül"

# megtalálási út; egy rekordot több út is megtalálhatott, ezért ezek összege több, mint a rekordszám
routes = Counter()
for r in cand:
    via = set(r["found_via"].split(";"))
    routes["keresés"] += "keresés" in via
    routes["snowball"] += any(v.startswith("snowball") for v in via)
    routes["awesome"] += "awesome-lista" in via
    routes["gap"] += "gap-ellenőrzés" in via
    routes["scholar"] += "scholar-ellenőrzés" in via

dec = Counter((tri[r["id"]]["triaged_by"], tri[r["id"]]["relevance"]) for r in kept)
assert set(dec) <= {("script", "kint"), ("claude", "kint"), ("claude", "talán"), ("claude", "bent")}, dec
n_script = dec["script", "kint"]                    # 5 114
n_abs = n_kept - n_script                           # 7 272
n_out, n_maybe, n_in = dec["claude", "kint"], dec["claude", "talán"], dec["claude", "bent"]
assert n_out + n_maybe + n_in == n_abs
reasons = Counter(tri[r["id"]]["exclusion_reason"] for r in kept if tri[r["id"]]["triaged_by"] == "script")
assert sum(reasons.values()) == n_script

# a script kizárási okai magyar, rövid felirattal (a kulcs a triage.csv szövege)
REASON = {
    "script-R1: gyenge témajel": "gyenge témajel",
    "script: nincs vizuális/multimodális jel": "nincs vizuális/multimodális jel",
    "script: nincs térbeli/fizikai/affordance jel": "nincs térbeli/fizikai/affordance jel",
    "script-R2: nincs absztrakt, nincs címjel": "nincs absztrakt és címjel",
    "script: se vizuális/multimodális, se tématerm": "se vizuális, se témajel",
    "script: időablakon kívül, témajel nélkül": "időablakon kívül",
}
assert set(reasons) <= set(REASON), set(reasons) - set(REASON)


def hu(n):
    """Magyar ezres tagolás nem törő szóközzel: 12386 -> 12 386."""
    return f"{n:,}".replace(",", " ")


# --- rajz -------------------------------------------------------------------
# A dobozok mérete a szövegből adódik: kiírjuk a szöveget, megmérjük, és köré rajzoljuk a keretet.
INK, INK2, FILL = "#191919", "#666666", "#e8f1fc"
plt.rcParams.update({"font.size": 7.5, "text.color": INK, "svg.fonttype": "none", "svg.hashsalt": "prisma"})
fig, ax = plt.subplots(figsize=(6.3, 7.4))
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")
R = fig.canvas.get_renderer()
PAD = 1.6                            # belső margó, adategységben


def height(t):
    """A szövegobjektum magassága adategységben."""
    bb = t.get_window_extent(R).transformed(ax.transData.inverted())
    return bb.height


def box(x, top, w, title, body="", fill="white", align="left"):
    """Doboz bal felső sarka (x, top), szélessége w; a magasság a szövegből jön. Visszaadja az alját."""
    tx = x + PAD if align == "left" else x + w / 2
    t1 = ax.text(tx, top - PAD, title, ha=align, va="top", fontweight="bold")
    h = height(t1)
    if body:
        t2 = ax.text(tx, top - PAD - h - 1.0, body, ha=align, va="top", linespacing=1.4)
        h += 1.0 + height(t2)
    bottom = top - h - 2 * PAD
    ax.add_patch(FancyBboxPatch((x, bottom), w, top - bottom, boxstyle="round,pad=0,rounding_size=1.0",
                                fc=fill, ec=INK2, lw=0.8))
    return bottom


def arrow(x0, y0, x1, y1):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8, mutation_scale=9))


MX, MW = 0, 50                       # a fő oszlop
SX, SW = 55, 45                      # az oldalsó (kizárt) oszlop
mid = MX + MW / 2
GAP = 5                              # függőleges hely a dobozok között (a nyílnak)

# 1. azonosítás
y = box(MX, 100, MW, "Azonosítás (megtalálási út*)",
        f"kulcsszó-keresés (arXiv, OpenAlex): {hu(routes['keresés'])}\n"
        f"hivatkozáskövetés (2 kör): {hu(routes['snowball'])}\n"
        f"Awesome-listák (5): {hu(routes['awesome'])}\n"
        f"célzott hiány-keresések: {hu(routes['gap'])}\n"
        f"Google Scholar-ellenőrzés: {hu(routes['scholar'])}")
arrow(mid, y, mid, y - GAP)

# 2. egyedi rekordok, oldalt a címváltozat-duplikátumok
top = y - GAP
y = box(MX, top, MW, f"Egyedi rekord: {hu(n_all)}", "azonosító, DOI és normalizált cím szerint")
ys = box(SX, top, SW, f"Címváltozat-duplikátum: {hu(len(dups))}", "kézi ellenőrzéssel eltávolítva")
arrow(MX + MW, (top + y) / 2, SX, (top + ys) / 2)
arrow(mid, y, mid, y - GAP)

# 3. script-szűrés, oldalt a kizárási okok
top = y - GAP
y = box(MX, top, MW, f"Szabályalapú szűrés: {hu(n_kept)}", "cím és absztrakt alapján, scripttel")
order = [k for k in REASON if k in reasons]
ys = box(SX, top, SW, f"Kizárva (script): {hu(n_script)}",
         "\n".join(f"{REASON[k]}: {hu(reasons[k])}" for k in order))
arrow(MX + MW, (top + y) / 2, SX, (top + y) / 2)
arrow(mid, y, mid, min(y, ys) - GAP)

# 4. absztrakt-szűrés, oldalt a kizártak
top = min(y, ys) - GAP
y = box(MX, top, MW, f"Absztrakt alapú szűrés: {hu(n_abs)}", "nagy nyelvi modell (Claude),\nkét vak mintán validálva")
ys = box(SX, top, SW, f"Kizárva (kint): {hu(n_out)}")
arrow(MX + MW, (top + ys) / 2, SX, (top + ys) / 2)
arrow(MX + MW * 0.25, y, MX + MW * 0.25, y - GAP)
arrow(MX + MW * 0.75, y, MX + MW * 0.75, y - GAP)

# 5. eredmény
top = y - GAP
y = box(MX, top, MW / 2 - 1, "Releváns (bent)", hu(n_in), fill=FILL, align="center")
box(MX + MW / 2 + 1, top, MW / 2 - 1, "Talán", hu(n_maybe), align="center")

ax.text(MX, y - 3, "* Egy rekordot több út is megtalálhatott, ezért a sorok összege több a rekordszámnál.",
        ha="left", va="top", fontsize=7, color=INK2)

OUT.mkdir(parents=True)
fig.savefig(OUT / "abra_2_1.png", dpi=300, bbox_inches="tight", metadata={"Software": None})
fig.savefig(OUT / "abra_2_1.svg", bbox_inches="tight", metadata={"Date": None})
plt.close(fig)

# a számok külön fájlba is, hogy a szöveg és a ledger ezekre hivatkozhasson
nums = [("egyedi rekord (dedup után)", n_all), ("címváltozat-duplikátum", len(dups)),
        ("vizsgált rekord", n_kept), ("kizárva: script", n_script), ("absztrakt alapú szűrés", n_abs),
        ("kint (absztrakt)", n_out), ("talán", n_maybe), ("bent", n_in)]
nums += [(f"út: {k}", v) for k, v in routes.items()]
nums += [(f"script-ok: {REASON[k]}", reasons[k]) for k in order]
with open(OUT / "prisma_szamok_v1.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["mutató", "érték"])
    w.writerows(nums)
for k, v in nums:
    print(f"{k:45s} {v}")
