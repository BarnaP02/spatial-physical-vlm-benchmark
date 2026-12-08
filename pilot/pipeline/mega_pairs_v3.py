"""PILOT_02 – a nagy futtatás pártáblázatai (G7: a párok közös értékelése), nyers darabszámokkal.

Futtatás (a pipeline/ mappából, a score_v3.py után): python3 mega_pairs_v3.py [kimenet, alap: analysis/mega_v3_pairs]
Bemenet (csak olvassa): analysis/score_v3/{main_v3,pc_v3,trap_v3}/calls.csv és items.csv; items/v3/pairs.jsonl,
trap_pairs.jsonl. Kimenet: mega_pairs.xlsx (easy, hard, l3, csapda, várt viszony), mega_pairs_<lap>.csv,
mega_pairs_long.csv, manifest.json. Ha a kimenet létezik, leáll. Bájtra reprodukálható.

Cella (hallgató, 2026-11-26; a D1 számításának darabszám-alakja): egy pár egy kérdéstípusán az alap és a
származtatott jelenet ismétléseinek összes kombinációja (R × R):
    mind a kettő jó – ahány kombinációban mindkét válasz helyes (= k_alap × k_szárm)
    viszony a várt  – ahány kombinációban a két válasz viszonya a várt (flip: különböző, same: azonos; mindkettő
                      értelmezhető)
    össz            – az összes kombináció (n_alap × n_szárm)
A „megakadt” (flip-típusnál nem változott) = össz − viszony a várt, ha nincs nem értelmezhető válasz (ebben a
futásban nincs; a szkript ellenőrzi és jelzi). Csak fő szöveg (az alt csak egy mintán van, nincs teljes pár).
Oszlopok: easy: transzformáció › pár; hard: transzformáció › csalis › pár; l3: transzformáció › leesés helye ›
csali szintek › pár; csapda: bábuhely › pár. A pár két tagja ezekben a szempontokban mindig azonos (ellenőrizve).
"""
import csv
import datetime
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from xlsx_fixed import save_reproducible

HERE = Path(__file__).parent
PILOT = HERE.parent
SCORED = PILOT / "analysis" / "score_v3"
BANK = PILOT / "items" / "v3"
DEFAULT_OUT = PILOT / "analysis" / "mega_v3_pairs"
FIXED_DATE = datetime.datetime(2026, 11, 26)
SUB = ("mind a kettő jó", "viszony a várt", "össz")      # „mind a kettő”: a cellában jobban tördel (hallgató)
MAIN_TYPES = ["A-S", "A-P", "A-P-o", "A-K", "A-PC-cube", "A-PC-figure"]
TRAP_TYPES = ["A-S-trap", "A-P-trap", "A-P-o-trap", "A-K-trap", "A-PC-facing"]
SHEETS = {
    "easy": ["transform"], "hard": ["transform", "tricky"], "l3": ["transform", "fall", "decoys"],
    "csapda": ["figure_base"],
}
NAMES = {"transform": "Transzformáció", "tricky": "Csalis", "fall": "Leesés helye", "decoys": "Csali szintek",
         "figure_base": "Bábuhely", "pair": "Pár"}
VALUES = {"transform": {"figure_move": (0, "bábucsere"), "mirror": (1, "tükrözés"), "both": (2, "mindkettő"),
                        "figure_turn": (3, "megfordítás")},
          "tricky": {"0": (0, "nem"), "1": (1, "igen")},
          "fall": {"low": (0, "low (1. szint)"), "high": (1, "high (feljebb)")},
          "decoys": {"0": (0, "0"), "1": (1, "1"), "2": (2, "2")},
          "figure_base": {"0": (0, "0° (közel)"), "180": (1, "180° (túloldal)")}}
EXPECT_WORD = {"flip": "megfordul", "same": "azonos"}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load():
    """Fő szövegű hívások itemenként (kinyert válaszok, helyes válasz) és a jelenetek tényezői."""
    answers, truth, problems = defaultdict(list), {}, []
    for p in ("main_v3", "pc_v3", "trap_v3"):
        for c in read_csv(SCORED / p / "calls.csv"):
            if c["variant"] != "main":
                continue
            answers[c["item_id"]].append(c["parsed"])
            truth[c["item_id"]] = c["truth"]
            if not c["parsed"]:
                problems.append(c["item_id"])
    scenes = {}
    for p in ("main_v3", "trap_v3"):
        for r in read_csv(SCORED / p / "items.csv"):
            scenes.setdefault(r["group"], r)
    return answers, truth, scenes, problems


def pair_cell(ans_b, ans_d, truth_b, truth_d, expect):
    """(mindkettő jó, viszony a várt, össz) darabszámként, az R × R kombinációkon."""
    cb, cd = Counter(a for a in ans_b if a), Counter(a for a in ans_d if a)
    same = sum(n * cd[o] for o, n in cb.items())
    differ = sum(cb.values()) * sum(cd.values()) - same
    both = cb[truth_b] * cd[truth_d]
    return both, (differ if expect == "flip" else same), len(ans_b) * len(ans_d)


