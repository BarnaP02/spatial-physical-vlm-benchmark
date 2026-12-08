"""PILOT_02 – a szimulációs szűrő 3. szakasza: elfogadás és kiválasztás (sima Python).

A szimuláció a ground truth (hallgató, 2026-11-22). A dőlés iránya = az első billenés iránya:
az első képkocka, amelyen bármely hasáb bal–jobb dőlése a kezdetihez képest > ONSET_ANGLE fok.
  G1 – van első billenés, és az azonos képkockán billenők mind egy irányba dőlnek;
  G2 – ez az irány = a cél iránya;
  G3 – G1 és G2 mindhárom súrlódáson (0,4 / 0,5 / 0,6) teljesül.
Láncreakció, szétválás, megcsúszás megengedett; csak rögzítjük.
Páronként az első k, amelyre az alap és a származtatott jelölt is elfogadott; ha nincs ilyen: hiba.

Futtatás (a pipeline/ mappából): python3 sim_select.py <stage1 mappa> <sim mappa> <kimeneti mappa>
Kimenet: scenes.jsonl, physics.jsonl (statikai + szimulációs eredmény), select_report.json, select_manifest.json.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from compare_sim import classify, expected_fallen

ONSET_ANGLE = 5.0           # fok; a stabil hasábok remegése a mérések szerint ≤ 0,3°
FRICTIONS = (0.4, 0.5, 0.6)


def onset(traj):
    """Az első billenés: (képkocka sorszáma 0-tól, a billenő hasábok, irány) vagy None, ha nincs.
    Az irány None, ha az azonos képkockán billenők ellentétes irányba dőlnek (kétértelmű)."""
    start = [blk[2] for blk in traj[0]]
    for f, row in enumerate(traj):
        moved = [(i, blk[2] - start[i]) for i, blk in enumerate(row) if abs(blk[2] - start[i]) > ONSET_ANGLE]
        if moved:
            dirs = {"right" if d > 0 else "left" for _, d in moved}
            return {"frame": f, "blocks": [i for i, _ in moved], "direction": dirs.pop() if len(dirs) == 1 else None}
    return None


def judge(static_phys, sims, direction):
    """Egy jelölt a három súrlódással. sims: {súrlódás: sim rekord}; direction: a cél iránya.
    Visszatérés: (elfogadva, részletek súrlódásonként és a hiba oka)."""
    n = len(sims[FRICTIONS[0]]["before"])
    exp = expected_fallen(static_phys, n)
    unstable = static_phys.get("level")
    detail, reasons = {}, []
    for fr in FRICTIONS:
        s = sims[fr]
        o = onset(s["traj"])
        fell, slid = classify(s["before"], s["after"])
        detail[str(fr)] = {"onset": o, "fell": fell, "slid": slid,
                           "chain": sorted(set(fell) - set(exp)), "split": sorted(set(exp) - set(fell)),
                           "static_unstable_in_onset": bool(o) and unstable in o["blocks"]}
        if o is None:
            reasons.append(f"{fr}: nincs billenés")
        elif o["direction"] is None:
            reasons.append(f"{fr}: kétértelmű első billenés")
        elif o["direction"] != direction:
            reasons.append(f"{fr}: az első billenés {o['direction']}, a cél {direction}")
    return not reasons, {"frictions": detail, "reasons": reasons}


def select(targets, pairs, candidates, static, sims_by_cand, k_max):
    """Páronként az első k, amelyre az alap és a származtatott jelölt is elfogadott.
    A figure_move-os származtatott jelölt az alapjelölt szimulációját használja (ugyanaz a torony).
    Visszatérés: (scenes, physics, report); hiba, ha egy párnak nincs elfogadott jelöltje."""
    tgt = {t["scene_id"]: t for t in targets}
    cand = {c["scene_id"]: c for c in candidates}
    stat = {r["scene_id"]: r for r in static}
    scenes, physics = [], []
    report = {"accepted": Counter(), "tried": Counter(), "k_used": Counter(), "reasons": Counter()}
    for p in pairs:
        chosen = None
        for k in range(k_max):
            ok_all, judged = True, {}
            for role in ("base", "derived"):
                sid = p[role]
                cid = f"{sid}#c{k}"
                sim_id = f"{p['base']}#c{k}" if (role == "derived" and p["transform"] == "figure_move") else cid
                acc, det = judge(stat[cid], sims_by_cand[sim_id], tgt[sid]["direction"])
                report["tried"][p["level"]] += 1
                report["accepted"][p["level"]] += acc
                for r in det["reasons"]:
                    report["reasons"][f"{p['level']}: {r.split(': ', 1)[1].split(' ')[0]}"] += 1
                judged[role] = (cid, det)
                ok_all &= acc
            if ok_all:
                chosen = (k, judged)
                break
        if chosen is None:
            raise RuntimeError(f"{p['pair_id']}: {k_max} jelöltből egyik sem fogadható el (több jelölt kell)")
        k, judged = chosen
        report["k_used"][k] += 1
        for role in ("base", "derived"):
            cid, det = judged[role]
            c = cand[cid]
            scenes.append({**{key: v for key, v in c.items() if key not in ("scene_id", "target", "k")},
                           "scene_id": c["target"], "candidate": cid})
            physics.append({"scene_id": c["target"], "candidate": cid, "static": stat[cid], "sim": det,
                            "direction": tgt[c["target"]]["direction"]})
    scenes.sort(key=lambda s: s["scene_id"])
    physics.sort(key=lambda r: r["scene_id"])
    return scenes, physics, {key: dict(v) for key, v in report.items()}


def check_selected(targets, pairs, scenes, physics):
    """A végső köteg ellenőrzése (hibalista, üres = rendben):
    1. minden célhoz pontosan egy jelenet, és egy elfogadott jelöltből jön (a jelölt a célé);
    2. a párban ugyanaz a k, és figure_move → azonos hasábok, mirror/both → tükörkép;
    3. a szimulációs első billenés minden súrlódáson a cél iránya."""
    from a_towers_v3 import mirror
    errors = []
    tgt = {t["scene_id"]: t for t in targets}
    scn = {s["scene_id"]: s for s in scenes}
    phy = {r["scene_id"]: r for r in physics}
    if set(scn) != set(tgt) or set(phy) != set(tgt) or len(scenes) != len(targets):
        return ["1. a jelenetek halmaza nem egyezik a célokéval"]
    for sid, s in scn.items():
        if not s["candidate"].startswith(sid + "#c"):
            errors.append(f"1. {sid}: idegen jelölt {s['candidate']}")
        for fr, d in phy[sid]["sim"]["frictions"].items():
            if not d["onset"] or d["onset"]["direction"] != tgt[sid]["direction"]:
                errors.append(f"3. {sid} ({fr}): az első billenés nem a cél iránya")
    for p in pairs:
        b, d = scn[p["base"]], scn[p["derived"]]
        if b["candidate"].split("#")[1] != d["candidate"].split("#")[1]:
            errors.append(f"2. {p['pair_id']}: eltérő jelölt a párban")
        if d["blocks"] != (b["blocks"] if p["transform"] == "figure_move" else mirror(b["blocks"])):
            errors.append(f"2. {p['pair_id']}: a származtatott torony nem az elvárt")
    return errors


def main():
    stage1, sim_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    if out.exists():
        raise RuntimeError(f"{out} már létezik, nem írok felül.")
    load = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
    targets, pairs = load(stage1 / "targets.jsonl"), load(stage1 / "pairs.jsonl")
    candidates, static = load(stage1 / "candidates.jsonl"), load(stage1 / "static_physics.jsonl")
    k_max = json.load(open(stage1 / "candidates_manifest.json"))["k"]
    sims = {}
    for r in load(sim_dir / "sim_results.jsonl"):
        sims.setdefault(r["scene_id"], {})[r["friction"]] = r
    scenes, physics, report = select(targets, pairs, candidates, static, sims, k_max)
    errs = check_selected(targets, pairs, scenes, physics)
    if errs:
        raise RuntimeError(f"ellenőrzési hiba: {errs[:5]}")
    out.mkdir(parents=True)
    for name, rows in (("scenes.jsonl", scenes), ("physics.jsonl", physics)):
        with open(out / name, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
    (out / "select_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    manifest = {"stage1": str(stage1), "sim": str(sim_dir), "onset_angle": ONSET_ANGLE, "frictions": FRICTIONS,
                "script_sha256": sha(__file__), "sim_results_sha256": sha(sim_dir / "sim_results.jsonl"),
                "candidates_sha256": sha(stage1 / "candidates.jsonl"),
                "files": {n: sha(out / n) for n in ("scenes.jsonl", "physics.jsonl", "select_report.json")}}
    (out / "select_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"Kész: {out} ({len(scenes)} jelenet)")


if __name__ == "__main__":
    main()
