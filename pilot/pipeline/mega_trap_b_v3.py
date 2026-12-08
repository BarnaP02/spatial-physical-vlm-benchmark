"""PILOT_02 – a nagy futtatás „mega” táblázatai: csapdakör (A, külön bevezető) és B irány.

Futtatás (a pipeline/ mappából, a score_v3.py után): python3 mega_trap_b_v3.py [kimenet, alap: analysis/mega_v3_trap_b]
Bemenet (csak olvassa): analysis/score_v3/{trap_v3,b_pc_v3,b_pc_alt_v3,b_main_v3}/calls.csv és items.csv,
items/v2/items.jsonl (a B kérdéskulcsa: forgatás iránya).
Kimenet: mega_trap_B.xlsx (két munkalap: csapda, B), mega_trap.csv, mega_B.csv, mega_trap_B_long.csv, manifest.json.
Ha a kimenet létezik, leáll. Bájtra reprodukálható.

Ugyanaz a felépítés, mint a mega_a_v3.py-ban (hallgató, 2026-11-26): sorok = kérdéstípus × szöveg; oszlopok = a
ténylegesen előforduló kombinációk (fa), legalul „jó” és „össz”; nincs átlag, arány, intervallum.
    csapda: bábuirány › bábuhely › dőlésirány › piros kocka   (24 jelenet, mind easy)
    B:      nehézség › forgatás iránya › helyes válasz          (150 item; „–”, ahol nem értelmezhető)
A B-nél egy „jelenet” = egy item (minden B itemnek saját tárgya van); a jelenetszám-sor ezért itemszám.
"""
import csv
import datetime
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from xlsx_fixed import save_reproducible

HERE = Path(__file__).parent
PILOT = HERE.parent
SCORED = PILOT / "analysis" / "score_v3"
DEFAULT_OUT = PILOT / "analysis" / "mega_v3_trap_b"
FIXED_DATE = datetime.datetime(2026, 11, 26)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rotation(question_key):
    return "cw" if question_key.endswith("-cw") else "ccw" if question_key.endswith("-ccw") else "–"


SPECS = {
    "csapda": {
        "title": "A irány – csapdakör (bevezető: „it may or may not be facing the tower”; 24 easy jelenet)",
        "phases": ["trap_v3"],
        "rows": [("A-S-trap", "main"), ("A-P-trap", "main"), ("A-P-o-trap", "main"), ("A-K-trap", "main"),
                 ("A-PC-facing", "main"), ("A-S-trap", "alt"), ("A-K-trap", "alt")],
        "keys": ["facing", "figure_base", "fall_direction", "red_side"],
        "names": {"facing": "Bábuirány", "figure_base": "Bábuhely", "fall_direction": "Dőlésirány (a képen)",
                  "red_side": "Piros kocka"},
        "values": {"facing": {"toward": (0, "toward (eredeti)"), "away": (1, "away (megfordított)")},
                   "figure_base": {"0": (0, "0° (közel)"), "180": (1, "180° (túloldal)")},
                   "fall_direction": {"left": (0, "balra"), "right": (1, "jobbra")},
                   "red_side": {"left": (0, "balra"), "right": (1, "jobbra")}},
        "unit": "Jelenetek száma",
    },
    "B": {
        "title": "B irány (items/v2; egy jelenet = egy item)",
        "phases": ["b_pc_v3", "b_pc_alt_v3", "b_main_v3"],
        "rows": [("B-S", "main"), ("B-P", "main"), ("B-K", "main"), ("B-PC-2", "main"), ("B-PC-1", "main"),
                 ("B-S", "alt"), ("B-P", "alt"), ("B-K", "alt"), ("B-PC-2", "alt")],
        "keys": ["difficulty", "rotation", "truth"],
        "names": {"difficulty": "Nehézség", "rotation": "Forgatás iránya", "truth": "Helyes válasz"},
        "values": {"difficulty": {"easy": (0, "easy"), "hard": (1, "hard"), "–": (2, "–")},
                   "rotation": {"cw": (0, "cw"), "ccw": (1, "ccw"), "–": (2, "–")},
                   "truth": {"1": (0, "1"), "2": (1, "2"), "stays": (2, "stays"), "falls": (3, "falls")}},
        "unit": "Itemek száma",
    },
}


