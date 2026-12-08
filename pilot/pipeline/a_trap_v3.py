"""PILOT_02 – a csapdakör (G6): a bábu nem feltétlenül néz a torony felé.

Kötegenként minden easy párból pontosan egy jelenet (12), és mindegyik bábufordításos változata
("<scene_id>-t": ugyanaz a torony, ugyanott a bábu, de háttal a toronynak). Az eredetiek a csapdakör
bevezetőjével futnak újra (ugyanaz a kép), így a csapdakörben a bábu iránya 12–12.
A torony nem változik, ezért a szimulációs eredmény öröklődik (a bábu nincs a szimulációban).
Terv: docs/PILOT_02_generator_plan_v6.md G6; döntések: run_log 2026-11-22.
"""
from collections import Counter

from a_pairs_v3 import answers, relation
from a_targets_v3 import A_SEED, stream
from a_towers_v3 import VIS
from visibility import figure_visible_pair

TRAP_LEVEL = "easy"
TRAP_PER_BATCH = 12
MAX_TRIES = 100_000
TRAP_TYPES = ("A-S", "A-P", "A-K", "A-P-o", "A-PC-cube", "A-PC-figure", "A-PC-facing")
# G3, bábufordítás sora (a v6 táblázata; az A-PC-cube itt ellenőrzött: a kamera szerinti oldal nem változik)
G3_TURN = {"A-S": "flip", "A-P": "same", "A-K": "flip", "A-P-o": "same",
           "A-PC-cube": "same", "A-PC-figure": "flip", "A-PC-facing": "flip"}
BALANCED = ("direction", "red_side", "figure_base")
# a háttal a kamerának ülő bábu extra elfordítása (hallgató, 2026-11-22): a csapdakörben a túloldali,
# háttal a toronynak ülő bábu 5–10° (több nem: az egyik kocka a bábu mögé kerülne, és az A-S kétértelmű lenne);
# a közeli, háttal a toronynak ülő bábu a kamera felé néz, nem fordul
YAW_FAR_AWAY = (5.0, 10.0)


def _flip(side):
    return {"left": "right", "right": "left", "toward": "away", "away": "toward"}[side]


