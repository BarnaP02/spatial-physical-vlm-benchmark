"""PILOT_02 – l3: a check_tower() általánosítása faszerkezetre.

Csak számol: nem sorsol, nem rajzol, nem ír fájlt.
Terv: docs/PILOT_02_l3_plan_v2.md, 3. pont (E1–E5).

Egy hasáb: x (a közepe), w (szélesség), h (magasság) és parent (a szülő sorszáma;
None = az asztalon áll). A szülő mindig előbb van a listában, mint a gyereke.
A tömeg w · h-val arányos (mint a check_tower()-ben).
"""
import math

from tower_physics import MARGIN          # ugyanaz a ±0,15-ös sáv (D2)

TOL = 1e-9                                # tűrés: „összeér”, „egyforma magas”


def chain(blocks):
    """Régi torony (hasábsor) → fa: a 0. hasáb az asztalon, a többi az előzőn.
    Ezzel a régi tornyok is a fa-fizikával számolhatók (teszt)."""
    return [{**b, "parent": None if i == 0 else i - 1} for i, b in enumerate(blocks)]


def bottoms(blocks):
    """Minden hasáb alja (z): az asztalon 0, különben a szülő z-je + a szülő magassága."""
    z = []
    for i, b in enumerate(blocks):
        p = b["parent"]
        if p is None:
            z.append(0.0)
        elif 0 <= p < i:
            z.append(z[p] + blocks[p]["h"])
        else:
            raise ValueError(f"a {i}. hasáb szülője ({p}) nem előtte van")
    return z


def subtree(blocks, i):
    """Az i hasáb és minden, ami rajta áll (közvetve is): sorszámok listája, növekvő sorrendben.
    Mivel a szülő mindig előbb van, egy lépésben végigmehetünk a listán."""
    inside = {i}
    for j in range(i + 1, len(blocks)):
        if blocks[j]["parent"] in inside:
            inside.add(j)
    return sorted(inside)


def check_tree(blocks):
    """Mint a check_tower(), de hasábonként: minden nem asztalon álló i hasábra a szülővel
    közös [lo, hi] sáv és az i részfájának tömegközéppontja → margó, állapot.
    Ugyanazok a kulcsok és ugyanaz az ítélet (stable / falls / reject: no_contact,
    borderline, multiple_unstable); a "level" itt a hasáb sorszáma (hasábsorban ez a régi szint).
    Új kulcsok: a "levels" elemeiben "parent"; a "falls" ítéletnél "fallen" (a leeső részfa)."""
    levels = []
    for i, block in enumerate(blocks):
        p = block["parent"]
        if p is None:
            continue                      # az asztal mindent alátámaszt
        below = blocks[p]

        lo = max(below["x"] - below["w"] / 2, block["x"] - block["w"] / 2)
        hi = min(below["x"] + below["w"] / 2, block["x"] + block["w"] / 2)
        if hi <= lo:
            return {"verdict": "reject", "reason": "no_contact", "levels": levels}

        above = [blocks[j] for j in subtree(blocks, i)]
        mass = [b["w"] * b["h"] for b in above]
        com = sum(m * b["x"] for m, b in zip(mass, above)) / sum(mass)
        margin = min(com - lo, hi - com) / (hi - lo)

        if margin >= MARGIN:
            status = "stable"
        elif margin <= -MARGIN:
            status = "unstable"
        else:
            status = "borderline"
        direction = ("left" if com < lo else "right") if status == "unstable" else None

        levels.append({"level": i, "parent": p, "lo": lo, "hi": hi, "com": com,
                       "margin": margin, "status": status, "direction": direction})

    if any(lv["status"] == "borderline" for lv in levels):
        return {"verdict": "reject", "reason": "borderline", "levels": levels}
    unstable = [lv for lv in levels if lv["status"] == "unstable"]
    if len(unstable) > 1:
        return {"verdict": "reject", "reason": "multiple_unstable", "levels": levels}
    if not unstable:
        return {"verdict": "stable", "levels": levels}
    i = unstable[0]["level"]
    return {"verdict": "falls", "level": i, "direction": unstable[0]["direction"],
            "fallen": subtree(blocks, i), "levels": levels}