def item_id(scene_id, typ):
    return f"{scene_id}-{typ[2:]}"                          # "A-PC-cube" → "<jelenet>-PC-cube"


def build(answers, truth, scenes):
    """Munkalaponként: levél-oszlopok (párok, rendezve) és cellák {(típus, pár): (both, rel, össz, expect)}."""
    main_pairs = [json.loads(l) for l in open(BANK / "pairs.jsonl", encoding="utf-8")]
    trap_pairs = [json.loads(l) for l in open(BANK / "trap_pairs.jsonl", encoding="utf-8")]
    out, errors = {}, []
    for sheet, keys in SHEETS.items():
        pairs = trap_pairs if sheet == "csapda" else [p for p in main_pairs if p["level"] == sheet]
        types = TRAP_TYPES if sheet == "csapda" else MAIN_TYPES
        leaf, cells = [], {}
        for p in pairs:
            b, d = scenes[p["base"]], scenes[p["derived"]]
            vals = []
            for k in keys:
                v = p["transform"] if k == "transform" else b[k]
                if k != "transform" and b[k] != d[k]:
                    errors.append(f"{p['pair_id']}: a pár tagjai eltérnek ({k})")
                vals.append(v)
            leaf.append((tuple(vals), p))
            for typ in types:
                ib, id_ = item_id(p["base"], typ), item_id(p["derived"], typ)
                if ib not in answers or id_ not in answers:
                    errors.append(f"{p['pair_id']} {typ}: hiányzó item")
                    continue
                exp = p["expect"][typ.removesuffix("-trap")]
                cells[(typ, p["pair_id"])] = (*pair_cell(answers[ib], answers[id_], truth[ib], truth[id_], exp), exp)
        leaf.sort(key=lambda x: (tuple(VALUES[k][v][0] for k, v in zip(keys, x[0])), x[1]["pair_id"]))
        out[sheet] = (keys, types, leaf, cells)
    return out, errors


def check_against_pairs_csv(built):
    """A darabszámok / össz = a score_v3 pairs.csv arányai (4 tizedesre kerekítve)."""
    ref = {}
    for p in ("main_v3", "pc_v3", "trap_v3"):
        for r in read_csv(SCORED / p / "pairs.csv"):
            ref[(r["type"], r["pair_id"])] = (float(r["both_correct"]), float(r["relation_ok"]))
    errors = []
    for _, (_, _, _, cells) in built.items():
        for key, (both, rel, n, _) in cells.items():
            if key in ref and (abs(both / n - ref[key][0]) > 5e-5 or abs(rel / n - ref[key][1]) > 5e-5):
                errors.append(f"{key}: {both}/{n}, {rel}/{n} ≠ pairs.csv {ref[key]}")
    return errors


def write_sheet(ws, title, keys, types, leaf, cells):
    thin = Side(style="thin", color="999999")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    head = PatternFill("solid", fgColor="E8EEF4")
    w = len(SUB)
    first = 2
    ws.cell(1, 1, title).font = Font(bold=True)
    r0 = 2
    hdr = keys + ["pair"]
    for d, k in enumerate(hdr):
        r = r0 + d
        ws.cell(r, 1, NAMES[k]).font = Font(bold=True)
        start = 0
        sig = lambda i: (leaf[i][0][:d + 1] if k != "pair" else (leaf[i][1]["pair_id"],))   # noqa: E731
        for i in range(1, len(leaf) + 1):
            if i == len(leaf) or sig(i) != sig(start):
                c1, c2 = first + w * start, first + w * i - 1
                label = leaf[start][1]["pair_id"] if k == "pair" else VALUES[k][leaf[start][0][d]][1]
                ws.cell(r, c1, label)
                if c2 > c1:
                    ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
                for c in range(c1, c2 + 1):
                    ws.cell(r, c).fill, ws.cell(r, c).border = head, box
                    ws.cell(r, c).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                start = i
    r_sc, r_sub = r0 + len(hdr), r0 + len(hdr) + 1
    ws.cell(r_sc, 1, "Jelenetek (alap → szárm.)").font = Font(bold=True)
    ws.cell(r_sub, 1, "Kérdéstípus").font = Font(bold=True)
    for i, (_, p) in enumerate(leaf):
        c1 = first + w * i
        ws.cell(r_sc, c1, f"{p['base']} → {p['derived']}")
        ws.merge_cells(start_row=r_sc, start_column=c1, end_row=r_sc, end_column=c1 + w - 1)
        for j, s in enumerate(SUB):
            ws.cell(r_sub, c1 + j, s)
        for c in range(c1, c1 + w):
            for rr in (r_sc, r_sub):
                ws.cell(rr, c).fill, ws.cell(rr, c).border = head, box
                ws.cell(rr, c).alignment = Alignment(horizontal="center", wrap_text=True)
    for j, typ in enumerate(types):
        r = r_sub + 1 + j
        ws.cell(r, 1, typ)
        for i, (_, p) in enumerate(leaf):
            cell = cells.get((typ, p["pair_id"]))
            for s in range(w):
                c = first + w * i + s
                if cell:
                    ws.cell(r, c, cell[s])
                ws.cell(r, c).border = box
                ws.cell(r, c).alignment = Alignment(horizontal="center")
    ws.column_dimensions["A"].width = 24
    for c in range(first, first + w * len(leaf)):
        ws.column_dimensions[get_column_letter(c)].width = 8
    ws.row_dimensions[r_sub].height = 30
    ws.freeze_panes = ws.cell(r_sub + 1, first)


