#!/usr/bin/env python3
"""Kézi (absztrakt-alapú) triázs segédeszköz.

  show [--n 60] [--chars 700]   a következő, még döntés nélküli jelöltek prioritási sorrendben
  add                            döntések stdin-ről: `id|b/t/k|tags|megjegyzés` soronként
                                 tags: s=spatial p=physical a=affordance e=embodied c=combined (vesszővel)
  progress                       hol tartunk

A döntések a data/triage_manual.csv-be kerülnek (append-only), triaged_by = claude.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import harvest as h  # noqa: E402

MANUAL = h.DATA / "triage_manual.csv"
COLS = ["id", "relevance", "category_tags", "exclusion_reason", "triaged_by", "note"]
REL = {"b": "bent", "t": "talán", "k": "kint"}
TAG = {"s": "spatial", "p": "physical", "a": "affordance", "e": "embodied", "c": "combined"}


def pending():
    cands = {c["id"]: c for c in h.read_csv(h.DATA / "candidates.csv")}
    done = {r["id"] for r in h.read_csv(MANUAL)}
    tri = h.read_csv(h.DATA / "triage.csv")
    ids = [r["id"] for r in tri if r["relevance"] == "" and r["id"] not in done]

    def prio(i):
        c = cands[i]
        th = bool(re.search(h.CORE_T, c["title"].lower()))
        nab = len(set(re.findall(h.CORE_T, c["abstract"].lower())))
        return (not th, -nab, i)

    return [cands[i] for i in sorted(ids, key=prio)]


def cmd_show(n, chars):
    for c in pending()[:n]:
        ab = c["abstract"][:chars] + ("…" if len(c["abstract"]) > chars else "")
        print(f"{c['id']} [{c['year']}] {c['title']}\n   {ab or '(nincs absztrakt) venue: ' + c['venue']}\n")


def cmd_add():
    known = {c["id"] for c in h.read_csv(h.DATA / "candidates.csv")}
    rows, bad = [], []
    for line in sys.stdin:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|", 3)] + ["", "", ""]
        pid, rel, tags, note = parts[:4]
        if pid not in known or rel not in REL or any(t and t not in TAG for t in tags.split(",")):
            bad.append(line)
            continue
        rows.append({"id": pid, "relevance": REL[rel],
                     "category_tags": ";".join(TAG[t] for t in tags.split(",") if t),
                     "exclusion_reason": "claude: absztrakt alapján nem releváns" + (f" ({note})" if note else "")
                     if rel == "k" else "",
                     "triaged_by": "claude", "note": note if rel != "k" else ""})
    new = not MANUAL.exists()
    with MANUAL.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new:
            w.writeheader()
        w.writerows(rows)
    print(f"hozzáadva: {len(rows)}; hibás sor: {len(bad)}")
    for b in bad:
        print("  HIBÁS:", b)


def cmd_progress():
    m = h.read_csv(MANUAL)
    from collections import Counter
    print("kézi döntések:", len(m), dict(Counter(r["relevance"] for r in m)), "| hátralévő:", len(pending()))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["show"]:
        n = int(a[a.index("--n") + 1]) if "--n" in a else 60
        ch = int(a[a.index("--chars") + 1]) if "--chars" in a else 700
        cmd_show(n, ch)
    elif a[:1] == ["add"]:
        cmd_add()
    else:
        cmd_progress()
