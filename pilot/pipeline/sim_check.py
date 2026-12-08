"""PILOT_02 – a szimulációs szűrő 2. szakasza: minden jelölt minden súrlódással (Blender, render nélkül).

Futtatás (a pipeline/ mappából):
    blender --background --factory-startup --python-exit-code 1 --python sim_check.py -- <jobs.jsonl> <kimeneti mappa>
Bemenet: a jelöltek scenes.jsonl formátumban (a_candidates_v3.sim_jobs), a scene_id a jelöltazonosító.
Kimenet: sim_results.jsonl (jelölt, súrlódás, helyzetek előtte/utána, képkockánkénti trajektória)
és sim_manifest.json (beállítások, Blender-verzió, a szkriptek és a bemenet SHA-256-ja).
Csak szimulál és rögzít; a választ nem ismeri, az elfogadás a sim_select.py dolga.
Ha a kimeneti mappa létezik, leáll. Terv: run_log 2026-11-22 (robusztussági ellenőrzés, első billenés).
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_after as ra                    # ugyanaz a fizika, mint a dolgozat ábráin
import render_v3 as rv

FRICTIONS = (0.4, 0.5, 0.6)                  # hallgató, 2026-11-22


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def simulate_one(sc, friction):
    """Egy jelölt egy súrlódással: (before, after, traj)."""
    scene, gpu = rv.setup(rv.RES_TABLE)      # a setup az üres jelenetet is előállítja (képek nem készülnek)
    rv.build_tower(scene, sc)
    frames = ra.add_physics(scene, sc, friction)
    n = len(sc["blocks"])
    scene.frame_set(1)
    before = ra.block_poses(scene, n)
    traj = ra.simulate(scene, frames, n)
    return before, ra.block_poses(scene, n), traj, gpu


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    jobs_path, out = Path(args[0]), Path(args[1])
    if out.exists():
        raise RuntimeError(f"{out} már létezik, nem írok felül.")
    jobs = [json.loads(l) for l in jobs_path.read_text(encoding="utf-8").splitlines()]
    out.mkdir(parents=True)
    gpu = None
    with open(out / "sim_results.jsonl", "w", encoding="utf-8") as f:
        for k, sc in enumerate(jobs, start=1):
            for fr in FRICTIONS:
                before, after, traj, gpu = simulate_one(sc, fr)
                f.write(json.dumps({"scene_id": sc["scene_id"], "friction": fr, "before": before,
                                    "after": after, "traj": traj}) + "\n")
            if k % 20 == 0 or k == len(jobs):
                print(f"[{k}/{len(jobs)}]", flush=True)
    manifest = {
        "jobs": str(jobs_path), "jobs_sha256": sha256(jobs_path), "n_jobs": len(jobs), "frictions": FRICTIONS,
        "blender": bpy.app.version_string, "gpu": gpu, "script_sha256": sha256(__file__),
        "render_after_sha256": sha256(ra.__file__), "render_v3_sha256": sha256(rv.__file__),
        "settings": {"restitution": ra.RESTITUTION, "sim_seconds": ra.SIM_SECONDS, "fps": ra.FPS,
                     "substeps": ra.SUBSTEPS, "solver_iterations": ra.SOLVER_ITERATIONS, "margin": ra.MARGIN,
                     "collision_shape": "BOX", "mass": "w*h*BLOCK_DEPTH"},
        "sim_results_sha256": sha256(out / "sim_results.jsonl"),
    }
    (out / "sim_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8")
    print(f"Kész: {out} ({len(jobs)} jelölt × {len(FRICTIONS)} súrlódás)")


if __name__ == "__main__":
    main()
