"""PILOT_02 – a leképezés-ellenőrzés (mapping_v3) vak validálása: a hallgató 30 kódja vs. a script döntései.

Bemenet:  analysis/mapping_v3/validation/key_30.json (a script döntései; lenyomata a manifestben, a kódolás előtt rögzítve)
          analysis/mapping_v3/validation/blind_30_codes_hallgato.csv (a hallgató kódjai, 2026-11-29)
          analysis/mapping_v3/calls.csv (a jelenetadatok a helyesség-számításhoz)
Kimenet:  analysis/mapping_v3/validation/agreement.md (ha létezik, leáll)

Egységesítés (a hallgató szóhasználata → a kulcs értékei; dokumentálva a kimenetben is):
    irány: észak / fel / el → el; dél / le / kamera / kamera felé → kamera; üres / nincs → nincs
    leképezés: tükröz (és az elírt „tökröz”) → tükröz; nem → nem; üres / nincs → nincs
    dőlés: left / bal → bal; right / jobb → jobb; üres / nincs → nincs (csak K-típusnál értelmezett)
Két szint: (1) a kimondott érték egyezése mezőnként; (2) a rossz válaszokon a kategóriajelölt egyezése, ha a script
saját értékei helyett a hallgatóéit vetítjük a jelenetre (ugyanazzal a döntési sorrenddel, mint a mapping_v3).
Futtatás (a pipeline/ mappából): python3 mapping_validate_v3.py
Javítás (2026-11-29, első futás után): a dőlés helyességéhez a szimulált irány a readable_v3-ból (a calls.csv-ben nincs).
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

V = Path(__file__).parent.parent / "analysis" / "mapping_v3"
VAL = V / "validation"
OUT = VAL / "agreement.md"
NORM = {"irany": {"észak": "el", "fel": "el", "el": "el", "dél": "kamera", "le": "kamera", "kamera": "kamera",
                  "kamera felé": "kamera", "": "nincs", "nincs": "nincs"},
        "lekepezes": {"tükröz": "tükröz", "tökröz": "tükröz", "nem": "nem", "": "nincs", "nincs": "nincs"},
        "doles": {"left": "bal", "bal": "bal", "right": "jobb", "jobb": "jobb", "": "nincs", "nincs": "nincs"}}
K_TYPES = {"A-K", "A-K-trap"}


def category(face_ok, map_ok, fall_ok, is_k):
    """Ugyanaz a döntési sorrend, mint a mapping_v3.category-ben (None = nincs kimondva)."""
    if face_ok is False:
        return "FIGURE"
    if map_ok is None:
        return "nem eldönthető"
    if map_ok is False:
        return "FRAME"
    if is_k and fall_ok is False:
        return "PHYS"
    return "egyéb"


def main():
    if OUT.exists():
        sys.exit(f"{OUT} már létezik – nem írom felül")
    manifest = json.loads((V / "manifest.json").read_text(encoding="utf-8"))
    if hashlib.sha256((VAL / "key_30.json").read_bytes()).hexdigest() != manifest["key_30_sha256"]:
        sys.exit("a key_30.json lenyomata nem egyezik a manifesttel")
    key = {k["blind_id"]: k for k in json.loads((VAL / "key_30.json").read_text(encoding="utf-8"))}
    calls = {(r["item_id"], r["rep"]): r for r in csv.DictReader((V / "calls.csv").open(encoding="utf-8"))}
    # a szimulált dőlésirány (a calls.csv nem tartalmazza): a readable_v3 jelenetadataiból
    src = V.parent / "readable_v3"
    fall_dir = {}
    for fname in ("main_v3__A-K.json", "trap_v3__A-K-trap.json"):
        for rec in json.loads((src / fname).read_text(encoding="utf-8")):
            fall_dir[(rec["item_id"], str(rec["rep"]))] = rec["scene"]["fall_direction"]
    human = {}
    for r in csv.DictReader((VAL / "blind_30_codes_hallgato.csv").open(encoding="utf-8")):
        human[r["blind_id"]] = {f: NORM[f][r[f].strip().lower()] for f in NORM}

    fields = {"lekepezes": "leképezés", "irany": "irány", "doles": "dőlés (K)"}
    agree, conf = Counter(), {f: Counter() for f in fields}
    n_field = Counter()
    cat_pairs = []
    for bid, k in sorted(key.items()):
        h = human[bid]
        is_k = k["type"] in K_TYPES
        for f in fields:
            if f == "doles" and not is_k:
                continue
            n_field[f] += 1
            agree[f] += h[f] == k[f]
            conf[f][(h[f], k[f])] += 1
        c = calls[(k["item_id"], str(k["rep"]))]
        if c["correct"] == "0":                       # kategória csak a rossz válaszokra
            fc = c["faces_camera"] == "1"
            want_map, want_face = ("tükröz" if fc else "nem"), ("kamera" if fc else "el")
            fall_truth = {"left": "bal", "right": "jobb"}[fall_dir[(k["item_id"], str(k["rep"]))]] if is_k else None

            def ok(val, want):
                return None if val == "nincs" else val == want
            cat_h = category(ok(h["irany"], want_face), ok(h["lekepezes"], want_map),
                             ok(h["doles"], fall_truth) if is_k else None, is_k)
            cat_pairs.append((bid, k["type"], cat_h, c["category"]))

    md = ["# A leképezés-ellenőrzés vak validálása (30 elem)", "",
          "A hallgató kódjai (blind_30_codes_hallgato.csv) a script döntéseivel (key_30.json, lenyomata a manifestben, "
          "a kódolás előtt rögzítve) összevetve. Egységesítés: irány észak/fel → el, dél/le/kamera felé → kamera; "
          "„tökröz” → tükröz; left/right → bal/jobb.", "",
          "## 1. A kimondott értékek egyezése", "", "| mező | egyezés |", "|---|---|"]
    for f, lab in fields.items():
        md.append(f"| {lab} | {agree[f]}/{n_field[f]} |")
    for f, lab in fields.items():
        md += ["", f"**{lab}** – hallgató × script:", "", "| hallgató | script | db |", "|---|---|---|"]
        md += [f"| {a} | {b} | {n} |" for (a, b), n in sorted(conf[f].items())]
    ca = sum(a == b for _, _, a, b in cat_pairs)
    md += ["", "## 2. A kategóriajelölt egyezése a rossz válaszokon", "",
           f"Egyezés: {ca}/{len(cat_pairs)} (a hallgató értékeit ugyanazzal a döntési sorrenddel vetítve a jelenetre).", "",
           "| elem | típus | hallgató szerint | script szerint |", "|---|---|---|---|"]
    md += [f"| {b} | {t} | {a} | {s} |" for b, t, a, s in cat_pairs]
    md += ["", "## Eltérések (elemenként)", "", "| elem | típus | mező | hallgató | script |", "|---|---|---|---|---|"]
    for bid, k in sorted(key.items()):
        for f, lab in fields.items():
            if f == "doles" and k["type"] not in K_TYPES:
                continue
            if human[bid][f] != k[f]:
                md.append(f"| {bid} | {k['type']} | {lab} | {human[bid][f]} | {k[f]} |")
    OUT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(OUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