def csv_rows(keys, types, leaf, cells):
    out = []
    for d, k in enumerate(keys):
        out.append([NAMES[k]] + [x for v, _ in leaf for x in [VALUES[k][v[d]][1]] * len(SUB)])
    out.append([NAMES["pair"]] + [x for _, p in leaf for x in [p["pair_id"]] * len(SUB)])
    out.append(["Jelenetek (alap → szárm.)"] + [x for _, p in leaf for x in [f"{p['base']} → {p['derived']}"] * len(SUB)])
    out.append(["Kérdéstípus"] + list(SUB) * len(leaf))
    for typ in types:
        row = [typ]
        for _, p in leaf:
            cell = cells.get((typ, p["pair_id"]))
            row += list(cell[:3]) if cell else [""] * len(SUB)
        out.append(row)
    return out


def write_expect(ws, built):
    ws.cell(1, 1, "Várt viszony (a pár két válasza): megfordul / azonos").font = Font(bold=True)
    exp = {}
    for _, (_, types, leaf, cells) in built.items():
        for _, p in leaf:
            for typ in types:
                if (typ, p["pair_id"]) in cells:
                    exp[(p["transform"], typ)] = cells[(typ, p["pair_id"])][3]
    rows = [("figure_move", MAIN_TYPES), ("mirror", MAIN_TYPES), ("both", MAIN_TYPES), ("figure_turn", TRAP_TYPES)]
    r = 3
    for tr, types in rows:
        ws.cell(r, 1, VALUES["transform"][tr][1]).font = Font(bold=True)
        for j, typ in enumerate(types):
            ws.cell(r, 2 + 2 * j, typ)
            ws.cell(r, 3 + 2 * j, EXPECT_WORD.get(exp.get((tr, typ)), "–"))
        r += 1
    ws.column_dimensions["A"].width = 16
    return exp


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    answers, truth, scenes, problems = load()
    built, errors = build(answers, truth, scenes)
    errors += check_against_pairs_csv(built)
    if errors:
        sys.exit("Leállás, nem írtam fájlt:\n  " + "\n  ".join(errors[:20]))
    out.mkdir(parents=True)
    titles = {"easy": "Párok – easy (fő kör, fő szöveg)", "hard": "Párok – hard (fő kör, fő szöveg)",
              "l3": "Párok – l3 (fő kör, fő szöveg)", "csapda": "Párok – csapdakör (megfordítás, fő szöveg)"}
    wb = Workbook()
    wb.remove(wb.active)
    for sheet, (keys, types, leaf, cells) in built.items():
        write_sheet(wb.create_sheet(sheet), titles[sheet], keys, types, leaf, cells)
        with open(out / f"mega_pairs_{sheet}.csv", "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(csv_rows(keys, types, leaf, cells))
    write_expect(wb.create_sheet("várt viszony"), built)
    wb.properties.created = wb.properties.modified = FIXED_DATE
    save_reproducible(wb, out / "mega_pairs.xlsx")
    with open(out / "mega_pairs_long.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lap", "par", "alap", "szarmaztatott", "transzformacio", "csalis", "leeses", "csali_szintek",
                    "babuhely", "kerdestipus", "vart", "mindketto_jo", "viszony_vart", "ossz"])
        for sheet, (keys, types, leaf, cells) in built.items():
            for _, p in leaf:
                b = scenes[p["base"]]
                for typ in types:
                    cell = cells.get((typ, p["pair_id"]))
                    if cell:
                        w.writerow([sheet, p["pair_id"], p["base"], p["derived"], p["transform"], b["tricky"],
                                    b["fall"], b["decoys"], b["figure_base"], typ, cell[3], *cell[:3]])
    manifest = {"script_sha256": sha256(__file__), "unparsable_calls": len(problems),
                "inputs": {f"{p}/{f}": sha256(SCORED / p / f) for p in ("main_v3", "pc_v3", "trap_v3")
                           for f in ("calls.csv", "items.csv", "pairs.csv")}
                | {f: sha256(BANK / f) for f in ("pairs.jsonl", "trap_pairs.jsonl")},
                "pairs": {s: len(b[2]) for s, b in built.items()},
                "files": {p.name: sha256(p) for p in sorted(out.iterdir())}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    note = f"; FIGYELEM: {len(problems)} nem értelmezhető hívás – a „megakadt” nem = össz − viszony" if problems else ""
    print(f"Kész: {out} (párok: {manifest['pairs']}){note}")


if __name__ == "__main__":
    main()
