"""PILOT_02 – szabályalapú leképezés-ellenőrzés a gondolatmenetekben (A-S, A-K, A-S-trap, A-K-trap; minden hívás).

Kérdés: a 10-es kézi minta helyett az összes hívásra megállapítani, hogy a gondolatmenet
    1. merre nézőnek írja le a bábut (a kamera felé = „le/dél/toward camera”, vagy attól el = „fel/észak/away”);
    2. milyen bal–jobb leképezést mond ki a bábu és a kép között (tükröz vagy nem);
    3. (csak K-típusoknál) merre dőlőnek mondja a tornyot a képen;
és ezek helyesek-e a jelenet adatai szerint. Ebből a rossz válaszokra kategóriajelölt:
    FIGURE (hibás irány) → FRAME (helyes irány, hibás leképezés) → PHYS (helyes leképezés, hibás dőlés; csak K)
    → egyéb (minden kimondott lépés helyes) → nem eldönthető (nincs leképezés-mondat).

Döntések (hallgató, 2026-11-29): D1 hatókör: ahol a szabály értelmezhető – A-S, A-K, A-S-trap, A-K-trap (az A-PC
típusok kimaradnak: ott a válasz maga az irány); D2 a gondolatmenet utolsó kijelentő egysége számít, a „?”-re végződő
egységek csak akkor, ha nincs kijelentő (külön jelölve); D3 (a) a dőlés-szakasz 80%-os lefedettségi feltétellel;
D4 (a) 30 elemes vak ellenőrzés; D5 (a) az új ábra a főszövegbe, a 10-es mintás 5.7 a függelékbe.
Címke: utólagos, szabályalapú, a kézi kódolást kiegészítő elemzés.

Egység: a readable_v3 a gondolatmenetet listaelemekre (mondat/sor) bontva tárolja; a script ezeket nézi, sorvégi pont
nem kell. A modell következetesen az „észak = fel” konvenciót használja: east = a kép jobb oldala.

Bemenet:  analysis/readable_v3/{main_v3__A-S, main_v3__A-K, trap_v3__A-S-trap, trap_v3__A-K-trap}.json (variant = main)
          analysis/error_codes_v3/codes_v3.csv (összevetés a kézi kódokkal)
Kimenet:  analysis/mapping_v3/calls.csv, summary.md, manifest.json,
          validation/blind_30.md, validation/blind_30_codes.csv (kitöltendő), validation/key_30.json (a script
          döntései; lenyomata a manifestben, a kitöltés előtt rögzítve)
Ha a kimeneti mappa létezik, leáll. Bájtra reprodukálható (rögzített seedek, nincs időbélyeg).
Futtatás (a pipeline/ mappából):  python3 mapping_v3.py
"""
import csv
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
PILOT = HERE.parent
SRC = PILOT / "analysis" / "readable_v3"
CODES = PILOT / "analysis" / "error_codes_v3" / "codes_v3.csv"
OUT = PILOT / "analysis" / "mapping_v3"
FILES = {"A-S": "main_v3__A-S.json", "A-K": "main_v3__A-K.json",
         "A-S-trap": "trap_v3__A-S-trap.json", "A-K-trap": "trap_v3__A-K-trap.json"}
K_TYPES = {"A-K", "A-K-trap"}
FALL_COVERAGE_MIN = 0.80            # D3: e alatt a dőlés-szakasz nem kerül a kategóriákba
BOOT_N, BOOT_SEED = 10_000, 1       # mint a score.py-ban
BLIND_N, BLIND_SEED = 30, 30

# ------------------------------------------------------------------ minták (kis- és nagybetű nem számít)
SIDE = r"(left|right)"
FIG_SIDE = re.compile(r"\b(?:its|his|her|their|your|(?:the\s+)?figure'?s)\s+" + SIDE
                      + r"|(?:^|[,;:]\s*|\bso\s+|\bthen\s+)" + SIDE + r"\s+is\b", re.I)   # „…, left is west”
IMG_SIDE = re.compile(r"\bimage'?s?\s+" + SIDE + r"|\b" + SIDE + r"\s+(?:side\s+)?(?:of|in)\s+(?:the\s+)?image"
                      r"|\b(?:our|viewer'?s|camera'?s)\s+" + SIDE + r"|\b(east|west)\b", re.I)
FACE_UP = re.compile(r"\bfac(?:es|ing|e)\s+(?:up|upward|upwards|north|away\s+from\s+(?:the\s+)?(?:camera|us|viewer))", re.I)
FACE_DOWN = re.compile(r"\bfac(?:es|ing|e)\s+(?:down|downward|downwards|south|toward[s]?\s+(?:the\s+)?(?:camera|us|viewer))",
                       re.I)