def select_trap(targets, pairs, batch):
    """Minden easy párból pontosan egy jelenet, a "trap" folyamból sorsolva addig, amíg a 12 jelenetben
    a dőlés, a piros oldal és a bábuhely is 6–6 (determinisztikus). Visszatérés: a 12 scene_id, rendezve."""
    by_id = {t["scene_id"]: t for t in targets}
    easy = [p for p in pairs if p["level"] == TRAP_LEVEL]
    if len(easy) != TRAP_PER_BATCH:
        raise ValueError(f"{len(easy)} easy pár, {TRAP_PER_BATCH} kellene")
    rng = stream(batch, "trap")
    for _ in range(MAX_TRIES):
        chosen = [p["base"] if rng.random() < 0.5 else p["derived"] for p in easy]
        if all(Counter(by_id[s][f] for s in chosen).most_common(1)[0][1] == TRAP_PER_BATCH // 2 for f in BALANCED):
            return sorted(chosen)
    raise RuntimeError(f"{MAX_TRIES} próba után sincs kiegyensúlyozott csapdakör")


def trap_targets(targets, chosen, batch):
    """A 12 eredeti (figure_facing = "toward") és a 12 fordított ("<scene_id>-t", "away", minden más örökölt)
    cél, és a 12 csapdapár (transform = "figure_turn"). A fordított bábu extra elfordítása a háttal a kamerának
    szabály szerint: a túloldalinál ±YAW_FAR_AWAY (a "trap_yaw" folyamból), a közelinél 0.
    Visszatérés: (trap_targets, trap_pairs)."""
    by_id = {t["scene_id"]: t for t in targets}
    rng = stream(batch, "trap_yaw")
    out, tpairs = [], []
    for k, sid in enumerate(chosen, start=1):
        t = by_id[sid]
        yaw = round(rng.choice((-1, 1)) * rng.uniform(*YAW_FAR_AWAY), 1)   # mindig sorsolunk → determinisztikus
        out.append({**t, "figure_facing": "toward", "role": "trap_original"})
        out.append({**t, "scene_id": f"{sid}-t", "figure_facing": "away", "role": "trap_turned",
                    "figure_yaw_extra": yaw if t["figure_base"] == 180 else 0.0})
        tpairs.append({"pair_id": f"T{A_SEED}-b{batch}-{k:02d}", "base": sid, "derived": f"{sid}-t",
                       "transform": "figure_turn", "level": t["level"]})
    return out, tpairs


def trap_scenes(trap_tgts, scenes):
    """A csapdakör jelenetei a fő kör kiválasztott jeleneteiből: az eredeti ugyanaz (a kép is),
    a fordított ugyanaz a torony "figure_facing": "away"-jel és "-t" azonosítóval (új kép kell)."""
    by_id = {s["scene_id"]: s for s in scenes}
    out = []
    for t in trap_tgts:
        if t["figure_facing"] == "away":
            out.append({**by_id[t["scene_id"][:-2]], "scene_id": t["scene_id"], "figure_facing": "away",
                        "figure_yaw_extra": t["figure_yaw_extra"]})
    return out


def answers_trap(target):
    """Mint az a_pairs_v3.answers(), a bábu irányával: háttal (away) az A-S és az A-K megfordul,
    az A-PC-figure is (a bábu a kamerához képest is megfordul); új típus: A-PC-facing (a toronyhoz képest)."""
    a = answers(target)
    if target["figure_facing"] == "away":
        for typ in ("A-S", "A-K", "A-PC-figure"):
            a[typ] = _flip(a[typ])
    a["A-PC-facing"] = target["figure_facing"]
    return a


def check_trap(main_targets, main_pairs, trap_tgts, trap_prs, scenes):
    """Ellenőrzés; a hibák listája (üres = rendben):
    1. 24 cél, 12 pár, minden easy párból pontosan egy eredeti;
    2. a 12 eredetiben dőlés / piros oldal / bábuhely 6–6; a 24-ben a bábu iránya 12–12;
    3. a párok várt viszonya = G3_TURN, és a többi mező (a bábu irányán kívül) azonos;
    4. a fordított bábu is teljesen látható (G11), ha a túloldalon ül; a torony = a fő kör jelenetéé;
    5. a fordított bábu elfordítása: túloldalon |érték| a YAW_FAR_AWAY-ben, közel 0."""
    errors = []
    tt = {t["scene_id"]: t for t in trap_tgts}
    if len(trap_tgts) != 2 * TRAP_PER_BATCH or len(trap_prs) != TRAP_PER_BATCH:
        return [f"1. {len(trap_tgts)} cél, {len(trap_prs)} pár"]
    originals = [p["base"] for p in trap_prs]
    for p in main_pairs:
        if p["level"] == TRAP_LEVEL and sum(s in (p["base"], p["derived"]) for s in originals) != 1:
            errors.append(f"1. {p['pair_id']}: nem pontosan egy jelenet a csapdakörben")
    for f in BALANCED:
        c = Counter(tt[s][f] for s in originals)
        if sorted(c.values()) != [6, 6]:
            errors.append(f"2. {f}: {dict(c)}")
    if Counter(t["figure_facing"] for t in trap_tgts) != {"toward": 12, "away": 12}:
        errors.append("2. a bábu iránya nem 12–12")
    scn = {s["scene_id"]: s for s in scenes}
    for p in trap_prs:
        b, d = tt[p["base"]], tt[p["derived"]]
        ab, ad = answers_trap(b), answers_trap(d)
        wrong = [typ for typ in TRAP_TYPES if relation(ab[typ], ad[typ]) != G3_TURN[typ]]
        if wrong:
            errors.append(f"3. {p['pair_id']}: eltér a G3_TURN-től: {wrong}")
        skip = ("scene_id", "figure_facing", "role", "figure_yaw_extra")
        if any(b[k] != d[k] for k in b if k not in skip):
            errors.append(f"3. {p['pair_id']}: a bábu irányán kívül más is eltér")
        if d["figure_base"] == 180 and not figure_visible_pair(scn[p["base"]]["blocks"], d["figure_offset"], VIS,
                                                               "away", d["figure_yaw_extra"]):
            errors.append(f"4. {p['derived']}: a fordított bábu takart")
        y = d["figure_yaw_extra"]
        if (d["figure_base"] == 180 and not YAW_FAR_AWAY[0] <= abs(y) <= YAW_FAR_AWAY[1]) or (d["figure_base"] == 0 and y != 0.0):
            errors.append(f"5. {p['derived']}: bábuforgatás {y}")
    return errors
