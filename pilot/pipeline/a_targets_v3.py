"""PILOT_02 – az új A item bank 1. darabja: a kiosztás (célok és párok), torony nélkül.

Egy köteg 36 alapjelenet és 36 származtatott cél (72 fő körbeli jelenet) és a 36 pár.
A tornyok, a képek és az itemek a későbbi darabokban készülnek.
Terv: docs/PILOT_02_generator_plan_v5.md, 4. pont, 7.1; G1, G8.
"""
import hashlib
import itertools
import random
from collections import Counter

A_SEED = 3                                   # hallgató, 2026-11-19
LEVELS = ("easy", "hard", "l3")              # G4; az l3 tornyai külön tervben
TRANSFORMS = ("figure_move", "mirror", "both")   # a fő kör transzformációi (4. pont)
PER_GROUP = 4                                # alapjelenet (szint, transzformáció) csoportonként
EASY_BLOCKS = 2
# a „hard” csoport 4 alapjelenete: (hasábszám, trükkös) keresztezve (hallgató, 2026-11-21: a hard fele trükkös)
HARD_KINDS = ((3, True), (3, False), (4, True), (4, False))
L3_BLOCKS = 6                                # minden l3-torony 6 hasábos (hallgató, 2026-11-21)
# az l3 csoport 4 alapjelenetének leesése: az instabil hasáb az 1. mélységen ("low") vagy mélyebben ("high"),
# fele-fele (hallgató, 2026-11-22); meg kell egyeznie az l3_sampler.FALLS értékeivel
FALL_KINDS = ("low", "low", "high", "high")
OFFSET_MAX = 15.0                            # a bábu szórása fokban (mint eddig)
SUN_MAX = 40.0                               # a nap oldaliránya egyenletesen [−40°; 40°] (hallgató, 2026-11-22)
# a háttal a kamerának ülő bábu extra elfordítása (fok, véletlen előjellel; hallgató, 2026-11-22): a fő körben
# ez a közeli (0°), a torony felé néző bábu; a túloldali bábu a kamera felé néz, nem fordul
YAW_NEAR = (10.0, 20.0)

# egy cella: (dőlésirány, piros oldal, bábuhely); bábuhely 0 = közel, 180 = távol
DIRECTIONS, SIDES, FIGURE_BASES = ("left", "right"), ("left", "right"), (0, 180)
CELLS = list(itertools.product(DIRECTIONS, SIDES, FIGURE_BASES))   # 8 cella, rögzített sorrendben


