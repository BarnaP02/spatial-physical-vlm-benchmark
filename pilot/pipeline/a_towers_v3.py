"""PILOT_02 – az új A item bank 3. darabja: tornyok az easy és a hard szintre.

A mostani tower_sampler / tower_physics változatlanul, plusz a trükkös torony szabálya (G4)
és a túloldali bábu láthatósága (visibility.py; hallgató, 2026-11-22).
Terv: docs/PILOT_02_generator_plan_v5.md, G2, G4; 7.3.
"""
from tower_physics import check_tower
from tower_sampler import sample_tower
from a_targets_v3 import stream
from visibility import figure_visible_pair, render_constants
from l3_sampler import STABLE_MIN          # a stabil szintek margójának alsó határa (0,2)

DECOY_U = 0.25                 # a csali szint margójának felső határa (hallgató, 2026-11-21)
BLOCK_COLORS = ("neutral_1", "neutral_2")   # mint a régi a_generator-ban: alulról váltakozva
MAX_TRIES = 100_000            # biztonsági korlát: ennyi régi sorsolás után sincs megfelelő torony → hiba
TOWER_LEVELS = ("easy", "hard")             # az l3 külön tervben
MARGIN_TOL = 1e-9              # a tükrös fizika összevetésének tűrése
VIS = render_constants()       # a bábu és a kamera méretei a render_v3.py-ból


def decoy_levels(result):
    """A csali szintek sorszámai: stabil szint, margó < DECOY_U, és a közelebbi pereme a dőléssel
    ellentétes oldalon van (szabály 1–2: bármelyik stabil szint lehet, a fölötte és alatta lévő is).
    result: egy "falls" ítéletű check_tower() eredmény."""
    fall = result["direction"]
    out = []
    for lv in result["levels"]:
        if lv["status"] != "stable" or lv["margin"] >= DECOY_U:
            continue
        near = "left" if lv["com"] - lv["lo"] < lv["hi"] - lv["com"] else "right"
        if near != fall:
            out.append(lv["level"])
    return out


def sample_tower_v3(rng, n_blocks, direction, tricky, offset, rejects):
    """A régi sample_tower() egymás után, amíg a trükkösség is stimmel:
    tricky=True → legalább egy csali szint; tricky=False → egy sem (szabály 3);
    minden stabil szint margója ≥ STABLE_MIN (hallgató, 2026-11-22: (a));
    és a túloldali bábu mindkét helyén (180 ± offset) teljesen látható.
    Az elvetéseket a rejects számolja, az új okok: "stable_margin_low", "tricky_mismatch", "figure_hidden"."""
    for _ in range(MAX_TRIES):
        blocks, result = sample_tower(rng, n_blocks, direction, rejects)
        if any(lv["status"] == "stable" and lv["margin"] < STABLE_MIN for lv in result["levels"]):
            reason = "stable_margin_low"
        elif bool(decoy_levels(result)) != tricky:
            reason = "tricky_mismatch"
        elif not figure_visible_pair(blocks, offset, VIS):
            reason = "figure_hidden"
        else:
            return blocks, result
        rejects[reason] = rejects.get(reason, 0) + 1
    raise RuntimeError(f"{MAX_TRIES} próba után sincs megfelelő torony ({n_blocks} hasáb, {direction}, trükkös={tricky})")


def mirror(blocks):
    """A torony tükörképe: x → −x (a szélesség, a magasság és a szín marad).
    A + 0.0 a −0.0-t 0.0-ra írja, hogy a fájlba ne kerüljön "-0.0"."""
    return [{**b, "x": round(-b["x"], 3) + 0.0} for b in blocks]


