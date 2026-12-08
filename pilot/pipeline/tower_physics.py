"""PILOT_01 – 1. lépés, A irány: a torony stabilitásának analitikus számítása.

Csak számol: nem sorsol, nem rajzol, nem ír fájlt.
Terv: docs/PILOT_01_impl_plan_v1.md, 1a (D1, D2).

Szintek: az i. szint az i. és az (i−1). hasáb érintkezése (0-tól számozva, alulról).
A 0. hasáb és az asztal érintkezését nem vizsgáljuk, mert az asztal mindent alátámaszt.
"""

MARGIN = 0.15   # biztonsági sáv: az érintkezési sáv szélességének 15%-a (D2)


def check_tower(blocks):
    """Megvizsgálja a torony összes szintjét, és eldönti, áll-e vagy merre dől.

    blocks: a hasábok alulról felfelé; mindegyik egy dict:
        x = a hasáb közepe vízszintesen (+ = a kamera szerinti jobb),
        w = szélesség, h = magasság.
    A mélység minden hasábnál azonos, a sűrűség egyenletes, ezért a tömeg w · h-val arányos.

    Visszatérés: dict, benne a "verdict":
        "stable"  – minden szint a sávval stabil;
        "falls"   – pontosan egy szint instabil; "level" és "direction" (left/right);
        "reject"  – a tornyot el kell dobni; "reason": no_contact / borderline / multiple_unstable.
    A "levels" lista szintenként tartalmazza a részleteket (ez kerül a physics.jsonl-be).
    """
    levels = []
    for i in range(1, len(blocks)):
        below, block, above = blocks[i - 1], blocks[i], blocks[i:]

        # érintkezési sáv: az alsó hasáb tetejének és a felső aljának közös része
        lo = max(below["x"] - below["w"] / 2, block["x"] - block["w"] / 2)
        hi = min(below["x"] + below["w"] / 2, block["x"] + block["w"] / 2)
        if hi <= lo:
            return {"verdict": "reject", "reason": "no_contact", "levels": levels}

        # a szint fölötti összes hasáb közös tömegközéppontja (súlyozott átlag)
        mass = [b["w"] * b["h"] for b in above]
        com = sum(m * b["x"] for m, b in zip(mass, above)) / sum(mass)

        # előjeles távolság a közelebbi peremtől, a sáv szélességéhez mérve:
        # pozitív = a sávon belül, negatív = kívül
        margin = min(com - lo, hi - com) / (hi - lo)

        if margin >= MARGIN:
            status = "stable"
        elif margin <= -MARGIN:
            status = "unstable"
        else:
            status = "borderline"
        direction = ("left" if com < lo else "right") if status == "unstable" else None

        levels.append({"level": i, "lo": lo, "hi": hi, "com": com,
                       "margin": margin, "status": status, "direction": direction})

    # D2: határsávba eső szint → az egész tornyot eldobjuk
    if any(lv["status"] == "borderline" for lv in levels):
        return {"verdict": "reject", "reason": "borderline", "levels": levels}

    # D1: legfeljebb egy instabil szint lehet
    unstable = [lv for lv in levels if lv["status"] == "unstable"]
    if len(unstable) > 1:
        return {"verdict": "reject", "reason": "multiple_unstable", "levels": levels}
    if not unstable:
        return {"verdict": "stable", "levels": levels}
    return {"verdict": "falls", "level": unstable[0]["level"],
            "direction": unstable[0]["direction"], "levels": levels}
