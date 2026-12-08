"""PILOT_02 – csak a dolgozat ábráihoz: a torony a dőlés előtt és után (Blender rigid body, Bullet).

SOHA nem kerül az item bankba, és nem megy a modell elé (elárulja a választ).
Mint a render_v3: csak a scenes.jsonl-t olvassa, a választ (physics) NEM ismeri;
az összevetés a statikai számolással külön szkriptben van (compare_sim.py).

Futtatás (a pipeline/ mappából):
    blender --background --factory-startup --python-exit-code 1 --python render_after.py -- \
        <items mappa> <kimeneti mappa> [--sim-only] [--only <scene_id> ...]
Kimenet: before/<scene_id>.png, after/<scene_id>.png (külön mappákban; hallgató, 2026-11-22),
sim_results.jsonl, after_manifest.json.
A before kép ugyanazzal a render_v3-as jelenetépítéssel készül, mint a kérdésekhez szánt kép
(a rigid body világ az 1. képkockán nem mozdít semmit), így azzal képpontra egyezőnek kell lennie.
--sim-only: csak szimuláció, render nélkül (a determinizmus gyors ellenőrzéséhez).
Ha a kimeneti mappa létezik, leáll. Terv: hallgató, 2026-11-22 („jó a váz”).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_v3 as rv                      # a jelenetépítés ugyanaz, mint az item bank képeinél

FRICTION = 0.5          # súrlódás (hasáb–hasáb, hasáb–asztal)
RESTITUTION = 0.0       # nem pattan
SIM_SECONDS = 3.0
FPS = 24
SUBSTEPS = 60           # lépés / képkocka (a Blender alapja 10; a pontosság miatt több)
SOLVER_ITERATIONS = 50
MARGIN = 0.001          # ütközési ráhagyás (kicsi, hogy a hasábok ne „lebegjenek”)


def _rigid(obj, kind, friction):
    """Rigid body hozzáadása egy objektumhoz (a Blender operátora a kijelölt, aktív objektumon dolgozik)."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.rigidbody.object_add(type=kind)
    rb = obj.rigid_body
    rb.collision_shape = "BOX"
    rb.friction = friction
    rb.restitution = RESTITUTION
    rb.use_margin = True
    rb.collision_margin = MARGIN
    return rb


def add_physics(scene, sc, friction=FRICTION):
    """Rigid body világ; az asztal és a két kocka rögzített, a hasábok mozgók, BOX alakkal,
    a tömeg = w · h · BLOCK_DEPTH (egyenletes sűrűség, mint a statikai számolásban).
    A bábu nem vesz részt a szimulációban (díszlet). friction: a súrlódás (a robusztussági
    ellenőrzés 0,4 / 0,5 / 0,6-tal futtatja; hallgató, 2026-11-22)."""
    frames = round(SIM_SECONDS * FPS)
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, frames
    bpy.ops.rigidbody.world_add()
    world = scene.rigidbody_world
    world.substeps_per_frame = SUBSTEPS
    world.solver_iterations = SOLVER_ITERATIONS
    world.point_cache.frame_start, world.point_cache.frame_end = 1, frames
    for name in ("table", "red_cube", "blue_cube"):
        _rigid(bpy.data.objects[name], "PASSIVE", friction)
    for i, b in enumerate(sc["blocks"]):
        rb = _rigid(bpy.data.objects[f"block{i}"], "ACTIVE", friction)
        rb.mass = b["w"] * b["h"] * rv.BLOCK_DEPTH
    return frames


def tilt(obj):
    """Előjeles bal–jobb dőlés fokban: a hasáb saját függőleges tengelyének x-irányú hajlása
    (pozitív = jobbra, a kamera szerint). Független a csúszástól és a függőleges tengely körüli fordulástól."""
    m = obj.matrix_world
    return math.degrees(math.atan2(m[0][2], m[2][2]))