def stream(batch, name):
    """Névvel azonosított véletlenszám-folyam (G8): a seed az A_SEED-ből, a köteg sorszámából
    és a névből készül (SHA-256). Így egy új folyam a többit nem csúsztatja el,
    és a k. köteg ugyanaz marad, akárhány köteget generálunk.
    (A Python beépített hash() függvénye futásonként változik, ezért nem jó ide.)"""
    digest = hashlib.sha256(f"{A_SEED}|{batch}|{name}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _other(value, pair):
    """A kételemű pair másik eleme."""
    return pair[1] if value == pair[0] else pair[0]


def apply(cell, transform):
    """A cella a transzformáció után (4. pont, táblázat):
    figure_move: bábuhely csere; mirror: dőlés és piros oldal csere; both: mindhárom."""
    direction, red, figure = cell
    if transform in ("mirror", "both"):
        direction, red = _other(direction, DIRECTIONS), _other(red, SIDES)
    if transform in ("figure_move", "both"):
        figure = _other(figure, FIGURE_BASES)
    if transform not in TRANSFORMS:
        raise ValueError(f"ismeretlen transzformáció: {transform}")
    return (direction, red, figure)


def cell_pairs(transform):
    """A 8 cella 4 párba rendezve: (c, apply(c)). Mivel a csere fixpont nélküli és
    kétszer alkalmazva visszaad, minden cella pontosan egy párban van."""
    pairs, seen = [], set()
    for c in CELLS:
        if c in seen:
            continue
        d = apply(c, transform)
        pairs.append((c, d))
        seen.update((c, d))
    return pairs


def build_batch(batch):
    """Egy köteg: 36 alapjelenet + 36 származtatott cél és a 36 pár.

    Csoportonként (szint × transzformáció) a 4 cellapár mindegyikéből az "assign" folyam
    sorsolja, melyik cella az alapjelenet; a másik a származtatotté.
    A „hard” csoportban a HARD_KINDS (hasábszám × trükkös) a "blocks" folyammal keverve kerül
    a 4 alapjelenetre (külön folyam, hogy a kiosztás változása ne csúsztassa el; hallgató, 2026-11-20);
    a pár örökli. Az easy szinten 2 hasáb, nem trükkös. Az l3-nál 6 hasáb, a trükkösség nem tényező
    (None; a csali megengedett), és a FALL_KINDS a saját "falls" folyammal keverve kerül a 4 alapjelenetre;
    a pár örökli. Az easy és hard szinten a fall None.
    A bábu szórása (figure_offset) a "figure" folyamból; a pár örökli (hallgató, 2026-11-19).
    A nap oldaliránya (sun_turn_deg) a "sun" folyamból, egyenletesen [−SUN_MAX; SUN_MAX]; a pár örökli
    (G8; tükrözésnél a nap nem tükröződik, így az árnyékok másképp esnek – szándékos).
    A bábu extra elfordítása (figure_yaw_extra) a "yaw" folyamból, páronként egy érték; csak a közeli
    (háttal a kamerának ülő) bábunál nem nulla.
    Végül az "ids" folyam összekeveri a 72 célt, és sorszámot kapnak
    (pl. "A3-b1-07"); a sorszám nem árulja el a párt, azt csak a pairs lista tartalmazza.

    Visszatérés: (targets, pairs)
        target: scene_id, batch, level, n_blocks, tricky (az l3-nál None), fall (csak az l3-nál), direction,
                red_side, figure_base, figure_offset, sun_turn_deg, figure_yaw_extra, role ("base" / "derived")
        pair:   pair_id, base, derived, transform, level
    """
    rng_assign, rng_blocks = stream(batch, "assign"), stream(batch, "blocks")
    rng_figure, rng_ids = stream(batch, "figure"), stream(batch, "ids")
    rng_falls = stream(batch, "falls")   # új folyam: a többit nem csúsztatja el
    rng_sun = stream(batch, "sun")       # új folyam (2026-11-22)
    rng_yaw = stream(batch, "yaw")       # új folyam (2026-11-22)

    entries, links = [], []          # a célok ideiglenes sorszámmal; a párok ideiglenes sorszámokkal
    for level in LEVELS:
        for transform in TRANSFORMS:
            falls = [None] * PER_GROUP
            if level == "hard":
                kinds = list(HARD_KINDS)
                rng_blocks.shuffle(kinds)
            elif level == "easy":
                kinds = [(EASY_BLOCKS, False)] * PER_GROUP
            else:
                kinds = [(L3_BLOCKS, None)] * PER_GROUP
                falls = list(FALL_KINDS)
                rng_falls.shuffle(falls)
            for (c, d), (n_blocks, tricky), fall in zip(cell_pairs(transform), kinds, falls):
                base_cell, derived_cell = (c, d) if rng_assign.random() < 0.5 else (d, c)
                offset = round(rng_figure.uniform(-OFFSET_MAX, OFFSET_MAX), 1)
                sun = round(rng_sun.uniform(-SUN_MAX, SUN_MAX), 1)
                yaw = round(rng_yaw.choice((-1, 1)) * rng_yaw.uniform(*YAW_NEAR), 1)
                for role, cell in (("base", base_cell), ("derived", derived_cell)):
                    entries.append({"batch": batch, "level": level, "n_blocks": n_blocks, "tricky": tricky,
                                    "fall": fall, "direction": cell[0], "red_side": cell[1], "figure_base": cell[2],
                                    "figure_offset": offset, "sun_turn_deg": sun,
                                    "figure_yaw_extra": yaw if cell[2] == 0 else 0.0, "role": role})
                links.append((len(entries) - 2, len(entries) - 1, transform, level))

    order = list(range(len(entries)))
    rng_ids.shuffle(order)
    scene_id = {}
    for n, idx in enumerate(order, start=1):
        scene_id[idx] = f"A{A_SEED}-b{batch}-{n:02d}"

    targets = sorted(({"scene_id": scene_id[i], **e} for i, e in enumerate(entries)),
                     key=lambda t: t["scene_id"])
    pairs = [{"pair_id": f"P{A_SEED}-b{batch}-{k:02d}", "base": scene_id[b], "derived": scene_id[d],
              "transform": transform, "level": level}
             for k, (b, d, transform, level) in enumerate(links, start=1)]
    return targets, pairs


def check_batch(targets, pairs):
    """Ellenőrzés; a hibák listája (üres = rendben):
    1. 72 cél, 36 pár, egyedi azonosítók, minden cél pontosan egy párban;
    2. minden pár származtatott célja = apply(alap, transzformáció), a többi mező egyezik;
    3. minden (szint, transzformáció) csoport 8 célja a 8 cellát pontosan egyszer fedi le;
    4. minden hard csoport 4 alapjelenete a 4 (hasábszám, trükkös) kombinációt kapja, mindet egyszer;
       minden l3 csoportban 6 hasáb, és a 4 alapjelenet leesése a FALL_KINDS (2 low, 2 high);
       az easy és hard szinten a fall None;
    5. a teljes kötegben minden tényező (dőlés, piros oldal, bábuhely) fele-fele;
    6. a nap oldaliránya minden célnál a [−SUN_MAX; SUN_MAX] tartományban;
    7. a bábu extra elfordítása: a közeli bábunál |érték| a YAW_NEAR-ben, a túloldalinál 0;
       a párban a nem nulla értékek egyeznek (a pár ugyanazt a sorsolt értéket örökli)."""
    errors = []
    n_targets = len(LEVELS) * len(TRANSFORMS) * PER_GROUP * 2
    by_id = {t["scene_id"]: t for t in targets}

    # 1.
    if len(targets) != n_targets:
        errors.append(f"1. {len(targets)} cél, {n_targets} kellene")
    if len(pairs) != n_targets // 2:
        errors.append(f"1. {len(pairs)} pár, {n_targets // 2} kellene")
    if len(by_id) != len(targets):
        errors.append("1. ismétlődő scene_id")
    in_pairs = Counter(x for p in pairs for x in (p["base"], p["derived"]))
    if set(in_pairs) != set(by_id) or any(v != 1 for v in in_pairs.values()):
        errors.append("1. nem minden cél van pontosan egy párban")
    if errors:
        return errors                # a további ellenőrzések erre épülnek

    # 2. és 3.
    cell = lambda t: (t["direction"], t["red_side"], t["figure_base"])
    same_fields = ("batch", "level", "n_blocks", "tricky", "fall", "figure_offset", "sun_turn_deg")
    groups = {}
    for p in pairs:
        b, d = by_id[p["base"]], by_id[p["derived"]]
        if b["role"] != "base" or d["role"] != "derived":
            errors.append(f"2. {p['pair_id']}: rossz szerep")
        if cell(d) != apply(cell(b), p["transform"]):
            errors.append(f"2. {p['pair_id']}: a származtatott cella nem a transzformáció eredménye")
        if any(b[f] != d[f] for f in same_fields) or b["level"] != p["level"]:
            errors.append(f"2. {p['pair_id']}: az örökölt mezők eltérnek")
        groups.setdefault((p["level"], p["transform"]), []).extend((cell(b), cell(d)))
    for key, cells in sorted(groups.items()):
        if sorted(cells) != sorted(CELLS):
            errors.append(f"3. {key}: a 8 cél nem fedi le pontosan egyszer a 8 cellát")

    # 4.
    for transform in TRANSFORMS:
        kinds = sorted((by_id[p["base"]]["n_blocks"], by_id[p["base"]]["tricky"])
                       for p in pairs if p["level"] == "hard" and p["transform"] == transform)
        if kinds != sorted(HARD_KINDS):
            errors.append(f"4. hard / {transform}: {kinds}, {sorted(HARD_KINDS)} kellene")
        l3 = [by_id[p["base"]] for p in pairs if p["level"] == "l3" and p["transform"] == transform]
        if sorted(t["fall"] for t in l3) != sorted(FALL_KINDS) or any(t["n_blocks"] != L3_BLOCKS for t in l3):
            errors.append(f"4. l3 / {transform}: leesés {sorted(t['fall'] for t in l3)}, hasábszám {[t['n_blocks'] for t in l3]}")
    if any(t["fall"] is not None for t in targets if t["level"] != "l3"):
        errors.append("4. easy/hard célnál a fall nem None")

    # 5.
    for field, values in (("direction", DIRECTIONS), ("red_side", SIDES), ("figure_base", FIGURE_BASES)):
        counts = Counter(t[field] for t in targets)
        if any(counts[v] != n_targets // 2 for v in values):
            errors.append(f"5. {field}: {dict(counts)}")

    # 6.
    if any(abs(t["sun_turn_deg"]) > SUN_MAX for t in targets):
        errors.append("6. a nap oldaliránya a tartományon kívül")

    # 7.
    for t in targets:
        y = t["figure_yaw_extra"]
        if (t["figure_base"] == 0 and not YAW_NEAR[0] <= abs(y) <= YAW_NEAR[1]) or (t["figure_base"] == 180 and y != 0.0):
            errors.append(f"7. {t['scene_id']}: bábuforgatás {y} a {t['figure_base']}°-os helyen")
    for p in pairs:
        ys = {by_id[p[r]]["figure_yaw_extra"] for r in ("base", "derived")} - {0.0}
        if len(ys) > 1:
            errors.append(f"7. {p['pair_id']}: eltérő bábuforgatás a párban")
    return errors
