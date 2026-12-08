"""PILOT_02 – az új A item bank 2. darabja: válaszok a célokból és a párok várt viszonyai.

Torony nélkül: a válaszok a cella tulajdonságaiból jönnek (dőlés, piros oldal, bábuhely),
mint eddig az a_generator.make_items()-ben. A fizikai ellenőrzés a 3. darabban.
Terv: docs/PILOT_02_generator_plan_v5.md, G1, G2, G3; 7.2.
"""
from collections import Counter

from a_targets import figure_side          # a régi modul, változatlanul használva

TYPES = ("A-S", "A-P", "A-K", "A-P-o", "A-PC-cube", "A-PC-figure")

# G3 táblázat: a fő kör transzformációinál a várt viszony típusonként
G3 = {
    "figure_move": {"A-S": "flip", "A-P": "same", "A-K": "flip", "A-P-o": "same",
                    "A-PC-cube": "same", "A-PC-figure": "flip"},
    "mirror":      {"A-S": "flip", "A-P": "flip", "A-K": "flip", "A-P-o": "same",
                    "A-PC-cube": "flip", "A-PC-figure": "same"},
    "both":        {"A-S": "same", "A-P": "flip", "A-K": "same", "A-P-o": "same",
                    "A-PC-cube": "flip", "A-PC-figure": "flip"},
}


def answers(target):
    """Egy cél helyes válaszai típusonként (mint a_generator.make_items, de az A-K mindig benne;
    hogy az item bankba a jelenetek felén vagy mindegyiken kerül-e, az item bank darabja dönti el)."""
    fall, red, base = target["direction"], target["red_side"], target["figure_base"]
    return {
        "A-S":         figure_side(red, base),               # a piros kocka oldala a bábu szerint
        "A-P":         fall,                                 # a dőlés iránya a kamera szerint
        "A-K":         figure_side(fall, base),              # a dőlés iránya a bábu szerint
        "A-P-o":       "red" if fall == red else "blue",     # a piros vagy a kék kocka felé dől
        "A-PC-cube":   red,                                  # a piros kocka oldala a kamera szerint
        "A-PC-figure": "toward" if base == 180 else "away",  # a bábu a kamera felé néz-e
    }


def relation(a, b):
    """Két válasz viszonya: "same", ha egyeznek, különben "flip" (minden típus kétválaszos)."""
    return "same" if a == b else "flip"


def realize_pairs(targets, pairs):
    """A párok kiegészítve: "expect" típusonként, a két cél kiszámolt válaszaiból (G1, realizált párok)."""
    by_id = {t["scene_id"]: t for t in targets}
    realized = []
    for p in pairs:
        a, b = answers(by_id[p["base"]]), answers(by_id[p["derived"]])
        realized.append({**p, "expect": {typ: relation(a[typ], b[typ]) for typ in TYPES}})
    return realized


def check_pairs(realized, targets):
    """Ellenőrzés; a hibák listája (üres = rendben):
    1. minden pár "expect"-je egyezik a G3 táblázattal (a schema és a számolt válaszok egyeznek, G2);
    2. a kötegben típusonként a két válasz fele-fele (pl. A-S: 36 left, 36 right)."""
    errors = []
    for p in realized:
        want = G3[p["transform"]]
        diff = [typ for typ in TYPES if p["expect"][typ] != want[typ]]
        if diff:
            errors.append(f"1. {p['pair_id']} ({p['transform']}): eltér a G3-tól: {', '.join(diff)}")

    counts = {typ: Counter(answers(t)[typ] for t in targets) for typ in TYPES}
    for typ, c in counts.items():
        if len(c) != 2 or len(set(c.values())) != 1:
            errors.append(f"2. {typ}: a válaszok nem fele-fele: {dict(c)}")
    return errors