def simulate(scene, frames, n):
    """A képkockák sorban léptetése az utolsóig (a rigid body cache így épül fel);
    képkockánként minden hasábra [x, z, előjeles dőlés] (a trajektória: az első billenés ebből számolható)."""
    traj = []
    for f in range(1, frames + 1):
        scene.frame_set(f)
        row = []
        for i in range(n):
            o = bpy.data.objects[f"block{i}"]
            row.append([round(o.matrix_world.translation.x, 4), round(o.matrix_world.translation.z, 4),
                        round(tilt(o), 3)])
        traj.append(row)
    return traj


def block_poses(scene, n):
    """Hasábonként a középpont helye (x, y, z) és az elfordulás szöge fokban, az aktuális képkockán."""
    out = []
    for i in range(n):
        m = bpy.data.objects[f"block{i}"].matrix_world
        x, y, z = m.translation
        out.append([round(x, 6), round(y, 6), round(z, 6), round(math.degrees(m.to_quaternion().angle), 4)])
    return out


def render_pair(sc, out, render=True, friction=FRICTION):
    """1. képkocka → before/<id>.png; szimuláció; utolsó képkocka → after/<id>.png.
    Visszaadja a kezdő és a végső helyzeteket, a trajektóriát, a képek nevét és a GPU nevét."""
    scene, gpu = rv.setup(rv.RES_TABLE)
    rv.build_tower(scene, sc)
    frames = add_physics(scene, sc, friction)
    n = len(sc["blocks"])
    scene.frame_set(1)
    before = block_poses(scene, n)
    names = []
    if render:
        names.append(f"before/{sc['scene_id']}.png")
        rv.render_to(scene, out / names[-1])
    traj = simulate(scene, frames, n)
    after = block_poses(scene, n)
    if render:
        names.append(f"after/{sc['scene_id']}.png")
        rv.render_to(scene, out / names[-1])
    return before, after, traj, names, gpu


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    """Jelenetenként render_pair; sim_results.jsonl (helyzetek előtte/utána) és manifest
    (beállítások, Blender-verzió, a szkript SHA-256-ja). Ha a kimeneti mappa létezik, leáll."""
    args = sys.argv[sys.argv.index("--") + 1:]
    items, out = Path(args[0]), Path(args[1])
    render = "--sim-only" not in args
    only = set(args[args.index("--only") + 1:]) if "--only" in args else None
    if out.exists():
        raise RuntimeError(f"{out} már létezik, nem írok felül.")
    scenes_path = items / "scenes.jsonl"
    scenes = [json.loads(l) for l in scenes_path.read_text(encoding="utf-8").splitlines()]
    scenes = [s for s in scenes if s["kind"] == "tower" and (only is None or s["scene_id"] in only)]

    out.mkdir(parents=True)
    if render:
        (out / "before").mkdir()
        (out / "after").mkdir()
    images, gpu = {}, None
    with open(out / "sim_results.jsonl", "w", encoding="utf-8") as f:
        for k, sc in enumerate(scenes, start=1):
            before, after, traj, names, gpu = render_pair(sc, out, render)
            f.write(json.dumps({"scene_id": sc["scene_id"], "before": before, "after": after, "traj": traj}) + "\n")
            images.update({n: sha256(out / n) for n in names})
            print(f"[{k}/{len(scenes)}] {sc['scene_id']}", flush=True)
    manifest = {
        "items": str(items), "scenes_sha256": sha256(scenes_path), "only": sorted(only) if only else None,
        "render": render, "blender": bpy.app.version_string, "gpu": gpu,
        "script_sha256": sha256(__file__), "render_v3_sha256": sha256(rv.__file__),
        "settings": {"friction": FRICTION, "restitution": RESTITUTION, "sim_seconds": SIM_SECONDS, "fps": FPS,
                     "substeps": SUBSTEPS, "solver_iterations": SOLVER_ITERATIONS, "margin": MARGIN,
                     "collision_shape": "BOX", "mass": "w*h*BLOCK_DEPTH"},
        "sim_results_sha256": sha256(out / "sim_results.jsonl"),
        "images": images,
    }
    (out / "after_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
    print(f"Kész: {out} ({len(scenes)} jelenet, {len(images)} kép)")


if __name__ == "__main__":
    main()
