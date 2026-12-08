"""PILOT_01 – 1. lépés, B irány: a 40 tárgy és a 10 PC-1 item „célja” (kiegyensúlyozás).

Egy cél azt írja le, milyen tárgyat kell sorsolni, és milyen itemek tartoznak hozzá:
nehézség, kockaszám, forgatási irány, kimenet, a B-S és a PC-2 helyes panelje, kap-e B-K-t.
Magát a tárgyat a b_sampler.sample_object() sorsolja, ez a modul nem.
Terv: docs/PILOT_01_impl_plan_v1.md, 1b (B kiosztás és PC-1 (b), hallgató, 2026-10-21).
"""

# A jóváhagyott kiosztás: cellánként (nehézség, forgatás, kimenet) az 5 tárgy kockaszáma.
#          nehézség forgatás kimenet    kockaszámok
CELLS = [
    ("easy", "cw",  "stable", [6, 6, 6, 6, 6]),
    ("easy", "cw",  "falls",  [6, 6, 6, 6, 6]),
    ("easy", "ccw", "stable", [6, 6, 6, 6, 6]),
    ("easy", "ccw", "falls",  [6, 6, 6, 6, 6]),
    ("hard", "cw",  "stable", [7, 7, 8, 9, 10]),
    ("hard", "cw",  "falls",  [7, 8, 8, 9, 10]),
    ("hard", "ccw", "stable", [7, 8, 9, 9, 10]),
    ("hard", "ccw", "falls",  [7, 8, 9, 10, 10]),
]
PC1_COUNT = 10           # PC-1 itemek (3×3-as négyzet + egy 9 kockás disztraktor)


def split_3223(rng):
    """Egy nehézségi szint négy cellájára (forgatás × kimenet) 10 „igen”-t oszt szét 3/2/2/3 vagy
    2/3/3/2 arányban (véletlenül választva). Így forgatásonként és kimenetenként is 5–5 lesz.
    Ezzel osztjuk szét a B-S „1”-es paneljeit, a PC-2 „1”-es paneljeit és a B-K-itemeket."""
    a, b = (3, 2) if rng.random() < 0.5 else (2, 3)
    return {("cw", "stable"): a, ("cw", "falls"): b, ("ccw", "stable"): b, ("ccw", "falls"): a}


def build_targets(rng):
    """Összeállítja a 40 célt a CELLS táblázatból (rng: rögzített seed).

    Sorsolással dől el: a 3/2/2/3 minták iránya, hogy egy cellán belül melyik tárgy kapja
    az „1”-es panelt (B-S, PC-2), illetve a B-K-t, a kockaszámok sorrendje, és a végső sorrend.
    """
    splits = {d: {"bs": split_3223(rng), "pc2": split_3223(rng), "k": split_3223(rng)}
              for d in ("easy", "hard")}
    targets = []
    for difficulty, rotation, outcome, cubes in CELLS:
        cubes = list(cubes)
        rng.shuffle(cubes)
        s = splits[difficulty]
        cell = (rotation, outcome)
        bs = flags(rng, s["bs"][cell])        # True → a B-S helyes panelje az „1”
        pc2 = flags(rng, s["pc2"][cell])      # True → a PC-2 helyes panelje az „1”
        k = flags(rng, s["k"][cell])          # True → kap B-K-itemet
        for i in range(5):
            targets.append({
                "difficulty": difficulty,
                "n_cubes": cubes[i],
                "rotation": rotation,          # cw / ccw
                "outcome": outcome,            # stable / falls (az elforgatott helyzetben)
                "bs_panel": "1" if bs[i] else "2",
                "pc2_panel": "1" if pc2[i] else "2",
                "has_k": k[i],
            })
    rng.shuffle(targets)
    return [{"id": f"B{i:02d}", **t} for i, t in enumerate(targets, start=1)]


def flags(rng, n_true):
    """5 elemű lista: n_true darab True, a többi False, véletlen sorrendben."""
    out = [True] * n_true + [False] * (5 - n_true)
    rng.shuffle(out)
    return out


def build_pc1_targets(rng):
    """A 10 PC-1 cél: a forgatás és a helyes panel 5–5, egymással 3/2/2/3 arányban keresztezve
    (a cw-k közül 3 vagy 2 kapja az „1”-es panelt, a ccw-k közül a maradék, hogy összesen 5 legyen)."""
    n1_cw = 3 if rng.random() < 0.5 else 2
    targets = []
    for rotation, n1 in (("cw", n1_cw), ("ccw", 5 - n1_cw)):
        for panel1 in [True] * n1 + [False] * (5 - n1):
            targets.append({"rotation": rotation, "panel": "1" if panel1 else "2"})
    rng.shuffle(targets)
    return [{"id": f"PC1-{i:02d}", **t} for i, t in enumerate(targets, start=1)]


def check_balance(targets, pc1):
    """Újraszámolja a jóváhagyott kiegyensúlyozási pontokat; a hibák listáját adja (üres = rendben)."""
    errors = []

    def expect(name, got, want):
        if got != want:
            errors.append(f"{name}: {got} (elvárt: {want})")

    def count(items, **conditions):
        return sum(all(t[k] == v for k, v in conditions.items()) for t in items)

    expect("összesen", len(targets), 40)
    for d in ("easy", "hard"):
        # 1. nehézség × forgatás × kimenet: 5 tárgy cellánként
        for rot in ("cw", "ccw"):
            for out in ("stable", "falls"):
                expect(f"1. {d} {rot} {out}", count(targets, difficulty=d, rotation=rot, outcome=out), 5)
        # 3–4. a B-S és a PC-2 „1”-es panelje: nehézségenként, forgatásonként és kimenetenként fele
        for field in ("bs_panel", "pc2_panel"):
            expect(f"3–4. {d} {field}=1", count(targets, difficulty=d, **{field: "1"}), 10)
            for rot in ("cw", "ccw"):
                expect(f"3–4. {d} {rot} {field}=1", count(targets, difficulty=d, rotation=rot, **{field: "1"}), 5)
            for out in ("stable", "falls"):
                expect(f"3–4. {d} {out} {field}=1", count(targets, difficulty=d, outcome=out, **{field: "1"}), 5)
        # 5. B-K: nehézségenként 10, ezen belül kimenet és forgatás 5–5
        expect(f"5. {d} B-K", count(targets, difficulty=d, has_k=True), 10)
        for out in ("stable", "falls"):
            expect(f"5. {d} B-K {out}", count(targets, difficulty=d, has_k=True, outcome=out), 5)
        for rot in ("cw", "ccw"):
            expect(f"5. {d} B-K {rot}", count(targets, difficulty=d, has_k=True, rotation=rot), 5)

    # 2. kockaszám
    expect("2. könnyű 6 kocka", count(targets, difficulty="easy", n_cubes=6), 20)
    for n, (n_stable, n_falls) in {7: (3, 2), 8: (2, 3), 9: (3, 2), 10: (2, 3)}.items():
        expect(f"2. nehéz {n} kocka, marad", count(targets, difficulty="hard", n_cubes=n, outcome="stable"), n_stable)
        expect(f"2. nehéz {n} kocka, dől", count(targets, difficulty="hard", n_cubes=n, outcome="falls"), n_falls)

    # PC-1: 10 item, forgatás és helyes panel 5–5
    expect("PC-1 összesen", len(pc1), PC1_COUNT)
    expect("PC-1 cw", count(pc1, rotation="cw"), 5)
    expect("PC-1 panel=1", count(pc1, panel="1"), 5)
    return errors