def units_of(name, spec):
    """Hívások és az egységek (jelenet / item) tényezői. Visszatérés: (hívások [(egység, típus, változat, jó)],
    egység → tényezők)."""
    calls, factors = [], {}
    if name == "csapda":
        for r in read_csv(SCORED / "trap_v3" / "items.csv"):
            factors.setdefault(r["group"], {k: r[k] for k in spec["keys"]})
        for c in read_csv(SCORED / "trap_v3" / "calls.csv"):
            calls.append((c["group"], c["type"], c["variant"], int(c["correct"])))
    else:
        qkey = {i["item_id"]: i["question"] for i in map(json.loads, open(PILOT / "items/v2/items.jsonl",
                                                                          encoding="utf-8"))}
        for p in spec["phases"]:
            for r in read_csv(SCORED / p / "items.csv"):
                factors.setdefault(r["item_id"], {"difficulty": r["difficulty"] or "–",
                                                  "rotation": rotation(qkey[r["item_id"]]), "truth": r["truth"]})
            for c in read_csv(SCORED / p / "calls.csv"):
                calls.append((c["item_id"], c["type"], c["variant"], int(c["correct"])))
    return calls, factors


def build(name, spec):
    """Levél-oszlopok (rendezve, a ténylegesen hívott egységekből) és a cellák."""
    calls, factors = units_of(name, spec)
    keys, vals = spec["keys"], spec["values"]
    combo_of = {u: tuple(f[k] for k in keys) for u, f in factors.items()}
    units = defaultdict(set)
    cells = defaultdict(lambda: [0, 0])
    for u, typ, var, ok in calls:
        units[combo_of[u]].add(u)
        cell = cells[(typ, var, combo_of[u])]
        cell[0] += ok
        cell[1] += 1
    order = lambda c: tuple(vals[k][v][0] for k, v in zip(keys, c))      # noqa: E731
    combos = [(c, sorted(units[c])) for c in sorted(units, key=order)]
    direct = defaultdict(lambda: [0, 0])
    for _, typ, var, ok in calls:
        direct[(typ, var)][0] += ok
        direct[(typ, var)][1] += 1
    summed = defaultdict(lambda: [0, 0])
    for (typ, var, _), (k, n) in cells.items():
        summed[(typ, var)][0] += k
        summed[(typ, var)][1] += n
    errors = [f"{name} {key}: {summed[key]} ≠ {direct[key]}" for key in direct if summed[key] != direct[key]]
    extra = set(direct) - set(spec["rows"])
    if extra:
        errors.append(f"{name}: sor nélküli típus {sorted(extra)}")
    return combos, cells, errors