FALL_DIR = re.compile(r"\b(?:fall|falls|falling|topple|topples|tip|tips|tilt|tilts|lean|leans|collapse|collapses)\b"
                      r"[^?]*?\b(?:to|toward|towards)\s+(?:the\s+)?(left|right|east|west|red|blue)\b", re.I)
COMPASS = {"east": "right", "west": "left"}


def side_of(match):
    """Egy találat első kitöltött csoportja, a fő irányokat bal/jobbra fordítva."""
    word = next(g for g in match.groups() if g).lower()
    return COMPASS.get(word, word)


def last_value(units, extract):
    """D2: az utolsó kijelentő egység értéke; ha nincs, az utolsó kérdőé (jelölve). Visszaad: (érték, mondat, kérdő-e,
    ingadozik-e = a kijelentő egységek között több különböző érték volt)."""
    decl, ques = [], []
    for u in units:
        v = extract(u)
        if v is not None:
            (ques if u.rstrip().endswith("?") else decl).append((v, u))
    pool, from_q = (decl, False) if decl else (ques, True)
    if not pool:
        return None, "", False, False
    return pool[-1][0], pool[-1][1], from_q, len({v for v, _ in decl}) > 1


def mapping_of(unit):
    """Leképezés egy egységben: a bábu-oldali kifejezések egyetlen oldalt, a kép-oldaliak egyetlen oldalt jelölnek
    (több egyező kifejezés is lehet, pl. „figure's left = west = left side of image”) → 'mirror' vagy 'same'."""
    fig = {side_of(m) for m in FIG_SIDE.finditer(unit)}
    img = {side_of(m) for m in IMG_SIDE.finditer(unit)}
    if len(fig) == 1 and len(img) == 1:
        return "mirror" if fig != img else "same"
    return None


def facing_of(unit):
    """A bábu iránya a kamerához: 'camera' (le/dél/felé) vagy 'away' (fel/észak/el); ha mindkettő szerepel: None."""
    down, up = bool(FACE_DOWN.search(unit)), bool(FACE_UP.search(unit))
    return "camera" if down and not up else "away" if up and not down else None


def fall_of(unit, red_side):
    """Dőlésirány a képen (bal/jobb). Bábu-oldali kifejezést tartalmazó egységet kihagy (az a bábu nézőpontja)."""
    if FIG_SIDE.search(unit):
        return None
    m = list(FALL_DIR.finditer(unit))
    if not m:
        return None
    word = m[-1].group(1).lower()
    if word in ("red", "blue"):                     # a kockák felé: a piros kocka oldala a jelenetből
        return red_side if word == "red" else {"left": "right", "right": "left"}[red_side]
    return COMPASS.get(word, word)


def analyse(rec, qtype):
    sc = rec["scene"]
    faces_camera = (sc["figure_base"] == "180") == (sc["facing"] == "toward")
    want_map = "mirror" if faces_camera else "same"
    want_face = "camera" if faces_camera else "away"
    units = rec["thinking"]
    m, m_unit, m_q, m_waver = last_value(units, mapping_of)
    f, f_unit, _, _ = last_value(units, facing_of)
    row = {"type": qtype, "item_id": rec["item_id"], "rep": rec["rep"],
           "group": rec["item_id"].rsplit("-", 1)[0],           # a jelenet: az item azonosítója a típusjel nélkül
           "figure_base": sc["figure_base"], "facing": sc["facing"], "faces_camera": int(faces_camera),
           "difficulty": sc["difficulty"], "correct": int(bool(rec["correct"])),
           "map_stated": m or "", "map_ok": "" if m is None else int(m == want_map), "map_from_question": int(m_q),
           "map_waver": int(m_waver), "face_stated": f or "", "face_ok": "" if f is None else int(f == want_face),
           "fall_stated": "", "fall_ok": "", "map_unit": m_unit, "face_unit": f_unit, "fall_unit": ""}
    if qtype in K_TYPES:
        d, d_unit, _, _ = last_value(units, lambda u: fall_of(u, sc["red_side"]))
        row.update(fall_stated=d or "", fall_ok="" if d is None else int(d == sc["fall_direction"]), fall_unit=d_unit)
    return row


