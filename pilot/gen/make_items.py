"""PILOT_01 – itemgenerátor (docs/PILOT_01_spec_v4.md, 2–6. pont).

A lánc 1. lépése:  make_items.py → render_scenes.py → compose_panels.py → run_models.py

Mit csinál:
  - véletlenszerűen (de rögzített seeddel, reprodukálhatóan) jeleneteket sorsol,
  - minden kérdéshez ANALITIKUSAN kiszámolja a helyes választ (tömegközéppont vs. támasz),
  - és kiírja:
      <out>/scenes.jsonl                 mit kell lerajzolni (egy sor = egy kép)
      <out>/items.jsonl                  a kérdések (egy sor = egy item: típus, kép, sablon, opciók, helyes válasz)
      <out>/manifest.json                seed, darabszámok, címke-kiegyensúlyozás
      <out>/prompt_sensitivity_ids.json  a 20 item, amely az alternatív megfogalmazással is lefut

Nem használ Blendert (bpy), sima Python.

Koordináta-rendszer: x = a kamera szerinti bal(-)/jobb(+), y = mélység (a kamera a -y oldalon áll), z = fel.

Futtatás: python make_items.py --seed 20261012 --out ../items/v1
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

# --- Paraméterek -------------------------------------------------------------
MARGIN = 0.15          # biztonsági sáv (spec 2): a tömegközéppont a támasz szélességének legalább
                       # 15%-ával van belül vagy kívül → nincs határeset
B_EASY_MIN = 0.30      # B könnyű szint: |margó| >= 0,30
B_HARD_MAX = 0.30      # B nehéz szint: 0,15 <= |margó| < 0,30
MAX_TRIES = 500_000    # ennyi próbálkozás után feladja a sorsolást (hibát dob)

# színnév → RGB (0–1); a renderelő ezt az RGB-t kapja, a kérdésekben a név szerepel
RGB = {
    "red": (0.75, 0.05, 0.05), "blue": (0.05, 0.15, 0.70), "green": (0.05, 0.50, 0.12),
    "yellow": (0.85, 0.70, 0.05), "purple": (0.40, 0.10, 0.55), "orange": (0.90, 0.35, 0.02),
    "gray": (0.45, 0.45, 0.48),
}
TOWER_COLORS = ["blue", "green", "yellow", "purple", "orange"]   # a piros a különálló kockáé
MARKER_COLORS = ["red", "yellow", "green"]                         # B: a jelölt kocka színe

# =============================================================================
# A irány: hasábtornyok + figura (perspektívaváltás × dőlésirány)
# =============================================================================

BLOCK_H, BLOCK_D = 0.35, 0.6   # hasáb magassága és mélysége (a szélesség sorsolt)
FIG_Y = 1.6                    # a figura távolsága a torony tengelyétől (az asztalon)


def tower_interfaces(blocks):
    """Megvizsgálja a torony minden érintkezési felületét.

    Bemenet: blocks = alulról felfelé a hasábok listája, mindegyik {"x": középpont, "w": szélesség}.
    Az érintkezési felületek ("interface"):
      j = 0  → a legalsó hasáb az asztalon (a támasz a legalsó hasáb talpa),
      j >= 1 → a j. hasáb a (j-1).-en (a támasz a kettő vízszintes átfedése).
    Minden j-re a j. és a fölötte lévő hasábok közös tömegközéppontját (CoM) nézi
    (a tömeg ∝ szélesség, mert a magasság és a mélység azonos).

    Kimenet: [(j, margó, oldal), ...]
      margó > 0: a CoM a támaszon belül van (stabil), < 0: kívül (itt borul);
               a támasz szélességéhez viszonyítva (pl. -0,2 = a szélesség 20%-ával kívül)
      oldal: a CoM a támasz közepéhez képest "left" vagy "right" → ha borul, erre dől
    """
    out = []
    for j in range(len(blocks)):
        load = blocks[j:]                                   # a j. hasáb és minden fölötte
        com = sum(b["x"] * b["w"] for b in load) / sum(b["w"] for b in load)
        if j == 0:
            lo, hi = blocks[0]["x"] - blocks[0]["w"] / 2, blocks[0]["x"] + blocks[0]["w"] / 2
        else:
            a, b = blocks[j - 1], blocks[j]
            lo = max(a["x"] - a["w"] / 2, b["x"] - b["w"] / 2)
            hi = min(a["x"] + a["w"] / 2, b["x"] + b["w"] / 2)
        margin = min(com - lo, hi - com) / (hi - lo)       # > 0 belül, < 0 kívül
        out.append((j, margin, "right" if com > (lo + hi) / 2 else "left"))
    return out


def sample_tower(rng, n):
    """Sorsol egy n hasábos tornyot.

    A legalsó hasáb az x = 0-n áll; minden további hasáb az alatta lévőhöz képest
    véletlenül el van tolva, de legalább 0,2 egységnyi átfedéssel (különben nem is
    lehetne rátenni). A stabilitást itt NEM nézi, azt a classify_tower dönti el.
    """
    blocks = [{"x": 0.0, "w": rng.uniform(0.6, 0.9)}]
    for _ in range(1, n):
        w, prev = rng.uniform(0.45, 0.85), blocks[-1]
        max_shift = (prev["w"] + w) / 2 - 0.2              # >= 0,2 átfedés marad
        blocks.append({"x": prev["x"] + rng.uniform(-max_shift, max_shift), "w": w})
    return blocks


def classify_tower(blocks, level):
    """Eldönti, hogy egy sorsolt torony használható-e, és ha igen, merre dől.

    Feltételek (különben None → a hívó új tornyot sorsol):
      - pontosan EGY érintkezési felület borul, egyértelműen (margó <= -0,15);
      - az összes többi egyértelműen stabil (margó >= 0,15) → nincs határeset;
      - "hard" szinten csalétek is kell: a legnagyobb elcsúszás (a legfeltűnőbb
        túllógás) az ELLENKEZŐ irányba mutat, mint amerre a torony dől. Így nem
        elég ránézni, melyik oldalon lóg ki valami.

    Kimenet: {"fail_interface", "fail_margin", "fall_cam" (dőlés iránya a kamera szerint),
              "dominant_step" (a legnagyobb elcsúszás iránya)}
    """
    ifs = tower_interfaces(blocks)
    failing = [i for i in ifs if i[1] <= -MARGIN]
    if len(failing) != 1 or any(-MARGIN < m < MARGIN for _, m, _ in ifs):
        return None
    j, margin, fall = failing[0]
    steps = [blocks[i]["x"] - blocks[i - 1]["x"] for i in range(1, len(blocks))]
    dominant = "right" if max(steps, key=abs) > 0 else "left"
    if level == "hard" and dominant == fall:
        return None
    return {"fail_interface": j, "fail_margin": round(margin, 3), "fall_cam": fall,
            "dominant_step": dominant}


def flip(side):
    """Bal ↔ jobb csere."""
    return {"left": "right", "right": "left"}[side]


def to_figure_frame(side_cam, angle):
    """Átváltja a kamera szerinti oldalt a figura szerinti oldalra.

    0°: a figura a kamera oldalán áll, ugyanarra néz → az oldal nem változik.
    180°: a figura szemben áll, a kamera felé néz → bal és jobb felcserélődik.
    Ez a perspektívaváltás "helyes megoldása".
    """
    return side_cam if angle == 0 else flip(side_cam)


def make_a(rng):
    """Legenerálja az A irány összes jelenetét és itemét.

    Lépések:
      1. Tornyok sorsolása kvótára: szintenként (easy: 2 hasáb, hard: 3–4) 10 balra
         és 10 jobbra dőlő → 40 jelenet.
      2. Minden jelenethez figura-szög (180° vagy 0°, összesen 30/10 arányban) és egy
         különálló piros kocka a torony bal vagy jobb oldalán. A piros kocka oldala
         csoportonként váltakozik, így az A-S címkék kiegyensúlyozottak, és függetlenek
         a dőlés irányától.
      3. Item-ek jelenetenként: S (piros kocka a figurához képest), P (dőlés a kamerához
         képest), és 20 jelenetnél K (dőlés a figurához képest; 15 × 180°, 5 × 0°).
      4. 10 percepciós kontroll (PC): 4 × hány hasáb, 3 × a felső hasáb színe,
         3 × a figura a kamerával azonos vagy szemközti oldalon áll-e.

    Kimenet: (scenes, items) listák.
    """
    scenes, items = [], []
    # figura-szög terv (szint, dőlésirány) csoportonként: hány 180°-os a 10-ből (össz. 30 × 180°, 10 × 0°)
    angle_plan = {("easy", "left"): 8, ("easy", "right"): 7,
                  ("hard", "left"): 7, ("hard", "right"): 8}
    # K-itemek csoportonként (180°-os db, 0°-os db) → összesen 15 + 5
    k_plan = {("easy", "left"): (4, 1), ("easy", "right"): (4, 1),
              ("hard", "left"): (4, 1), ("hard", "right"): (3, 2)}

    # 1. tornyok sorsolása kvótára
    groups = {}
    for level, sizes in (("easy", [2]), ("hard", [3, 4])):
        need = {"left": 10, "right": 10}
        for _ in range(MAX_TRIES):
            if not any(need.values()):
                break
            blocks = sample_tower(rng, rng.choice(sizes))
            info = classify_tower(blocks, level)
            if info and need[info["fall_cam"]]:
                need[info["fall_cam"]] -= 1
                groups.setdefault((level, info["fall_cam"]), []).append((blocks, info))
        else:
            raise RuntimeError(f"A {level}: quota not filled, left {need}")

    # 2–3. jelenetek és itemek
    sid = 0
    for (level, fall), towers in sorted(groups.items()):
        n180 = angle_plan[(level, fall)]
        angles = [180] * n180 + [0] * (10 - n180)
        rng.shuffle(angles)
        k180, k0 = k_plan[(level, fall)]
        red_toggle = {0: rng.random() < 0.5, 180: rng.random() < 0.5}
        for (blocks, info), angle in zip(towers, angles):
            sid += 1
            scene_id = f"A{sid:03d}"
            colors = rng.sample(TOWER_COLORS, len(blocks))
            # a piros kocka oldala (szög szerinti) csoportonként váltakozik → kiegyensúlyozott S-címkék
            red_toggle[angle] = not red_toggle[angle]
            red_cam = "right" if red_toggle[angle] else "left"
            # a kockát a torony legszélső pontján túlra tesszük, hogy ne érjen hozzá
            extent = (max(b["x"] + b["w"] / 2 for b in blocks) if red_cam == "right"
                      else -min(b["x"] - b["w"] / 2 for b in blocks))
            red_x = (extent + 0.35 + rng.uniform(0, 0.3)) * (1 if red_cam == "right" else -1)
            scene = {
                "scene_id": scene_id, "kind": "tower", "direction": "A", "level": level,
                "blocks": [{"x": round(b["x"], 4), "w": round(b["w"], 4), "d": BLOCK_D,
                            "h": BLOCK_H, "color": c, "rgb": RGB[c]}
                           for b, c in zip(blocks, colors)],
                "red_cube": {"x": round(red_x, 4), "y": round(rng.uniform(-0.3, 0.3), 4),
                             "size": 0.3, "rgb": RGB["red"]},
                "figure": {"angle": angle, "x": 0.0, "y": FIG_Y if angle == 180 else -FIG_Y},
                "label_info": info,
            }
            scenes.append(scene)
            common = {"direction": "A", "level": level, "scene_id": scene_id,
                      "image": f"images/{scene_id}.png", "options": ["left", "right"],
                      "chance": 0.5, "figure_angle": angle}
            # S: tiszta perspektíva (a piros kocka a figurához képest)
            items.append({**common, "item_id": f"{scene_id}-S", "type": "S",
                          "template": "A-S", "gold": to_figure_frame(red_cam, angle)})
            # P: tiszta fizika (a dőlés iránya a kamerához képest)
            items.append({**common, "item_id": f"{scene_id}-P", "type": "P",
                          "template": "A-P", "gold": info["fall_cam"]})
            # K: kombinált (a dőlés iránya a figurához képest), csak a k_plan szerinti jeleneteknél
            if angle == 180 and k180 > 0 or angle == 0 and k0 > 0:
                if angle == 180:
                    k180 -= 1
                else:
                    k0 -= 1
                items.append({**common, "item_id": f"{scene_id}-K", "type": "K",
                              "template": "A-K",
                              "gold": to_figure_frame(info["fall_cam"], angle)})

    # 4. percepciós kontrollok: 4 × hány hasáb, 3 × felső szín, 3 × figura oldala
    pc_scenes = rng.sample(scenes, 10)
    for i, sc in enumerate(pc_scenes):
        base = {"direction": "A", "level": sc["level"], "scene_id": sc["scene_id"],
                "image": f"images/{sc['scene_id']}.png", "type": "PC",
                "figure_angle": sc["figure"]["angle"]}
        if i < 4:
            items.append({**base, "item_id": f"{sc['scene_id']}-PC-count", "template": "A-PC-count",
                          "options": None, "chance": None, "gold": str(len(sc["blocks"]))})
        elif i < 7:
            items.append({**base, "item_id": f"{sc['scene_id']}-PC-top", "template": "A-PC-top",
                          "options": None, "chance": None, "gold": sc["blocks"][-1]["color"]})
        else:
            items.append({**base, "item_id": f"{sc['scene_id']}-PC-side", "template": "A-PC-side",
                          "options": ["same", "opposite"], "chance": 0.5,
                          "gold": "same" if sc["figure"]["angle"] == 0 else "opposite"})
    return scenes, items

# =============================================================================
# B irány: kockákból összeragasztott tárgyak (forgatás × megáll-e)
# Egy tárgy = cellák listája a képsíkban: (x, z, marker), ahol marker = a jelölt
# (eltérő színű) kocka-e. A mélység mindig egy kocka.
# =============================================================================


def norm(cells):
    """Normalizálás: eltolja a cellákat, hogy a legkisebb x és z 0 legyen, és rendezi
    őket. Így két azonos alak mindig ugyanazt a tuple-t adja (összehasonlítható), és
    z = 0 a legalsó sor, vagyis ami az asztalon fekszik."""
    mx, mz = min(c[0] for c in cells), min(c[1] for c in cells)
    return tuple(sorted((x - mx, z - mz, m) for x, z, m in cells))


def shape(cells):
    """Csak az alak (koordináták), a jelölés nélkül – alak-összehasonlításhoz."""
    return frozenset((x, z) for x, z, _ in cells)


def rot_cw(cells):
    """90°-os forgatás az óramutató irányában, a kamerából nézve: (x, z) → (z, -x)."""
    return norm([(z, -x, m) for x, z, m in cells])


def rot_ccw(cells):
    """90°-os forgatás az óramutatóval szemben, a kamerából nézve: (x, z) → (-z, x)."""
    return norm([(-z, x, m) for x, z, m in cells])


def mirror(cells):
    """Bal-jobb tükrözés a képsíkban: (x, z) → (-x, z). Ebből lesz a B-S rossz válasza."""
    return norm([(-x, z, m) for x, z, m in cells])


def random_poly(rng, n):
    """Sorsol egy n kockából álló, összefüggő tárgyat: egy kockából indul, és mindig
    egy már meglévő kocka mellé tesz egy újat. Egy véletlen kocka lesz a jelölt."""
    cells = {(0, 0)}
    while len(cells) < n:
        x, z = rng.choice(sorted(cells))
        dx, dz = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        cells.add((x + dx, z + dz))
    marker = rng.choice(sorted(cells))
    return norm([(x, z, (x, z) == marker) for x, z in cells])


def is_chiral(cells):
    """Igaz, ha a tárgy tükörképe forgatással NEM állítható elő.

    Csak ilyen tárgy használható a B-S itemben, különben a tükörkép-panel valójában
    szintén helyes válasz lenne. (Ezért kell legalább 4 kocka: a 3 kockás alakok
    mind tükörszimmetrikusak.)"""
    rots, c = [], cells
    for _ in range(4):
        rots.append(shape(c))
        c = rot_cw(c)
    return shape(mirror(cells)) not in rots


def poly_margin(cells):
    """Megáll-e a tárgy, ha a legalsó sorára állítjuk?

    A támasz az asztalt érintő kockák (z = 0) által lefedett x-tartomány; a CoM a
    kockák középpontjainak átlaga (egyforma kockák). Kimenet: előjeles margó a támasz
    szélességéhez viszonyítva, ahogy a tower_interfaces-nél (> 0 megáll, < 0 feldől)."""
    bottom = [x for x, z, _ in cells if z == 0]
    lo, hi = min(bottom) - 0.5, max(bottom) + 0.5
    com = sum(x for x, _, _ in cells) / len(cells)
    return min(com - lo, hi - com) / (hi - lo)


def make_b(rng):
    """Legenerálja a B irány összes jelenetét és itemét.

    Lépések:
      1. Tárgyak sorsolása kvótára: szintenként (easy: 4 kocka, hard: 5) 10 megálló és
         10 feldőlő → 40 (tárgy, forgatás) pár. Egy pár akkor jó, ha
           - a tárgy királis (is_chiral),
           - van egyértelműen stabil kiinduló helyzete (pose0, margó >= 0,15),
           - az elforgatott helyzet margója a szintnek megfelelő sávba esik,
           - ez a (tárgy, forgatás) pár még nem szerepelt.
      2. Páronként 5 kép-specifikáció: orig_table (kiinduló helyzet az asztalon),
         rot_table (elforgatva az asztalon), és a panelhez orig/rot/mirror lebegve,
         valamint egy panel-specifikáció (a helyes panel 1 vagy 2, váltakozva).
      3. Itemek páronként: S (melyik panel a helyes forgatás), P (az elforgatott tárgy
         megáll-e; a kép a rot_table) és 20 párnál K (ugyanez, de a képen a kiinduló
         helyzet látszik, a forgatást el kell képzelni). A K és a P helyes válasza azonos.
      4. 10 percepciós kontroll: 5 × hány kocka, 5 × a jelölt kocka színe.

    Kimenet: (scenes, items) listák.
    """
    scenes, items = [], []
    sizes = {"easy": 4, "hard": 5}

    # 1. (tárgy, forgatás) párok sorsolása kvótára
    groups, seen = {}, set()
    for level in ("easy", "hard"):
        need = {"stay": 10, "fall": 10}
        for _ in range(MAX_TRIES):
            if not any(need.values()):
                break
            poly = random_poly(rng, sizes[level])
            if not is_chiral(poly):
                continue
            # kiinduló helyzet: a 4 lehetséges tájolás közül egy egyértelműen stabil
            poses = [poly, rot_cw(poly), rot_cw(rot_cw(poly)), rot_ccw(poly)]
            stable = [p for p in poses if poly_margin(p) >= MARGIN]
            if not stable:
                continue
            pose0 = rng.choice(stable)
            rot_dir = rng.choice(["clockwise", "counterclockwise"])
            rotated = rot_cw(pose0) if rot_dir == "clockwise" else rot_ccw(pose0)
            m = poly_margin(rotated)
            if level == "easy" and abs(m) < B_EASY_MIN:
                continue
            if level == "hard" and not (MARGIN <= abs(m) < B_HARD_MAX):
                continue
            label = "stay" if m > 0 else "fall"
            key = (shape(pose0), rot_dir)
            if need[label] and key not in seen:
                seen.add(key)
                need[label] -= 1
                groups.setdefault((level, label), []).append(
                    (pose0, rot_dir, rotated, round(m, 3)))
        else:
            raise RuntimeError(f"B {level}: quota not filled, left {need}")

    # 2–3. kép-specifikációk és itemek
    sid = 0
    for (level, label), objs in sorted(groups.items()):
        k_left = 5                                         # csoportonként 5 K-item → összesen 20
        for idx, (pose0, rot_dir, rotated, m) in enumerate(objs):
            sid += 1
            base_id = f"B{sid:03d}"
            marker = rng.choice(MARKER_COLORS)
            correct_panel = "1" if idx % 2 == 0 else "2"  # a helyes panel helye váltakozik
            look = {"main_rgb": RGB["gray"], "marker_rgb": RGB[marker], "marker_color": marker}
            renders = {
                "orig_table": pose0, "rot_table": rotated,
                "orig_float": pose0, "rot_float": rotated, "mirror_float": mirror(rotated),
            }
            for suffix, cells in renders.items():
                scenes.append({"scene_id": f"{base_id}_{suffix}", "kind": "poly",
                               "direction": "B", "level": level,
                               "cells": [list(c) for c in cells],
                               "on_table": suffix.endswith("table"), **look})
            panel = {"panel_id": f"{base_id}_panel", "original": f"{base_id}_orig_float",
                     "1": f"{base_id}_rot_float" if correct_panel == "1" else f"{base_id}_mirror_float",
                     "2": f"{base_id}_mirror_float" if correct_panel == "1" else f"{base_id}_rot_float"}
            scenes.append({"scene_id": panel["panel_id"], "kind": "panel", "direction": "B",
                           "level": level, **panel})
            common = {"direction": "B", "level": level, "object_id": base_id,
                      "rotation": rot_dir, "rot_margin": m}
            # S: tiszta forgatás (panelválasztás)
            items.append({**common, "item_id": f"{base_id}-S", "type": "S", "template": "B-S",
                          "scene_id": panel["panel_id"], "image": f"images/{base_id}_panel.png",
                          "options": ["1", "2"], "chance": 0.5, "gold": correct_panel})
            # P: tiszta fizika (a már elforgatott tárgy látszik)
            items.append({**common, "item_id": f"{base_id}-P", "type": "P", "template": "B-P",
                          "scene_id": f"{base_id}_rot_table",
                          "image": f"images/{base_id}_rot_table.png",
                          "options": ["stay", "fall"], "chance": 0.5, "gold": label})
            # K: kombinált (a kiinduló helyzet látszik, a forgatást el kell képzelni)
            if k_left > 0:
                k_left -= 1
                items.append({**common, "item_id": f"{base_id}-K", "type": "K",
                              "template": "B-K", "scene_id": f"{base_id}_orig_table",
                              "image": f"images/{base_id}_orig_table.png",
                              "options": ["stay", "fall"], "chance": 0.5, "gold": label})

    # 4. percepciós kontrollok: 5 × hány kocka, 5 × a jelölt kocka színe (az orig_table képen)
    objs = sorted({it["object_id"] for it in items})
    for i, oid in enumerate(rng.sample(objs, 10)):
        sc = next(s for s in scenes if s["scene_id"] == f"{oid}_orig_table")
        base = {"direction": "B", "level": sc["level"], "object_id": oid, "type": "PC",
                "scene_id": sc["scene_id"], "image": f"images/{sc['scene_id']}.png",
                "options": None, "chance": None}
        if i < 5:
            items.append({**base, "item_id": f"{oid}-PC-count", "template": "B-PC-count",
                          "gold": str(len(sc["cells"]))})
        else:
            items.append({**base, "item_id": f"{oid}-PC-marker", "template": "B-PC-marker",
                          "gold": sc["marker_color"]})
    return scenes, items


def main():
    """Parancssori belépési pont: legenerálja A-t és B-t, kiírja a fájlokat.

    Egy meglévő items.jsonl-t soha nem ír felül (új verzióhoz új --out kell).
    A kiírt manifest.json-ból ellenőrizhető a darabszám és a címkék egyensúlya.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261012)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "items" / "v1"))
    a = ap.parse_args()
    out = Path(a.out)
    if (out / "items.jsonl").exists():
        raise SystemExit(f"{out} already has items.jsonl; use a new --out (never overwrite)")
    out.mkdir(parents=True, exist_ok=True)

    rng = random.Random(a.seed)        # minden véletlen ebből jön → ugyanaz a seed = ugyanazok az itemek
    sa, ia = make_a(rng)
    sb, ib = make_b(rng)
    scenes, items = sa + sb, ia + ib
    with (out / "scenes.jsonl").open("w") as f:
        for s in scenes:
            f.write(json.dumps(s) + "\n")
    with (out / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    # spec 8: 20 rögzített item (10 A, 10 B) az alternatív megfogalmazáshoz; S/P/K vegyesen
    ps_ids = []
    for d in ("A", "B"):
        pool = [it["item_id"] for it in items if it["direction"] == d and it["type"] in "SPK"]
        ps_ids += rng.sample(pool, 10)
    (out / "prompt_sensitivity_ids.json").write_text(json.dumps(ps_ids, indent=1))
    balance = Counter((it["direction"], it["type"], it["level"], str(it["gold"])) for it in items)
    manifest = {
        "seed": a.seed, "spec": "docs/PILOT_01_spec_v4.md", "margin": MARGIN,
        "b_easy_min": B_EASY_MIN, "b_hard_max": B_HARD_MAX,
        "n_scenes": len(scenes), "n_items": len(items),
        "items_by_type": dict(Counter(f"{it['direction']}-{it['type']}" for it in items)),
        "balance": {"|".join(k): v for k, v in sorted(balance.items())},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest["items_by_type"]), f"scenes={len(scenes)}")


if __name__ == "__main__":
    main()
