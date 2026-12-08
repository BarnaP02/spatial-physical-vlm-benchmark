"""PILOT_02 – a szimulációs szűrő 1. szakasza: célonként K jelölt torony (sima Python, Blender nélkül).

Minden pár alapjelenetéhez K jelölt a statikai szabályokkal (easy/hard: sample_tower_v3; l3: sample_l3);
a származtatott jelölt: figure_move → ugyanaz a torony, mirror/both → tükörkép.
A 2. szakasz (sim_check.py, Blender) minden jelöltet leszimulál, a 3. (sim_select.py) kiválasztja
páronként az első elfogadottat. Mivel K rögzített, a köteg determinisztikus marad.
Terv: run_log 2026-11-22 (szimuláció = ground truth; szűrő minden szinten; K = 4).
"""
from a_targets_v3 import stream
from a_towers_v3 import BLOCK_COLORS, VIS, decoy_levels, mirror, sample_tower_v3
from l3_sampler import STABLE_MIN, check_l3, depths, fall_kind, sample_l3
from tower_physics import check_tower
from tree_physics import check_tree
from visibility import figure_visible_pair

K = 4                                   # jelölt célonként (hallgató, 2026-11-22)


def cand_id(scene_id, k):
    return f"{scene_id}#c{k}"


def _static(blocks, level):
    """A statikai eredmény a fizikai fájlhoz: easy/hard a check_tower(), l3 a check_tree();
    mindkettőnél "fallen" (a leeső hasábok) és "decoys" (a csali szintek)."""
    if level == "l3":
        r = check_tree(blocks)
        extra = {"fall": fall_kind(blocks, r)}
    else:
        r = check_tower(blocks)
        extra = {"fallen": list(range(r["level"], len(blocks)))} if r["verdict"] == "falls" else {}
    return {**r, **extra, "decoys": decoy_levels(r) if r["verdict"] == "falls" else []}


def _scene(target, k, blocks):
    return {"scene_id": cand_id(target["scene_id"], k), "target": target["scene_id"], "k": k, "kind": "tower",
            "level": target["level"], "tricky": target["tricky"], "fall": target["fall"], "blocks": blocks,
            "red_side": target["red_side"], "figure_base": target["figure_base"],
            "figure_offset": target["figure_offset"], "sun_turn_deg": target["sun_turn_deg"],
            "figure_yaw_extra": target["figure_yaw_extra"]}


def build_candidates(targets, pairs, batch):
    """Minden pár alapjelenetéhez K jelölt torony a mostani sorsolókkal
    (easy/hard: a "towers" folyam; l3: az "l3" folyam, szülővel, z-vel, mélység szerinti színnel);
    a származtatott jelölt: figure_move → ugyanaz, mirror/both → tükörkép.
    Jelöltazonosító: "<scene_id>#c<k>". Visszatérés: (candidates, static_physics, rejects)."""
    rng_towers, rng_l3 = stream(batch, "towers"), stream(batch, "l3")
    by_id = {t["scene_id"]: t for t in targets}
    cands, phys, rejects = [], [], {}
    for p in pairs:                                       # a párok sorrendje rögzített → determinisztikus
        base, derived = by_id[p["base"]], by_id[p["derived"]]
        for k in range(K):
            if p["level"] == "l3":
                blocks, _ = sample_l3(rng_l3, base["direction"], base["fall"], rejects.setdefault("l3", {}))
                for b, d in zip(blocks, depths([b["parent"] for b in blocks])):
                    b["color"] = BLOCK_COLORS[d % 2]      # mélység szerinti szín (hallgató, 2026-11-22)
            else:
                n = base["n_blocks"]
                blocks, _ = sample_tower_v3(rng_towers, n, base["direction"], base["tricky"],
                                            base["figure_offset"], rejects.setdefault(f"{n}_blocks", {}))
                for i, b in enumerate(blocks):
                    b["color"] = BLOCK_COLORS[i % 2]
            dblocks = [dict(b) for b in blocks] if p["transform"] == "figure_move" else mirror(blocks)
            for t, bl in ((base, blocks), (derived, dblocks)):
                cands.append(_scene(t, k, bl))
                phys.append({"scene_id": cand_id(t["scene_id"], k), **_static(bl, p["level"])})
    return cands, phys, rejects