def write_sheet(ws, spec, combos, cells):
    thin = Side(style="thin", color="999999")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    head = PatternFill("solid", fgColor="E8EEF4")
    keys, vals = spec["keys"], spec["values"]
    first = 3
    ws.cell(1, 1, spec["title"]).font = Font(bold=True)
    r0 = 2
    for d, k in enumerate(keys):
        r = r0 + d
        ws.cell(r, 1, spec["names"][k]).font = Font(bold=True)
        start = 0
        for i in range(1, len(combos) + 1):
            if i == len(combos) or combos[i][0][:d + 1] != combos[start][0][:d + 1]:
                c1, c2 = first + 2 * start, first + 2 * i - 1
                ws.cell(r, c1, vals[k][combos[start][0][d]][1])
                if c2 > c1:
                    ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
                for c in range(c1, c2 + 1):
                    ws.cell(r, c).fill, ws.cell(r, c).border = head, box
                    ws.cell(r, c).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                start = i
    r_sc, r_jo = r0 + len(keys), r0 + len(keys) + 1
    ws.cell(r_sc, 1, spec["unit"]).font = Font(bold=True)
    ws.cell(r_jo, 1, "Kérdéstípus").font = Font(bold=True)
    ws.cell(r_jo, 2, "Szöveg").font = Font(bold=True)
    for i, (_, us) in enumerate(combos):
        c1 = first + 2 * i
        ws.cell(r_sc, c1, len(us))
        ws.merge_cells(start_row=r_sc, start_column=c1, end_row=r_sc, end_column=c1 + 1)
        ws.cell(r_jo, c1, "jó")
        ws.cell(r_jo, c1 + 1, "össz")
        for c in (c1, c1 + 1):
            for rr in (r_sc, r_jo):
                ws.cell(rr, c).fill, ws.cell(rr, c).border = head, box
                ws.cell(rr, c).alignment = Alignment(horizontal="center")
    for j, (typ, var) in enumerate(spec["rows"]):
        r = r_jo + 1 + j
        ws.cell(r, 1, typ)
        ws.cell(r, 2, "fő" if var == "main" else "alt")
        for i, (combo, _) in enumerate(combos):
            k, n = cells.get((typ, var, combo), (0, 0))
            c1 = first + 2 * i
            if n:
                ws.cell(r, c1, k)
                ws.cell(r, c1 + 1, n)
            for c in (c1, c1 + 1):
                ws.cell(r, c).border = box
                ws.cell(r, c).alignment = Alignment(horizontal="center")
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 7
    for c in range(first, first + 2 * len(combos)):
        ws.column_dimensions[get_column_letter(c)].width = 6
    ws.freeze_panes = ws.cell(r_jo + 1, first)


def csv_rows(spec, combos, cells):
    keys, vals = spec["keys"], spec["values"]
    out = []
    for d, k in enumerate(keys):
        out.append([spec["names"][k], ""] + [x for c, _ in combos for x in [vals[k][c[d]][1]] * 2])
    out.append([spec["unit"], ""] + [x for _, us in combos for x in (len(us), "")])
    out.append(["Kérdéstípus", "Szöveg"] + ["jó", "össz"] * len(combos))
    for typ, var in spec["rows"]:
        row = [typ, "fő" if var == "main" else "alt"]
        for combo, _ in combos:
            k, n = cells.get((typ, var, combo), (0, 0))
            row += [k, n] if n else ["", ""]
        out.append(row)
    return out


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    built, errors = {}, []
    for name, spec in SPECS.items():
        combos, cells, err = build(name, spec)
        built[name] = (combos, cells)
        errors += err
    if errors:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(errors[:20]))
    out.mkdir(parents=True)
    wb = Workbook()
    wb.remove(wb.active)
    for name, spec in SPECS.items():
        combos, cells = built[name]
        write_sheet(wb.create_sheet(name), spec, combos, cells)
        fname = "mega_trap.csv" if name == "csapda" else "mega_B.csv"
        with open(out / fname, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(csv_rows(spec, combos, cells))
    wb.properties.created = wb.properties.modified = FIXED_DATE
    save_reproducible(wb, out / "mega_trap_B.xlsx")
    with open(out / "mega_trap_B_long.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tabla", "kerdestipus", "szoveg", "tenyezok", "egysegek", "jo", "ossz"])
        for name, spec in SPECS.items():
            combos, cells = built[name]
            for typ, var in spec["rows"]:
                for combo, us in combos:
                    k, n = cells.get((typ, var, combo), (0, 0))
                    if n:
                        w.writerow([name, typ, var, "; ".join(f"{a}={b}" for a, b in zip(spec["keys"], combo)),
                                    len(us), k, n])
    phases = [p for s in SPECS.values() for p in s["phases"]]
    manifest = {"script_sha256": sha256(__file__),
                "inputs": {f"{p}/{f}": sha256(SCORED / p / f) for p in phases for f in ("calls.csv", "items.csv")}
                | {"items/v2/items.jsonl": sha256(PILOT / "items/v2/items.jsonl")},
                "leaf_columns": {n: len(b[0]) for n, b in built.items()},
                "files": {p.name: sha256(p) for p in sorted(out.iterdir())}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out} (levél-oszlopok: {manifest['leaf_columns']})")


if __name__ == "__main__":
    main()
