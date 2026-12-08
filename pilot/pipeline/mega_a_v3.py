"""PILOT_02 – a nagy futtatás A-irányú „mega” táblázatai (fő kör), nehézségi szintenként egy-egy.

Futtatás (a pipeline/ mappából, a score_v3.py után): python3 mega_a_v3.py [kimenet, alap: analysis/mega_v3]
Bemenet (csak olvassa): analysis/score_v3/{main_v3,pc_v3,pc_alt_v3}/calls.csv és main_v3/items.csv (tényezők).
Kimenet:
    mega_A.xlsx          – három munkalap (easy, hard, l3), összevont többszintű fejléccel
    mega_A_<szint>.csv   – ugyanez CSV-ben (többsoros fejléc, a felső szintek címkéi ismételve)
    mega_A_long.csv      – ugyanaz hosszú formában (soronként egy levél-oszlop × kérdéstípus): a csoportosításhoz
    manifest.json
Ha a kimenet létezik, leáll. Bájtra reprodukálható (az xlsx-ben rögzített metaadat-dátum).

Felépítés (hallgató, 2026-11-26):
    sorok     – kérdéstípus × szöveg: A-S, A-P, A-P-o, A-K, A-PC-cube, A-PC-figure (fő), majd az alt sorok
    oszlopok  – a szint szempontjainak ténylegesen előforduló kombinációi (fa), legalul „jó” és „össz”
    cella     – a jó ismétlések száma és az összes ismétlés száma; nincs átlag, arány, intervallum
    a csapdakör külön táblázatba kerül (más a bevezető), itt nem szerepel
Szempontok szintenként (a sorrend a fejlécszintek sorrendje):
    easy: bábuhely, dőlésirány, piros kocka
    hard: bábuhely, dőlésirány, csalis, hasábszám, piros kocka
    l3:   bábuhely, dőlésirány, leesés helye, csali szintek, piros kocka
Kimaradt (hallgató): napirány, pár-transzformáció (külön pártáblázat lesz), csúszás és szétválás (a dőlés utáni
részletek), az elsőként billenő hasábok (a leesés helyéből / a hasábszámból következik).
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
DEFAULT_OUT = PILOT / "analysis" / "mega_v3"
PHASES = ("main_v3", "pc_v3", "pc_alt_v3")
ROWS = [("A-S", "main"), ("A-P", "main"), ("A-P-o", "main"), ("A-K", "main"), ("A-PC-cube", "main"),
        ("A-PC-figure", "main"), ("A-S", "alt"), ("A-P", "alt"), ("A-K", "alt"), ("A-PC-cube", "alt"),
        ("A-PC-figure", "alt")]
LEVELS = {
    "easy": ["figure_base", "fall_direction", "red_side"],
    "hard": ["figure_base", "fall_direction", "tricky", "n_blocks", "red_side"],
    "l3": ["figure_base", "fall_direction", "fall", "decoys", "red_side"],
}
NAMES = {"figure_base": "Bábuhely", "fall_direction": "Dőlésirány (a képen)", "red_side": "Piros kocka",
         "tricky": "Csalis", "n_blocks": "Hasábszám", "fall": "Leesés helye", "decoys": "Csali szintek"}
VALUES = {  # érték → (sorrend, felirat)
    "figure_base": {"0": (0, "0° (közel)"), "180": (1, "180° (túloldal)")},
    "fall_direction": {"left": (0, "balra"), "right": (1, "jobbra")},
    "red_side": {"left": (0, "balra"), "right": (1, "jobbra")},
    "tricky": {"0": (0, "nem"), "1": (1, "igen")},
    "n_blocks": {"3": (0, "3"), "4": (1, "4")},
    "fall": {"low": (0, "low (1. szint)"), "high": (1, "high (feljebb)")},
    "decoys": {"0": (0, "0"), "1": (1, "1"), "2": (2, "2")},
}
FIXED_DATE = datetime.datetime(2026, 11, 26)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load():
    """Hívások (fő kör, a csapda nélkül) és a jelenetek tényezői."""
    calls = []
    for p in PHASES:
        with open(SCORED / p / "calls.csv", encoding="utf-8") as f:
            calls += list(csv.DictReader(f))
    with open(SCORED / "main_v3" / "items.csv", encoding="utf-8") as f:
        scenes = {}
        for r in csv.DictReader(f):
            scenes.setdefault(r["group"], r)
    return calls, scenes


def leaves(level, scenes):
    """A szint ténylegesen előforduló kombinációi, rendezve; kombináció → jelenetek listája."""
    keys = LEVELS[level]
    combos = defaultdict(list)
    for sid, s in scenes.items():
        if s["difficulty"] == level:
            combos[tuple(s[k] for k in keys)].append(sid)
    order = lambda c: tuple(VALUES[k][v][0] for k, v in zip(keys, c))      # noqa: E731
    return [(c, sorted(combos[c])) for c in sorted(combos, key=order)]


def counts(level, calls, scenes, combos):
    """(kérdéstípus, változat, kombináció) → [jó, össz]."""
    keys = LEVELS[level]
    out = defaultdict(lambda: [0, 0])
    for c in calls:
        s = scenes.get(c["group"])
        if s is None or s["difficulty"] != level:
            continue
        cell = out[(c["type"], c["variant"], tuple(s[k] for k in keys))]
        cell[0] += int(c["correct"])
        cell[1] += 1
    return out


def header_rows(level, combos):
    """A fejléc soronként: [(felirat, kezdő levél-index, hossz)] minden szempontra, majd a jelenetszám-sor."""
    keys = LEVELS[level]
    rows = []
    for d, k in enumerate(keys):
        spans, start = [], 0
        for i in range(1, len(combos) + 1):
            if i == len(combos) or combos[i][0][:d + 1] != combos[start][0][:d + 1]:
                spans.append((VALUES[k][combos[start][0][d]][1], start, i - start))
                start = i
        rows.append((NAMES[k], spans))
    return rows


def write_sheet(ws, level, combos, cnt):
    """Egy munkalap: bal oldalt a sorcímkék, felül a többszintű fejléc, alul jó / össz."""
    thin = Side(style="thin", color="999999")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    head = PatternFill("solid", fgColor="E8EEF4")
    hrows = header_rows(level, combos)
    first = 3                                                 # 1. oszlop: sorcímke, 2.: változat
    ws.cell(1, 1, f"A irány – {level} – fő kör (a csapdakör külön)").font = Font(bold=True)
    r0 = 2
    for d, (name, spans) in enumerate(hrows):
        r = r0 + d
        ws.cell(r, 1, name).font = Font(bold=True)
        for label, start, length in spans:
            c1 = first + 2 * start
            c2 = first + 2 * (start + length) - 1
            ws.cell(r, c1, label)
            if c2 > c1:
                ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
            for c in range(c1, c2 + 1):
                ws.cell(r, c).fill, ws.cell(r, c).border = head, box
                ws.cell(r, c).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    r_sc = r0 + len(hrows)
    r_jo = r_sc + 1
    ws.cell(r_sc, 1, "Jelenetek száma").font = Font(bold=True)
    ws.cell(r_jo, 1, "Kérdéstípus").font = Font(bold=True)
    ws.cell(r_jo, 2, "Szöveg").font = Font(bold=True)
    for i, (_, sids) in enumerate(combos):
        c1 = first + 2 * i
        ws.cell(r_sc, c1, len(sids))
        ws.merge_cells(start_row=r_sc, start_column=c1, end_row=r_sc, end_column=c1 + 1)
        ws.cell(r_jo, c1, "jó")
        ws.cell(r_jo, c1 + 1, "össz")
        for c in (c1, c1 + 1):
            for rr in (r_sc, r_jo):
                ws.cell(rr, c).fill, ws.cell(rr, c).border = head, box
                ws.cell(rr, c).alignment = Alignment(horizontal="center")
    for j, (typ, var) in enumerate(ROWS):
        r = r_jo + 1 + j
        ws.cell(r, 1, typ)
        ws.cell(r, 2, "fő" if var == "main" else "alt")
        for i, (combo, _) in enumerate(combos):
            k, n = cnt.get((typ, var, combo), (0, 0))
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


def csv_rows(level, combos, cnt):
    """Ugyanaz a táblázat CSV-hez: a felső szintek címkéi minden alattuk lévő oszlopban ismételve."""
    keys = LEVELS[level]
    out = []
    for d, k in enumerate(keys):
        row = [NAMES[k], ""]
        for combo, _ in combos:
            row += [VALUES[k][combo[d]][1]] * 2
        out.append(row)
    out.append(["Jelenetek száma", ""] + [x for _, sids in combos for x in (len(sids), "")])
    out.append(["Kérdéstípus", "Szöveg"] + ["jó", "össz"] * len(combos))
    for typ, var in ROWS:
        row = [typ, "fő" if var == "main" else "alt"]
        for combo, _ in combos:
            k, n = cnt.get((typ, var, combo), (0, 0))
            row += [k, n] if n else ["", ""]
        out.append(row)
    return out


def check(calls, scenes, tables):
    """A táblázatok összege kérdéstípusonként és szintenként = a calls.csv-ből közvetlenül számolt összeg."""
    errors = []
    direct = defaultdict(lambda: [0, 0])
    for c in calls:
        s = scenes.get(c["group"])
        if s:
            direct[(s["difficulty"], c["type"], c["variant"])][0] += int(c["correct"])
            direct[(s["difficulty"], c["type"], c["variant"])][1] += 1
    summed = defaultdict(lambda: [0, 0])
    for level, (_, cnt) in tables.items():
        for (typ, var, _), (k, n) in cnt.items():
            summed[(level, typ, var)][0] += k
            summed[(level, typ, var)][1] += n
    for key in set(direct) | set(summed):
        if direct[key] != summed[key]:
            errors.append(f"{key}: táblázat {summed[key]}, calls.csv {direct[key]}")
    rows_known = {(t, v) for t, v in ROWS}
    extra = {(t, v) for (_, t, v) in direct} - rows_known
    if extra:
        errors.append(f"sor nélküli típus: {sorted(extra)}")
    return errors


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    calls, scenes = load()
    tables = {}
    for level in LEVELS:
        combos = leaves(level, scenes)
        tables[level] = (combos, counts(level, calls, scenes, combos))
    errors = check(calls, scenes, tables)
    if errors:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(errors[:20]))
    out.mkdir(parents=True)
    wb = Workbook()
    wb.remove(wb.active)
    for level, (combos, cnt) in tables.items():
        write_sheet(wb.create_sheet(level), level, combos, cnt)
        with open(out / f"mega_A_{level}.csv", "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(csv_rows(level, combos, cnt))
    wb.properties.created = wb.properties.modified = FIXED_DATE
    save_reproducible(wb, out / "mega_A.xlsx")
    with open(out / "mega_A_long.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["szint", "kerdestipus", "szoveg", "babuhely", "doles", "piros", "csalis", "hasabszam",
                    "leeses", "csali_szintek", "jelenetek", "jo", "ossz"])
        for level, (combos, cnt) in tables.items():
            keys = LEVELS[level]
            for typ, var in ROWS:
                for combo, sids in combos:
                    k, n = cnt.get((typ, var, combo), (0, 0))
                    if not n:
                        continue
                    f_ = dict(zip(keys, combo))
                    w.writerow([level, typ, var, f_["figure_base"], f_["fall_direction"], f_["red_side"],
                                f_.get("tricky", ""), f_.get("n_blocks", ""), f_.get("fall", ""), f_.get("decoys", ""),
                                len(sids), k, n])
    manifest = {"script_sha256": sha256(__file__),
                "inputs": {f"{p}/calls.csv": sha256(SCORED / p / "calls.csv") for p in PHASES}
                | {"main_v3/items.csv": sha256(SCORED / "main_v3" / "items.csv")},
                "leaf_columns": {lv: len(t[0]) for lv, t in tables.items()},
                "files": {p.name: sha256(p) for p in sorted(out.iterdir())}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Kész: {out} (levél-oszlopok: {manifest['leaf_columns']})")


if __name__ == "__main__":
    main()