def sim_jobs(candidates, pairs):
    """Amit szimulálni kell: minden alap jelölt és a tükrözött (mirror/both) származtatott jelöltek.
    A figure_move-os származtatott ugyanaz a torony, a bábu nincs a szimulációban, ezért nem kell kétszer.
    Visszatérés: a jelöltek listája (scenes.jsonl formátumban, a scene_id a jelöltazonosító)."""
    skip = {p["derived"] for p in pairs if p["transform"] == "figure_move"}
    return [c for c in candidates if c["target"] not in skip]


def check_candidates(targets, pairs, candidates, physics):
    """Ellenőrzés; a hibák listája (üres = rendben):
    1. minden célhoz pontosan K jelölt (k = 0..K−1);
    2. a párban: figure_move → azonos hasábok; mirror/both → a származtatott = mirror(alap);
    3. statikai szabályok jelöltenként: easy/hard – "falls", a cél iránya és hasábszáma, trükkösség,
       minden stabil szint ≥ STABLE_MIN; l3 – check_l3 üres (a cél irányával), a leesés = a cél fall-ja;
    4. a túloldali bábu mindkét helyén (180 ± szórás) látható."""
    errors = []
    tgt = {t["scene_id"]: t for t in targets}
    cnd = {c["scene_id"]: c for c in candidates}
    phy = {r["scene_id"]: r for r in physics}
    want = {cand_id(t, k) for t in tgt for k in range(K)}
    if set(cnd) != want or set(phy) != want:
        return ["1. a jelöltek halmaza nem a célok × K"]
    for p in pairs:
        for k in range(K):
            b, d = cnd[cand_id(p["base"], k)], cnd[cand_id(p["derived"], k)]
            if d["blocks"] != (b["blocks"] if p["transform"] == "figure_move" else mirror(b["blocks"])):
                errors.append(f"2. {p['pair_id']} c{k}: a származtatott torony nem az elvárt")
    for cid in sorted(want):
        c, r = cnd[cid], phy[cid]
        t = tgt[c["target"]]
        if t["level"] == "l3":
            errs = check_l3(c["blocks"], t["direction"])
            if errs:
                errors.append(f"3. {cid}: {errs[:2]}")
            elif r.get("fall") != t["fall"]:
                errors.append(f"3. {cid}: leesés {r.get('fall')}, a cél: {t['fall']}")
        else:
            if r["verdict"] != "falls" or r.get("direction") != t["direction"] or len(c["blocks"]) != t["n_blocks"]:
                errors.append(f"3. {cid}: {r['verdict']} / {r.get('direction')} / {len(c['blocks'])} hasáb")
            elif bool(r["decoys"]) != t["tricky"]:
                errors.append(f"3. {cid}: csali {r['decoys']}, trükkös={t['tricky']}")
            elif any(lv["status"] == "stable" and lv["margin"] < STABLE_MIN for lv in r["levels"]):
                errors.append(f"3. {cid}: stabil szint {STABLE_MIN} alatt")
        if not figure_visible_pair(c["blocks"], t["figure_offset"], VIS):
            errors.append(f"4. {cid}: a túloldali bábu takart")
    return errors


def main():
    """Futtatás (a pipeline/ mappából): python3 a_candidates_v3.py <köteg> <kimeneti mappa>
    Kimenet: candidates.jsonl, static_physics.jsonl, jobs.jsonl (a sim_check.py bemenete),
    targets.jsonl, pairs.jsonl, candidates_manifest.json. Ha a mappa létezik, leáll."""
    import hashlib
    import json
    import sys
    from pathlib import Path
    from a_targets_v3 import build_batch, check_batch

    batch, out = int(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        raise RuntimeError(f"{out} már létezik, nem írok felül.")
    targets, pairs = build_batch(batch)
    errs = check_batch(targets, pairs)
    cands, phys, rejects = build_candidates(targets, pairs, batch)
    errs += check_candidates(targets, pairs, cands, phys)
    if errs:
        raise RuntimeError(f"ellenőrzési hiba: {errs[:5]}")
    out.mkdir(parents=True)
    files = {"targets.jsonl": targets, "pairs.jsonl": pairs, "candidates.jsonl": cands,
             "static_physics.jsonl": phys, "jobs.jsonl": sim_jobs(cands, pairs)}
    for name, rows in files.items():
        with open(out / name, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    manifest = {"batch": batch, "k": K, "rejects": rejects, "script_sha256": sha(__file__),
                "files": {name: sha(out / name) for name in files}}
    (out / "candidates_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                                  encoding="utf-8")
    print(f"Kész: {out} ({len(cands)} jelölt, {len(files['jobs.jsonl'])} szimulálandó)")


if __name__ == "__main__":
    main()
