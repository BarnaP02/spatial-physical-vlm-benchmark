"""PILOT_01 – 1. lépés, A irány: a 40 torony „célja” (kiegyensúlyozás).

Egy cél azt írja le, milyen tornyot kell sorsolni, és mi kerül mellé a jelenetbe:
nehézség, hasábszám, dőlésirány, a piros kocka oldala, a bábu helyzete, kap-e K-itemet.
Magát a tornyot a tower_sampler.sample_tower() sorsolja, ez a modul nem.
Terv: docs/PILOT_01_impl_plan_v1.md, 1a / 1d (kiosztás, hallgató, 2026-10-19).
"""

# A jóváhagyott kiosztás: cellánként (nehézség, dőlés, piros oldal) hány torony kap
# 180°-os és 0°-os bábut, és nehéz tornyoknál hány lesz 3 és 4 hasábos.
#          nehézség dőlés    piros    n180 n0  n3 n4
CELLS = [
    ("easy", "left",  "left",  3,   2,  0, 0),
    ("easy", "left",  "right", 4,   1,  0, 0),
    ("easy", "right", "left",  4,   1,  0, 0),
    ("easy", "right", "right", 4,   1,  0, 0),
    ("hard", "left",  "left",  4,   1,  3, 2),
    ("hard", "left",  "right", 4,   1,  2, 3),
    ("hard", "right", "left",  4,   1,  2, 3),
    ("hard", "right", "right", 3,   2,  3, 2),
]
EASY_BLOCKS = 2                              # könnyű torony = 2 hasáb (spec v4)
K_QUOTA = {"easy": (8, 2), "hard": (7, 3)}   # K-itemek nehézségenként: (180°, 0°)
OFFSET_MAX = 15.0                            # a bábu szórása fokban: 0° ± 15° vagy 180° ± 15° (D4b)
MAX_TRIES = 10_000                           # biztonsági korlát a K-válogatáshoz


def figure_side(camera_side, figure_base):
    """A kamera szerinti oldalt átváltja a bábu szerinti oldalra.

    180°-nál a bábu szemben ül, ezért a bal és a jobb felcserélődik; 0°-nál marad.
    A ±15°-os szórás nem számít: a bal/jobb tengely legalább 75°-ra van a bábu
    előre irányától (D4b), így az oldal egyértelmű.
    """
    if figure_base == 0:
        return camera_side
    return "right" if camera_side == "left" else "left"


def build_targets(rng):
    """Összeállítja a 40 célt a CELLS táblázatból.

    Sorsolással dől el (rng, rögzített seed): egy cellán belül melyik torony kapja a 0°-os
    bábut és hány hasábos, a bábu pontos szórása, a K-itemes tornyok, és a végső sorrend.
    """
    targets = []
    for difficulty, direction, red, n180, n0, n3, n4 in CELLS:
        angles = [180] * n180 + [0] * n0
        if difficulty == "hard":
            blocks = [3] * n3 + [4] * n4
        else:
            blocks = [EASY_BLOCKS] * (n180 + n0)
        rng.shuffle(angles)
        rng.shuffle(blocks)
        for angle, n_blocks in zip(angles, blocks):
            targets.append({
                "difficulty": difficulty,
                "n_blocks": n_blocks,
                "direction": direction,          # a dőlés iránya a kamera szerint
                "red_side": red,                 # a piros kocka oldala a kamera szerint
                "figure_base": angle,            # 0 vagy 180
                "figure_offset": round(rng.uniform(-OFFSET_MAX, OFFSET_MAX), 1),
                "has_k": False,
            })

    for difficulty, (k180, k0) in K_QUOTA.items():
        choose_k(rng, [t for t in targets if t["difficulty"] == difficulty], k180, k0)

    # a sorrendet összekeverjük, hogy az azonosítóból ne lehessen a kategóriára következtetni
    rng.shuffle(targets)
    return [{"id": f"A{i:02d}", **t} for i, t in enumerate(targets, start=1)]


def choose_k(rng, group, k180, k0):
    """Egy nehézségi szinten kiválasztja a K-itemes tornyokat: k180 db 180°-osat és k0 db 0°-osat.

    Feltétel: a K helyes válasza (a dőlés a bábu szerint) fele-fele bal és jobb legyen.
    Addig sorsol, amíg ez teljesül (ugyanaz a módszer, mint a toronysorsolásnál, S4).
    """
    pool180 = [t for t in group if t["figure_base"] == 180]
    pool0 = [t for t in group if t["figure_base"] == 0]
    for _ in range(MAX_TRIES):
        chosen = rng.sample(pool180, k180) + rng.sample(pool0, k0)
        lefts = sum(figure_side(t["direction"], t["figure_base"]) == "left" for t in chosen)
        if lefts * 2 == len(chosen):
            for t in chosen:
                t["has_k"] = True
            return
    raise RuntimeError(f"{MAX_TRIES} próba után sincs kiegyensúlyozott K-válogatás")


def check_balance(targets):
    """Újraszámolja a jóváhagyott kiegyensúlyozási pontokat (1–5).

    Visszatérés: a hibák listája szövegként; üres lista = minden rendben.
    """
    errors = []

    def expect(name, got, want):
        if got != want:
            errors.append(f"{name}: {got} (elvárt: {want})")

    def count(**conditions):
        """Hány célra teljesül az összes megadott mező–érték feltétel."""
        return sum(all(t[k] == v for k, v in conditions.items()) for t in targets)

    expect("összesen", len(targets), 40)
    for d in ("easy", "hard"):
        # 1. dőlés × piros oldal, nehézségenként 5–5–5–5
        for dr in ("left", "right"):
            for red in ("left", "right"):
                expect(f"1. {d} dőlés {dr} / piros {red}", count(difficulty=d, direction=dr, red_side=red), 5)
        # 2. bábu × nehézség
        expect(f"2. {d} 180°", count(difficulty=d, figure_base=180), 15)
        expect(f"2. {d} 0°", count(difficulty=d, figure_base=0), 5)

    # 3. bábu × dőlés és bábu × piros oldal, összesítve
    for angle, half in ((180, 15), (0, 5)):
        expect(f"3. {angle}° dőlés bal", count(figure_base=angle, direction="left"), half)
        expect(f"3. {angle}° piros bal", count(figure_base=angle, red_side="left"), half)

    # 4. hasábszám
    expect("4. könnyű 2 hasáb", count(difficulty="easy", n_blocks=EASY_BLOCKS), 20)
    for n in (3, 4):
        expect(f"4. nehéz {n} hasáb", count(difficulty="hard", n_blocks=n), 10)
        expect(f"4. nehéz {n} hasáb, dőlés bal", count(difficulty="hard", n_blocks=n, direction="left"), 5)
        expect(f"4. nehéz {n} hasáb, piros bal", count(difficulty="hard", n_blocks=n, red_side="left"), 5)

    # 5. K-itemek: darabszám, bábu, és a K helyes válasza nehézségenként 5–5
    for d, (k180, k0) in K_QUOTA.items():
        expect(f"5. {d} K 180°", count(difficulty=d, has_k=True, figure_base=180), k180)
        expect(f"5. {d} K 0°", count(difficulty=d, has_k=True, figure_base=0), k0)
        k_left = sum(t["has_k"] and t["difficulty"] == d
                     and figure_side(t["direction"], t["figure_base"]) == "left" for t in targets)
        expect(f"5. {d} K válasz bal", k_left, 5)

    return errors