def _overlap(a_lo, a_hi, b_lo, b_hi):
    """Két zárt szakasz átfed vagy összeér (tűréssel)."""
    return a_lo <= b_hi + TOL and b_lo <= a_hi + TOL


def touching_pairs(blocks):
    """E5: azok a hasábpárok (i, j), i < j, amelyek téglalapja (x és z irányban) átfed vagy
    összeér, a hasáb–szülő párokat kivéve. Üres lista = rendben."""
    z = bottoms(blocks)
    out = []
    for j, b in enumerate(blocks):
        for i in range(j):
            if b["parent"] == i:
                continue
            a = blocks[i]
            if (_overlap(a["x"] - a["w"] / 2, a["x"] + a["w"] / 2, b["x"] - b["w"] / 2, b["x"] + b["w"] / 2)
                    and _overlap(z[i], z[i] + a["h"], z[j], z[j] + b["h"])):
                out.append((i, j))
    return out


def highest(blocks):
    """E3: a legmagasabb tetejű hasáb sorszáma; None, ha ketten egyforma magasak (tűréssel)."""
    z = bottoms(blocks)
    tops = [zi + b["h"] for zi, b in zip(z, blocks)]
    top = max(tops)
    best = [i for i, t in enumerate(tops) if t >= top - TOL]
    return best[0] if len(best) == 1 else None


def remainder(blocks, fallen):
    """A torony a leeső részfa nélkül, a szülő-sorszámok átszámozva."""
    keep = [i for i in range(len(blocks)) if i not in set(fallen)]
    new = {old: k for k, old in enumerate(keep)}
    return [{**blocks[i], "parent": None if blocks[i]["parent"] is None else new[blocks[i]["parent"]]}
            for i in keep]


def accept_l3(blocks, result):
    """Az l3 elfogadási szabályai egy "falls" ítéletre; az elvetés okainak listája (üres = rendben):
    E2 – a leeső részfa nélkül újraszámolva a maradék "stable" (nincs láncreakció);
    E3 – a leeső részfában benne van a legmagasabb tetejű hasáb (holtversenynél elvetés);
    E4 – ütközés: a dőlés oldalán, a pereme (pivot) és a leeső részfa elérési távolsága között,
         az instabil érintkezés magassága fölött nincs a maradéknak hasábja.
         Az elérési távolság: a leeső részfa sarkainak legnagyobb távolsága a pivottól
         (ennyire söpörhet ki forgás közben); a szabály szándékosan óvatos, a szimuláció pontosít;
    E5 – touching_pairs() üres."""
    if result["verdict"] != "falls":
        return ["E1_not_falls"]
    reasons = []
    fallen = result["fallen"]
    z = bottoms(blocks)

    rest = remainder(blocks, fallen)
    if check_tree(rest)["verdict"] != "stable":
        reasons.append("E2_remainder")

    if highest(blocks) not in fallen:
        reasons.append("E3_highest")

    unstable = next(lv for lv in result["levels"] if lv["level"] == result["level"])
    zc = z[result["level"]]                                       # az instabil érintkezés magassága
    right = result["direction"] == "right"
    pivot = unstable["hi"] if right else unstable["lo"]
    reach = max(math.hypot(cx - pivot, cz - zc)
                for i in fallen
                for cx in (blocks[i]["x"] - blocks[i]["w"] / 2, blocks[i]["x"] + blocks[i]["w"] / 2)
                for cz in (z[i], z[i] + blocks[i]["h"]))
    x_lo, x_hi = (pivot, pivot + reach) if right else (pivot - reach, pivot)
    for i, b in enumerate(blocks):
        if i in fallen:
            continue
        x_in = b["x"] + b["w"] / 2 > x_lo + TOL and b["x"] - b["w"] / 2 < x_hi - TOL
        z_in = z[i] + b["h"] > zc + TOL and z[i] < zc + reach - TOL
        if x_in and z_in:
            reasons.append("E4_collision")
            break

    if touching_pairs(blocks):
        reasons.append("E5_touching")
    return reasons
