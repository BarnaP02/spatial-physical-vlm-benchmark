"""PILOT_01 – 1. lépés, A irány: egy torony véletlen sorsolása előre adott célra.

A cél (hasábszám, dőlésirány) előre adott; addig sorsolunk, amíg egy torony meg nem felel (S4).
Az ellenőrzést a tower_physics.check_tower() végzi.
Terv: docs/PILOT_01_impl_plan_v1.md, 1a (toronysorsolás).
"""
from tower_physics import check_tower

W_RANGE = (0.6, 1.4)     # hasábszélesség (S1)
H_RANGE = (0.3, 0.5)     # hasábmagasság; 4 × 0,5 = 2, így a max. toronymagasság nem lehet túllépve
MAX_MARGIN = 0.4         # minden szint |margója| ≤ 0,4; az alsó határt (0,15) a check_tower() ellenőrzi
MAX_TRIES = 100_000      # biztonsági korlát: ennyi sikertelen próba után hibát dobunk


def random_tower(rng, n_blocks):
    """Egy véletlen torony, ellenőrzés nélkül.

    A 0. hasáb közepe x = 0-n van, minden további az alatta lévőhöz képest van eltolva.
    Az eltolás legfeljebb a két félszélesség összege, különben a hasábok nem érnének össze.
    Minden értéket 3 tizedesre kerekítünk, hogy pontosan az kerüljön a fájlba, amit ellenőriztünk.
    """
    blocks = []
    for i in range(n_blocks):
        w = round(rng.uniform(*W_RANGE), 3)
        h = round(rng.uniform(*H_RANGE), 3)
        if i == 0:
            x = 0.0
        else:
            below = blocks[-1]
            reach = (below["w"] + w) / 2
            x = round(below["x"] + rng.uniform(-reach, reach), 3)
        blocks.append({"x": x, "w": w, "h": h})
    return blocks


def remainder_stable(blocks, level):
    """D6 (hallgató, 2026-10-24): az instabil szint fölötti hasábok leesése után a maradék torony
    a biztonsági sávval stabil-e. Az ellensúly eltűnése így nem indíthat második dőlést.
    A level. szinten a level. hasáb és a fölötte lévők esnek le; a blocks[:level] marad.
    Egyetlen hasáb az asztalon mindig áll."""
    rest = blocks[:level]
    return len(rest) < 2 or check_tower(rest)["verdict"] == "stable"


def sample_tower(rng, n_blocks, direction, rejects):
    """Addig sorsol, amíg olyan tornyot nem kap, amely
      - pontosan egy szinten dől, mégpedig a kért irányba (direction: "left" / "right"),
      - minden szintjének |margója| legfeljebb 0,4,
      - és a leeső rész nélkül a maradék torony stabil (D6: nincs láncreakció).

    rng: random.Random példány (rögzített seeddel → ugyanaz a kimenet).
    rejects: dict, amelyben okonként számoljuk az elvetett tornyokat (a manifesthez).
    Visszatérés: (a torony hasábjai, a check_tower() eredménye).
    """
    for _ in range(MAX_TRIES):
        blocks = random_tower(rng, n_blocks)
        result = check_tower(blocks)
        if result["verdict"] == "reject":
            reason = result["reason"]              # no_contact / borderline / multiple_unstable
        elif result["verdict"] == "stable":
            reason = "stable"
        elif result["direction"] != direction:
            reason = "wrong_direction"
        elif any(abs(lv["margin"]) > MAX_MARGIN for lv in result["levels"]):
            reason = "margin_too_large"
        elif not remainder_stable(blocks, result["level"]):
            reason = "remainder_unstable"
        else:
            return blocks, result
        rejects[reason] = rejects.get(reason, 0) + 1
    raise RuntimeError(f"{MAX_TRIES} próba után sincs megfelelő torony ({n_blocks} hasáb, {direction})")
