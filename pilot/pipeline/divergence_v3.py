"""PILOT_02 – a thinking és a végső válasz eltérésének jelöltjei (bővített szűrő), kézi átnézéshez.

Futtatás (a pipeline/ mappából, a readable_v3.py után): python3 divergence_v3.py [kimenet, alap: analysis/divergence_v3]
Bemenet: analysis/readable_v3/*.json (a levágott, mondatokra tördelt thinking). Kimenet: candidates.json,
candidates.md, counts.json. Ha a kimenet létezik, leáll. Heurisztika; a besorolás a kézi átnézésé.

Döntés-mondat: answer / pick / choose / output / go with / guess / final / i think / i'd say …;
következtetés-mondat: so / thus / therefore / hence / that means / then / likely / probably kezdetű. Mindkettő csak akkor, ha
    - pontosan egy opciót említ (szóhatárral; a számos opciónál csak „answer/panel/option/image <szám>” formában),
    - nem kérdés (nem „?”-re végződik), és az opció előtt nincs „not”.
A döntés-mondatok számítanak, ha vannak; különben a következtetés-mondatok (így a nézőpontváltás lépései –
„a képen jobbra, tehát a bábunak balra” – nem számítanak ingadozásnak, ha van döntés-mondat).
Rekordonkénti jelölés (+ unsure: a thinkingben bizonytalanságot jelző kifejezés, pl. guess, hard to tell):
    differ – az utolsó következtetés ≠ a kinyert válasz
    waver  – több különböző opció is következtetésként szerepel, de az utolsó = a kinyert válasz
    none   – nincs következtetés-mondat (vagy nincs kinyert válasz)
    same   – minden következtetés a kinyert válasz
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
PILOT = HERE.parent
SRC = PILOT / "analysis" / "readable_v3"
DEFAULT_OUT = PILOT / "analysis" / "divergence_v3"
DECIDE = re.compile(r"\b(answer|pick|choose|chose|output|go with|guess|final|i think|i'd say|i would say|"
                    r"decide|i'll say|i will say)\b", re.I)
INFER = re.compile(r"^\W*(so|thus|therefore|hence|that means|which means|then|likely|probably|conclusion)\b", re.I)
UNSURE = re.compile(r"\b(guess|hard to tell|can't tell|cannot tell|not sure|unsure|uncertain|ambiguous|hard to "
                    r"determine|difficult to (tell|determine)|can't see|cannot see)\b", re.I)


def option_patterns(options):
    """Opció → regex. Szöveges opció: szóhatárral; számos opció: csak egyértelmű szerkezetben."""
    pats = {}
    for o in options:
        if o.isdigit():
            pats[o] = re.compile(rf"\b(?:answer\s*(?:is|:)?\s*|panel\s+|option\s+|image\s+|picture\s+){o}\b", re.I)
        else:
            pats[o] = re.compile(rf"\b{re.escape(o)}\b", re.I)
    return pats


def conclusion(sentence, pats):
    """(fajta, opció) vagy None. fajta: "decide" (döntés-mondat) vagy "infer" (következtető szóval kezdődő)."""
    s = sentence.strip()
    if s.endswith("?"):
        return None
    kind = "decide" if DECIDE.search(s) else "infer" if INFER.search(s) else None
    if kind is None:
        return None
    hits = [o for o, p in pats.items() if p.search(s)]
    if len(hits) != 1:
        return None
    o = hits[0]
    if re.search(rf"\bnot\s+(?:to\s+the\s+|on\s+the\s+|the\s+)?{re.escape(o)}\b", s, re.I):
        return None
    return kind, o


def classify(record, options):
    """(jelölés, felhasznált következtetések [(mondat index, opció)], bizonytalanság-jelző 0/1).
    A döntés-mondatok számítanak; ha nincs döntés-mondat, a következtetés-mondatok. waver: a döntés
    (vagy döntés híján a következtetés) változott, de az utolsó = a kinyert válasz."""
    pats = option_patterns(options)
    found = [(i, c) for i, s in enumerate(record["thinking"]) if (c := conclusion(s, pats))]
    decide = [(i, o) for i, (k, o) in found if k == "decide"]
    concl = decide or [(i, o) for i, (k, o) in found]
    unsure = int(any(UNSURE.search(s) for s in record["thinking"]))
    parsed = record["parsed"]
    if not concl or not parsed:
        return "none", concl, unsure
    if concl[-1][1] != parsed:
        return "differ", concl, unsure
    return ("waver" if len({o for _, o in concl}) > 1 else "same"), concl, unsure


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    qfiles = {"v3": json.loads((HERE / "questions_v3.json").read_text(encoding="utf-8"))["questions"],
              "v2": json.loads((HERE / "questions_v2.json").read_text(encoding="utf-8"))["questions"]}
    cands, counts = [], {}
    for f in sorted(SRC.glob("*.json")):
        if f.name == "manifest.json":
            continue
        phase = f.stem.split("__")[0]
        qs = qfiles["v2" if phase.startswith("b_") else "v3"]
        options_of = {q[k]: v["options"] for k, v in qs.items() for q in [{"main": v["main"], "alt": v["alt"]}]
                      for k in ("main", "alt") if q[k]}
        c = Counter()
        for r in json.loads(f.read_text(encoding="utf-8")):
            label, concl, unsure = classify(r, options_of[r["question"]])
            c[label] += 1
            c["unsure"] += unsure
            if label != "same":
                cands.append({"file": f.stem, "label": label, "conclusions": concl, "unsure": unsure, **r})
        counts[f.stem] = dict(c)
    out.mkdir(parents=True)
    (out / "candidates.json").write_text(json.dumps(cands, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "counts.json").write_text(json.dumps(counts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = ["# Eltérés-jelöltek (thinking ↔ válasz)", ""]
    for label in ("differ", "waver", "none"):
        md += [f"## {label}", ""]
        for r in (x for x in cands if x["label"] == label):
            marks = {i: o for i, o in r["conclusions"]}
            md += [f"### {r['item_id']} ({r['variant']}) r{r['rep']} — {r['file']}", "",
                   f"*helyes: {r['truth']} · kinyert: {r['parsed'] or '–'} · "
                   f"{'✓' if r['correct'] else '✗'} · következtetések: {[o for _, o in r['conclusions']]}*", ""]
            md += [f"> {'**→ ' + marks[i] + '** ' if i in marks else ''}{s}  " for i, s in enumerate(r["thinking"])]
            md += ["", f"**{r['answer_line']}** — {r['explanation']}", ""]
    (out / "candidates.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    tot = Counter()
    for v in counts.values():
        tot.update(v)
    for k, v in counts.items():
        print(f"{k:24} {v}")
    print("összesen", dict(tot))


if __name__ == "__main__":
    main()