def category(row, use_fall):
    """A rossz válasz kategóriajelöltje, a kódkönyv döntési sorrendjében."""
    if row["face_ok"] == 0:
        return "FIGURE"
    if row["map_ok"] == "":
        return "nem eldönthető"
    if row["map_ok"] == 0:
        return "FRAME"
    if use_fall and row["type"] in K_TYPES and row["fall_ok"] == 0:
        return "PHYS"
    return "egyéb"


def boot_share(rows, pred):
    """Arány és 95%-os intervallum jelenet-szintű bootstrappel (a jelenet = item csoportja a pár nélkül)."""
    by = defaultdict(list)
    for r in rows:
        by[r["group"]].append(int(pred(r)))
    groups = sorted(by)
    rng = random.Random(BOOT_SEED)
    vals = []
    for _ in range(BOOT_N):
        pick = rng.choices(groups, k=len(groups))
        n = sum(len(by[g]) for g in pick)
        vals.append(sum(sum(by[g]) for g in pick) / n if n else 0.0)
    vals.sort()
    p = sum(sum(v) for v in by.values()) / sum(len(v) for v in by.values())
    return p, vals[int(0.025 * BOOT_N)], vals[int(0.975 * BOOT_N) - 1]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if OUT.exists():
        sys.exit(f"{OUT} már létezik – nem írom felül")
    rows, recs = [], {}
    for qtype, fname in FILES.items():
        for rec in json.loads((SRC / fname).read_text(encoding="utf-8")):
            if rec["variant"] != "main":
                continue
            rows.append(analyse(rec, qtype))
            recs[(rec["item_id"], rec["rep"])] = rec

    # D3: a dőlés-szakasz lefedettsége a K-típusok rossz válaszain
    k_wrong = [r for r in rows if r["type"] in K_TYPES and not r["correct"]]
    fall_cov = sum(r["fall_stated"] != "" for r in k_wrong) / len(k_wrong)
    use_fall = fall_cov >= FALL_COVERAGE_MIN
    for r in rows:
        r["category"] = "" if r["correct"] else category(r, use_fall)

    OUT.mkdir(parents=True)
    cols = list(rows[0])
    with (OUT / "calls.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # ---------------------------------------------------------------- összesítés
    md = ["# Leképezés-ellenőrzés – mapping_v3", "",
          "Szabályalapú, utólagos elemzés a gondolatmenetekről (fő megfogalmazás). A kategória a rossz válaszokra "
          "jelölt, nem kézi kód. Intervallum: 95%, jelenet-szintű bootstrap.", "",
          f"A-K dőlés-szakasz lefedettsége a K-típusok rossz válaszain: {fall_cov:.3f} → "
          f"{'bekerül a kategóriákba' if use_fall else 'NEM kerül be (80% alatt)'}.", "",
          "## Lefedettség és helyesség (minden hívás)", "",
          "| típus | bábu a kamera felé | válasz | n | leképezés kimondva | ebből helyes | irány kimondva | ebből helyes |",
          "|---|---|---|---|---|---|---|---|"]
    for qtype in FILES:
        for fc in (0, 1):
            for corr in (1, 0):
                sel = [r for r in rows if r["type"] == qtype and r["faces_camera"] == fc and r["correct"] == corr]
                if not sel:
                    continue
                ms = [r for r in sel if r["map_ok"] != ""]
                fs = [r for r in sel if r["face_ok"] != ""]
                md.append(f"| {qtype} | {'igen' if fc else 'nem'} | {'helyes' if corr else 'rossz'} | {len(sel)} | "
                          f"{len(ms)} | {sum(r['map_ok'] for r in ms)} | {len(fs)} | {sum(r['face_ok'] for r in fs)} |")
    md += ["", "## A rossz válaszok kategóriái", "",
           "| típus | bábu a kamera felé | n | FIGURE | FRAME | PHYS | egyéb | nem eldönthető | FRAME aránya (95% CI) |",
           "|---|---|---|---|---|---|---|---|---|"]
    cats = ["FIGURE", "FRAME", "PHYS", "egyéb", "nem eldönthető"]
    for qtype in FILES:
        for fc in (0, 1, None):
            sel = [r for r in rows if r["type"] == qtype and not r["correct"] and (fc is None or r["faces_camera"] == fc)]
            if not sel:
                continue
            c = Counter(r["category"] for r in sel)
            p, lo, hi = boot_share(sel, lambda r: r["category"] == "FRAME")
            lab = "mind" if fc is None else ("igen" if fc else "nem")
            md.append(f"| {qtype} | {lab} | {len(sel)} | " + " | ".join(str(c[k]) for k in cats)
                      + f" | {p:.3f} ({lo:.3f}–{hi:.3f}) |")

    # összevetés a kézi kódokkal (codes_v3: a 110-es minta ezen típusú elemei)
    manual = [r for r in csv.DictReader(CODES.open(encoding="utf-8")) if r["type"] in FILES]
    idx = {(r["item_id"], str(r["rep"])): r for r in rows}
    to_cat = {"FRAME": "FRAME", "FIGURE": "FIGURE", "PHYS": "PHYS", "GUESS": "egyéb", "SCENE": "egyéb"}
    pairs = [(to_cat.get(m["primary"], m["primary"]), idx[(m["item_id"], m["rep"])]["category"])
             for m in manual if (m["item_id"], m["rep"]) in idx]
    agree = sum(a == b for a, b in pairs)
    md += ["", "## Összevetés a kézi kódokkal (110-es minta, ezek a típusok)", "",
           f"Egyezés: {agree}/{len(pairs)} (GUESS és SCENE → „egyéb”).", "",
           "| kézi kód | script kategória | db |", "|---|---|---|"]
    for (a, b), n in sorted(Counter(pairs).items()):
        md.append(f"| {a} | {b} | {n} |")

    # ---------------------------------------------------------------- vak ellenőrzés (D4)
    rng = random.Random(BLIND_SEED)
    strata = defaultdict(list)
    for r in rows:
        strata[(r["correct"], r["faces_camera"])].append(r)
    blind = []
    for key in sorted(strata):
        pool = sorted(strata[key], key=lambda r: (r["type"], r["item_id"], int(r["rep"])))
        blind += rng.sample(pool, BLIND_N // 4 + (1 if key == (0, 1) else 0) + (1 if key == (0, 0) else 0))
    blind = blind[:BLIND_N]
    rng.shuffle(blind)
    vdir = OUT / "validation"
    vdir.mkdir()
    sheet = ["# Vak ellenőrzés – 30 gondolatmenet", "",
             "Minden elemnél a gondolatmenet **utolsó kijelentő** (nem „?”-re végződő) mondata számít; ha nincs ilyen, "
             "az utolsó kérdő. Töltsd ki a `blind_30_codes.csv`-t:",
             "- **lekepezes:** tükröz / nem / nincs (a bábu bal–jobb oldala és a kép bal–jobb oldala között);",
             "- **irany:** kamera (a bábu a kamera felé / lefelé / dél) / el (fel / észak / a kamerától el) / nincs;",
             "- **doles:** csak K-típusnál: bal / jobb / nincs (merre dől a torony a képen, a modell szerint).",
             "A jelenet adatai és a helyes válasz szándékosan nincsenek itt: a modell *állítását* kódold, ne a helyességét.", ""]
    with (vdir / "blind_30_codes.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["blind_id", "type", "lekepezes", "irany", "doles"])
        for i, r in enumerate(blind, 1):
            w.writerow([f"V{i:02d}", r["type"], "", "", ""])
            rec = recs[(r["item_id"], r["rep"])]
            sheet += [f"## V{i:02d} – {r['type']}", "", "> " + rec["question"].replace("\n", " "), ""]
            sheet += [f"{n}. {u}" for n, u in enumerate(rec["thinking"], 1)] + [""]
    (vdir / "blind_30.md").write_text("\n".join(sheet) + "\n", encoding="utf-8")
    key = [{"blind_id": f"V{i:02d}", "item_id": r["item_id"], "rep": r["rep"], "type": r["type"],
            "lekepezes": {"mirror": "tükröz", "same": "nem", "": "nincs"}[r["map_stated"]],
            "irany": {"camera": "kamera", "away": "el", "": "nincs"}[r["face_stated"]],
            "doles": {"left": "bal", "right": "jobb", "": "nincs"}[r["fall_stated"]] if r["type"] in K_TYPES else ""}
           for i, r in enumerate(blind, 1)]
    (vdir / "key_30.json").write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    (OUT / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    manifest = {"script_sha256": sha256(__file__), "fall_coverage": round(fall_cov, 4), "use_fall": use_fall,
                "inputs": {f: sha256(SRC / f) for f in FILES.values()} | {"codes_v3.csv": sha256(CODES)},
                "key_30_sha256": sha256(vdir / "key_30.json"), "boot_n": BOOT_N, "boot_seed": BOOT_SEED,
                "blind_seed": BLIND_SEED}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"kész: {OUT} ({len(rows)} hívás; dőlés-lefedettség {fall_cov:.3f})", file=sys.stderr)


if __name__ == "__main__":
    main()
