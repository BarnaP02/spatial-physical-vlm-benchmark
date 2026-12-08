"""PILOT_01 – kézzel kiszámolt példák a b_physics ellenőrzésére.

Minden példánál előre, kézzel kiszámoltuk az elvárt eredményt (a megjegyzésekben).
Futtatás: python check_b_examples.py   (a pipeline/ mappából)
"""
from b_physics import check_object, mirror, rotate_ccw, rotate_cw

L = [(0, 0), (0, 1), (0, 2), (1, 0)]   # függőleges szár a 0. oszlopban, „talp” jobbra

# (név, kapott, elvárt) – a lista sorrendje is számít (a jelölt kocka indexe)
SHAPES = [
    # CW: a felfelé mutató szár jobbra mutat, a jobbra mutató talp lefelé →
    #     vízszintes szár az 1. sorban, alatta egy kocka a bal végén
    ("L cw", rotate_cw(L), [(0, 1), (1, 1), (2, 1), (0, 0)]),
    # CCW: a szár balra mutat, a talp felfelé → vízszintes szár alul, fölötte a jobb végén egy kocka
    ("L ccw", rotate_ccw(L), [(2, 0), (1, 0), (0, 0), (2, 1)]),
    # tükörkép: J alak (szár az 1. oszlopban, talp balra)
    ("L tükör", mirror(L), [(1, 0), (1, 1), (1, 2), (0, 0)]),
    # négy CW forgatás = eredeti; CW majd CCW = eredeti
    ("L cw×4", rotate_cw(rotate_cw(rotate_cw(rotate_cw(L)))), L),
    ("L cw+ccw", rotate_ccw(rotate_cw(L)), L),
]

# (név, tárgy, elvárt mezők)
STABILITY = [
    # L álló: támasz [0; 2], com = (0,5 + 0,5 + 0,5 + 1,5) / 4 = 0,75 → min(0,75; 1,25) / 2 = 0,375
    ("L", L, {"status": "stable", "com": 0.75, "margin": 0.375}),
    # L cw: támasz [0; 1], com = (0,5 + 1,5 + 2,5 + 0,5) / 4 = 1,25 → min(1,25; −0,25) / 1 = −0,25 → jobbra
    ("L cw", rotate_cw(L), {"status": "falls", "direction": "right", "com": 1.25, "margin": -0.25}),
    # L ccw: támasz [0; 3], com = 1,75 → min(1,75; 1,25) / 3 = 0,417
    ("L ccw", rotate_ccw(L), {"status": "stable", "com": 1.75, "margin": 0.417}),
    # L cw tükörképe: támasz [2; 3], com = 1,75 → min(−0,25; 1,25) / 1 = −0,25 → balra
    ("L cw tükör", mirror(rotate_cw(L)), {"status": "falls", "direction": "left", "margin": -0.25}),
    # álló S: támasz [0; 1], com = (0,5 + 0,5 + 1,5 + 1,5) / 4 = 1,0 → pont a peremen → határeset
    ("S álló", [(0, 0), (0, 1), (1, 1), (1, 2)], {"status": "borderline", "margin": 0.0}),
    # fekvő S: támasz [0; 2], com = 1,5 → min(1,5; 0,5) / 2 = 0,25
    ("S fekvő", [(0, 0), (1, 0), (1, 1), (2, 1)], {"status": "stable", "margin": 0.25}),
]


def main():
    failures = 0
    for name, got, want in SHAPES:
        ok = got == want
        failures += not ok
        print(f"{'OK  ' if ok else 'HIBA'} {name:12} {got}")

    for name, cells, want in STABILITY:
        got = check_object(cells)
        ok = all(abs(got[k] - v) < 0.001 if isinstance(v, float) else got[k] == v
                 for k, v in want.items())
        failures += not ok
        shown = {k: round(got[k], 3) if isinstance(got[k], float) else got[k] for k in want}
        print(f"{'OK  ' if ok else 'HIBA'} {name:12} {shown}")

    print(f"\n{failures} hiba")


if __name__ == "__main__":
    main()