def build_towers(targets, pairs, batch):
    """Az easy és a hard alapjelenetek tornyai a "towers" folyamból; a származtatottaké:
    figure_move → ugyanaz a torony; mirror, both → mirror(alap).
    Az l3 kimarad (külön terv).
    Visszatérés: (scenes, physics, rejects)
        scene:   scene_id, kind, level, tricky, blocks (színekkel), red_side, figure_base, figure_offset
        physics: scene_id, a check_tower() eredménye, decoys (a csali szintek sorszámai)
        rejects: elvetett régi sorsolások okonként, hasábszám szerint (→ manifest)."""
    rng = stream(batch, "towers")
    by_id = {t["scene_id"]: t for t in targets}
    scenes, physics, rejects = [], [], {}

    def add(target, blocks):
        result = check_tower(blocks)
        scenes.append({"scene_id": target["scene_id"], "kind": "tower", "level": target["level"],
                       "tricky": target["tricky"], "blocks": blocks, "red_side": target["red_side"],
                       "figure_base": target["figure_base"], "figure_offset": target["figure_offset"]})
        physics.append({"scene_id": target["scene_id"], **result,
                        "decoys": decoy_levels(result) if result["verdict"] == "falls" else []})

    for p in pairs:                                   # a párok sorrendje rögzített → determinisztikus
        if p["level"] not in TOWER_LEVELS:
            continue
        base, derived = by_id[p["base"]], by_id[p["derived"]]
        n = base["n_blocks"]
        blocks, _ = sample_tower_v3(rng, n, base["direction"], base["tricky"], base["figure_offset"],
                                    rejects.setdefault(n, {}))
        for i, b in enumerate(blocks):
            b["color"] = BLOCK_COLORS[i % 2]          # a szín a fizikát nem befolyásolja
        add(base, blocks)
        add(derived, [dict(b) for b in blocks] if p["transform"] == "figure_move" else mirror(blocks))

    scenes.sort(key=lambda s: s["scene_id"])
    physics.sort(key=lambda r: r["scene_id"])
    return scenes, physics, rejects


def check_towers(targets, pairs, scenes, physics):
    """Ellenőrzés; a hibák listája (üres = rendben):
    1. minden jelenet: a check_tower() "falls", az iránya = a cél iránya, a hasábszám stimmel;
    2. a trükkösség stimmel (a csali szintek száma > 0 ⇔ tricky);
    3. a párban: figure_move → azonos hasábok; mirror/both → a származtatott = mirror(alap);
       és a fizika is tükrös: ugyanaz a szint dől, ellentétes irányba, ugyanazok a margók (tűréssel);
    4. a túloldali bábu mindkét helyén (180 ± szórás) teljesen látható;
    5. minden stabil szint margója ≥ STABLE_MIN."""
    errors = []
    tgt = {t["scene_id"]: t for t in targets}
    scn = {s["scene_id"]: s for s in scenes}
    phy = {r["scene_id"]: r for r in physics}
    want_ids = {t["scene_id"] for t in targets if t["level"] in TOWER_LEVELS}
    if set(scn) != want_ids or set(phy) != want_ids:
        return ["0. a jelenetek halmaza nem egyezik az easy és hard célokéval"]

    for sid in sorted(want_ids):
        t, s, r = tgt[sid], scn[sid], phy[sid]
        if r["verdict"] != "falls" or r.get("direction") != t["direction"]:
            errors.append(f"1. {sid}: {r['verdict']} / {r.get('direction')}, a cél: falls / {t['direction']}")
        if len(s["blocks"]) != t["n_blocks"]:
            errors.append(f"1. {sid}: {len(s['blocks'])} hasáb, {t['n_blocks']} kellene")
        if bool(r["decoys"]) != t["tricky"]:
            errors.append(f"2. {sid}: csali szintek {r['decoys']}, trükkös={t['tricky']}")
        if not figure_visible_pair(s["blocks"], t["figure_offset"], VIS):
            errors.append(f"4. {sid}: a túloldali bábu takart")
        if any(lv["status"] == "stable" and lv["margin"] < STABLE_MIN for lv in r["levels"]):
            errors.append(f"5. {sid}: stabil szint {STABLE_MIN} alatti margóval")

    for p in pairs:
        if p["level"] not in TOWER_LEVELS:
            continue
        b, d = scn[p["base"]], scn[p["derived"]]
        rb, rd = phy[p["base"]], phy[p["derived"]]
        if p["transform"] == "figure_move":
            if d["blocks"] != b["blocks"]:
                errors.append(f"3. {p['pair_id']}: figure_move, de a hasábok eltérnek")
            continue
        if d["blocks"] != mirror(b["blocks"]):
            errors.append(f"3. {p['pair_id']}: {p['transform']}, de a torony nem az alap tükörképe")
        if rd.get("level") != rb.get("level") or rd.get("direction") == rb.get("direction"):
            errors.append(f"3. {p['pair_id']}: a tükrös fizika nem ugyanazt a szintet / nem az ellentétes irányt adja")
        mb = [lv["margin"] for lv in rb["levels"]]
        md = [lv["margin"] for lv in rd["levels"]]
        if len(mb) != len(md) or any(abs(x - y) > MARGIN_TOL for x, y in zip(mb, md)):
            errors.append(f"3. {p['pair_id']}: a tükrös margók eltérnek")
    return errors
