"""PILOT_01 – 1. lépés, B irány: egy kockatárgy véletlen sorsolása előre adott célra.

A cél (kockaszám, forgatási irány, kimenet) előre adott; addig sorsolunk, amíg egy tárgy
meg nem felel (ugyanaz a módszer, mint a toronysorsolásnál, S4).
Terv: docs/PILOT_01_impl_plan_v1.md, 1b; B1–B4, C1–C3 (hallgató, 2026-10-20).
"""
from b_physics import check_object, mirror, normalize, rotate_ccw, rotate_cw

GRID = 5                 # a tárgy egy 5×5-ös rácson belül marad (1b)
MAX_MARGIN = 0.4         # elforgatva |margó| ≤ 0,4 (B3); az alsó határt (0,15) a check_object() ellenőrzi
MAX_TRIES = 100_000      # biztonsági korlát
ROTATE = {"cw": rotate_cw, "ccw": rotate_ccw}
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))   # a négy oldalszomszéd


def shape_key(cells):
    """Az alak azonosítója az adott helyzetben: a kockák sorrendje és az eltolás nem számít."""
    return tuple(sorted(normalize(cells)))


def is_chiral(cells):
    """Királis-e: a tükörképe egyik elforgatottjával sem egyezik (így a B-S disztraktor mindig más)."""
    rotations, cur = set(), cells
    for _ in range(4):
        rotations.add(shape_key(cur))
        cur = rotate_cw(cur)
    return shape_key(mirror(cells)) not in rotations


def has_90_symmetry(cells):
    """Önmagát adja-e 90°-os forgatás után (ilyenkor a forgatás nem látszana)."""
    return shape_key(rotate_cw(cells)) == shape_key(cells)


def random_object(rng, n_cubes):
    """Véletlen növesztés (C1): egy kockából indul, és mindig egy meglévő kocka egyik
    szomszédjával bővül, amíg el nem éri az n_cubes darabot. A tárgy így mindig összefüggő,
    és az 5×5-ös rácson belül marad. Ellenőrzés nincs benne."""
    cells = [(rng.randrange(GRID), rng.randrange(GRID))]
    while len(cells) < n_cubes:
        c, r = rng.choice(cells)
        dc, dr = rng.choice(STEPS)
        new = (c + dc, r + dr)
        if 0 <= new[0] < GRID and 0 <= new[1] < GRID and new not in cells:
            cells.append(new)
    return normalize(cells)


def sample_object(rng, n_cubes, rotation, outcome, used, rejects):
    """Addig sorsol, amíg olyan tárgyat nem kap, amely
      - királis, és nincs 90°-os forgásszimmetriája,
      - az eredeti helyzetében biztosan stabil (margó ≥ +0,15, B4),
      - a rotation irányú forgatás ("cw" / "ccw") után a kért kimenetet adja
        (outcome: "stable" / "falls"), |margó| ≤ 0,4-gyel (B3),
      - és ez az (alak + helyzet, forgatás) még nem szerepelt (C2).

    used: a már kiadott (alak, forgatás) párok halmaza; a függvény bővíti.
    rejects: dict, okonként számolja az elvetett tárgyakat (a manifesthez).
    Visszatérés: (eredeti kockák, elforgatott kockák, az eredeti és az elforgatott check_object()-je).
    """
    for _ in range(MAX_TRIES):
        cells = random_object(rng, n_cubes)
        rotated = ROTATE[rotation](cells)
        original, result = check_object(cells), check_object(rotated)
        key = (shape_key(cells), rotation)

        if not is_chiral(cells):
            reason = "achiral"
        elif has_90_symmetry(cells):
            reason = "symmetric_90"
        elif original["status"] != "stable":
            reason = "original_not_stable"
        elif result["status"] == "borderline":
            reason = "borderline"
        elif result["status"] != outcome:
            reason = "wrong_outcome"
        elif abs(result["margin"]) > MAX_MARGIN:
            reason = "margin_too_large"
        elif key in used:
            reason = "duplicate"
        else:
            used.add(key)
            return cells, rotated, original, result
        rejects[reason] = rejects.get(reason, 0) + 1
    raise RuntimeError(f"{MAX_TRIES} próba után sincs megfelelő tárgy ({n_cubes} kocka, {rotation}, {outcome})")
