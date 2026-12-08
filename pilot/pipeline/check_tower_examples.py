"""PILOT_01 – kézzel kiszámolt példák a tower_physics.check_tower() ellenőrzésére.

Minden példánál előre, kézzel kiszámoltuk az elvárt eredményt (a megjegyzésekben).
Futtatás: python check_tower_examples.py   (a pipeline/ mappából)
Kimenet: példánként OK vagy HIBA, a végén az összesítés.
"""
from tower_physics import check_tower


def tower(*specs):
    """Rövidítés: tower((x, w, h), ...) → a check_tower() által várt dict-lista."""
    return [{"x": x, "w": w, "h": h} for x, w, h in specs]


# (név, torony, elvárt mezők)
EXAMPLES = [
    # 1. könnyű, dől: sáv [0,2; 0,5], com = 0,7 → margó = (0,5 − 0,7) / 0,3 = −0,667 → jobbra
    ("konnyu_dol_jobbra",
     tower((0, 1, 0.4), (0.7, 1, 0.4)),
     {"verdict": "falls", "level": 1, "direction": "right"}),

    # 2. nehéz (a megbeszélt példa): 2. szint margó 0,25 stabil; 1. szint com = −0,636,
    #    margó = −0,682 → balra, pedig a felső hasáb jobbra lóg ki
    ("nehez_dol_balra",
     tower((0, 1, 0.4), (-0.8, 1, 0.4), (-0.5, 1.2, 0.4)),
     {"verdict": "falls", "level": 1, "direction": "left"}),

    # 3. stabil: sáv [−0,3; 0,5], com = 0,2 → margó = min(0,5; 0,3) / 0,8 = 0,375
    ("stabil",
     tower((0, 1, 0.4), (0.2, 1, 0.4)),
     {"verdict": "stable"}),

    # 4. határeset: sáv [0; 0,5], com = 0,5 → margó = 0 (pont a peremen) → eldobjuk
    ("hatareset",
     tower((0, 1, 0.4), (0.5, 1, 0.4)),
     {"verdict": "reject", "reason": "borderline"}),

    # 5. nem ér össze: a felső hasáb [1,0; 2,0], az alsó [−0,5; 0,5] → eldobjuk
    ("nem_er_ossze",
     tower((0, 1, 0.4), (1.5, 1, 0.4)),
     {"verdict": "reject", "reason": "no_contact"}),

    # 6. két instabil szint: 2. szint sáv [1,1; 1,3], com = 1,6 → −1,5;
    #    1. szint sáv [0,3; 0,5], com = 1,2 → −3,5 → D1 miatt eldobjuk
    ("ket_instabil",
     tower((0, 1, 0.4), (0.8, 1, 0.4), (1.6, 1, 0.4)),
     {"verdict": "reject", "reason": "multiple_unstable"}),
]

# a köztes értékek ellenőrzése is: (példa neve, szint, mező, elvárt érték)
NUMBERS = [
    ("konnyu_dol_jobbra", 1, "margin", -0.667),
    ("nehez_dol_balra", 2, "margin", 0.25),
    ("nehez_dol_balra", 1, "com", -0.636),
    ("nehez_dol_balra", 1, "margin", -0.682),   # −0,136 / 0,2; a chatben −0,68-ra kerekítve
    ("stabil", 1, "margin", 0.375),
]


def main():
    results, failures = {}, 0
    for name, blocks, expected in EXAMPLES:
        got = check_tower(blocks)
        results[name] = got
        ok = all(got.get(k) == v for k, v in expected.items())
        failures += not ok
        shown = {k: got.get(k) for k in expected}
        print(f"{'OK  ' if ok else 'HIBA'} {name:20} {shown}")

    for name, level, field, want in NUMBERS:
        lv = next(lv for lv in results[name]["levels"] if lv["level"] == level)
        ok = abs(lv[field] - want) < 0.001      # a kézi értékek 3 tizedesre kerekítettek
        failures += not ok
        print(f"{'OK  ' if ok else 'HIBA'} {name:20} {level}. szint {field} = {lv[field]:.3f} (kézzel: {want})")

    print(f"\n{failures} hiba")


if __name__ == "__main__":
    main()
