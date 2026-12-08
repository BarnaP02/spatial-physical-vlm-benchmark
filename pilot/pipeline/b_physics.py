"""PILOT_01 – 1. lépés, B irány: a kockatárgy forgatása, tükrözése és stabilitása.

Csak számol: nem sorsol, nem rajzol, nem ír fájlt.
Terv: docs/PILOT_01_impl_plan_v1.md, 1b; B1–B4 (hallgató, 2026-10-20).

A tárgy (B1): kockák listája, mindegyik (oszlop, sor) – a kocka bal alsó sarka a rácson,
egységnyi kockákkal; az oszlop jobbra nő (a kamera szerinti jobb), a sor felfelé.
A műveletek megtartják a lista sorrendjét, így a jelölt kocka indexe nem változik.
"""

MARGIN = 0.15   # biztonsági sáv, mint az A iránynál (D2)


def normalize(cells):
    """Eltolja a tárgyat úgy, hogy a legkisebb oszlop és sor 0 legyen.

    A sor = 0 a legalsó sor: ez fekszik az asztalon.
    """
    c0 = min(c for c, r in cells)
    r0 = min(r for c, r in cells)
    return [(c - c0, r - r0) for c, r in cells]


def rotate_cw(cells):
    """90°-os forgatás az óramutató irányában, a kamera felől nézve.

    Egy kocka középpontja (x, y) → (y, −x); a bal alsó sarokra ez (c, r) → (r, −c − 1).
    """
    return normalize([(r, -c - 1) for c, r in cells])


def rotate_ccw(cells):
    """90°-os forgatás az óramutatóval ellentétesen: (x, y) → (−y, x), azaz (c, r) → (−r − 1, c)."""
    return normalize([(-r - 1, c) for c, r in cells])


def mirror(cells):
    """Tükrözés a függőleges tengelyre (bal ↔ jobb): (x, y) → (−x, y), azaz (c, r) → (−c − 1, r)."""
    return normalize([(-c - 1, r) for c, r in cells])


def check_object(cells):
    """Megáll-e a tárgy az asztalra téve, ebben a helyzetben.

    A támasz (B2) a legalsó sor legszélső bal és jobb kockája közti sáv; a tömegközéppont
    a kockaközéppontok átlaga (egyforma kockák). A margó ugyanúgy számolódik, mint az A-nál:
    a közelebbi peremtől mért előjeles távolság, a támasz szélességéhez mérve.

    Visszatérés: dict – status (stable / falls / borderline), direction (falls esetén left/right),
    lo, hi, com, margin.
    """
    cells = normalize(cells)
    bottom = [c for c, r in cells if r == 0]
    lo, hi = min(bottom), max(bottom) + 1             # a sáv a kockák széléig tart
    com = sum(c + 0.5 for c, r in cells) / len(cells)
    margin = min(com - lo, hi - com) / (hi - lo)

    if margin >= MARGIN:
        status = "stable"
    elif margin <= -MARGIN:
        status = "falls"
    else:
        status = "borderline"
    direction = ("left" if com < lo else "right") if status == "falls" else None
    return {"status": status, "direction": direction,
            "lo": lo, "hi": hi, "com": com, "margin": margin}
