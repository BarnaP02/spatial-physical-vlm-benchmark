"""PILOT_01 – 3a. lépés: a fizikai címkék ellenőrzése merevtest-szimulációval (Blender, Bullet).

Futtatás (a pipeline/ mappából):
    blender --background --factory-startup --python-exit-code 1 --python simulate.py -- \
        <items mappa> <kimeneti mappa> [--only <id> ...]
    blender --background --factory-startup --python-exit-code 1 --python simulate.py -- --selftest

Bemenet: <items mappa>/scenes.jsonl (a geometria) és physics.jsonl (az analitikus címkék).
Kimenet: <kimeneti mappa>/simulation.jsonl (ellenőrzésenként: címke, szimuláció, fokozat) és
sim_manifest.json. Ha a kimeneti mappa létezik, leáll. Az items mappába nem ír.
--selftest: kézzel megadott, biztos kimenetelű esetek; ha valamelyik nem a várt eredményt adja,
a szimulációs beállítás hibás, nem az itemek (SZ5). Fájlt nem ír, a kilépési kód jelzi az eredményt.

Ellenőrzések (SZ1): 40 torony; 40 B tárgy elforgatott helyzetben (B-P / B-K címke);
40 B tárgy eredeti helyzetben (B4: meg kell állnia).
Fokozatok (SZ3): "ok"; "jelzés" (a szemrevételezésnél nézzük meg); "hiba" (→ generátorjavítás).
Terv: docs/PILOT_01_impl_plan_v1.md, 3a, SZ1–SZ5 (hallgató, 2026-10-25).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# ------------------------------------------------------------------ konstansok (SZ4)
FRICTION = 0.6                     # fa a fán körül: a hasáb billen, nem csúszik
RESTITUTION = 0.0                  # nem pattan
DENSITY = 1.0                      # egyforma sűrűség: tömeg = térfogat (mint a címkénél)
DAMPING = {"linear": 0.04, "angular": 0.1}   # a Blender alapértékei, kiírva, hogy látszódjanak
MARGIN = 0.001                     # ütközési ráhagyás; az alapérték (0,04) lekerekítené az éleket
FPS = 24
SUBSTEPS = 10                      # 24 · 10 = 240 lépés másodpercenként
ITERATIONS = 20
DURATION = 3.0                     # másodperc
MOVED = {"dist": 0.05, "angle_deg": 5.0}   # SZ2: ennél nagyobb elmozdulás / elfordulás = „elmozdult”

# a geometria ugyanaz, mint a render.py-ban (onnan nem importálható, mert az import elindítja)
BLOCK_DEPTH = 0.6
SIDE_CUBE = {"x": 2.5, "size": 0.4}
CUBE = 0.4
TABLE_SIZE = 60.0


# ------------------------------------------------------------------ jelenet
def setup():
    """Üres jelenet merevtest-világgal. Minden szimuláció előtt lefut, így az esetek nem hatnak egymásra."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = 1 + round(DURATION * FPS)
    bpy.ops.rigidbody.world_add()
    world = scene.rigidbody_world
    world.substeps_per_frame = SUBSTEPS
    world.solver_iterations = ITERATIONS
    world.point_cache.frame_start = scene.frame_start
    world.point_cache.frame_end = scene.frame_end
    return scene


def make_rigid(obj, kind, shape, mass=1.0):
    """Merev test a közös anyagjellemzőkkel. kind: "ACTIVE" (mozog) vagy "PASSIVE" (az asztal)."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.rigidbody.object_add(type=kind)
    rb = obj.rigid_body
    rb.collision_shape = shape
    rb.friction = FRICTION
    rb.restitution = RESTITUTION
    rb.use_margin = True
    rb.collision_margin = MARGIN
    rb.linear_damping = DAMPING["linear"]
    rb.angular_damping = DAMPING["angular"]
    if kind == "ACTIVE":
        rb.mass = mass
    return obj


def box(name, center, size):
    """Téglatest; a méret a hálóba égetve, az origó a közepén (= tömegközéppont)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, scale=size)
    obj = bpy.context.active_object
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.name = name
    return obj


def table():
    """Passzív asztal, a felső síkja z = 0."""
    make_rigid(box("table", (0.0, 0.0, -0.05), (TABLE_SIZE, TABLE_SIZE, 0.1)), "PASSIVE", "BOX")


def build_tower(blocks, red_side="right"):
    """A torony hasábjai alulról egymásra és a két oldalkocka, ugyanott, mint a képen. A bábu nincs benne (SZ1)."""
    table()
    objs, z = [], 0.0
    for i, b in enumerate(blocks):
        size = (b["w"], BLOCK_DEPTH, b["h"])
        o = box(f"block{i}", (b["x"], 0.0, z + b["h"] / 2), size)
        objs.append(make_rigid(o, "ACTIVE", "BOX", DENSITY * size[0] * size[1] * size[2]))
        z += b["h"]
    s = SIDE_CUBE["size"]
    red_x = SIDE_CUBE["x"] if red_side == "right" else -SIDE_CUBE["x"]
    cubes = [make_rigid(box(name, (x, 0.0, s / 2), (s, s, s)), "ACTIVE", "BOX", DENSITY * s ** 3)
             for name, x in (("red_cube", red_x), ("blue_cube", -red_x))]
    return objs, cubes


def build_object(cells):
    """A B tárgy egyetlen merev testként, ugyanott, mint a képen (a befoglaló téglalap közepe x = 0).

    A kockákat egy hálóvá egyesítjük, ütközési alakja a konvex burok: az asztalon álló tárgy
    alátámasztása így is a legalsó sor [lo, hi] szakasza, ahogy a címkénél (SZ4).
    A tömegközéppontot mi számoljuk (a kockaközéppontok átlaga), és oda tesszük az origót, mert
    a Blender az origót veszi tömegközéppontnak.
    """
    table()
    width = max(c for c, r in cells) + 1
    centers = [Vector(((c + 0.5 - width / 2) * CUBE, 0.0, (r + 0.5) * CUBE)) for c, r in cells]
    parts = [box(f"cube{i}", tuple(p), (CUBE, CUBE, CUBE)) for i, p in enumerate(centers)]
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = "object"
    com = sum(centers, Vector()) / len(centers)
    bpy.context.scene.cursor.location = com
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    return make_rigid(obj, "ACTIVE", "CONVEX_HULL", DENSITY * len(cells) * CUBE ** 3)


# ------------------------------------------------------------------ futtatás és mérés
def run(scene, objs):
    """Lefuttatja a szimulációt képkockánként, és tárgyanként visszaadja az elmozdulást."""
    start = {o.name: o.matrix_world.copy() for o in objs}
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for o in objs:
        m0, m1 = start[o.name], o.evaluated_get(depsgraph).matrix_world
        d = m1.translation - m0.translation
        angle = math.degrees(m0.to_quaternion().rotation_difference(m1.to_quaternion()).angle)
        result[o.name] = {"dx": round(d.x, 4), "dy": round(d.y, 4), "dz": round(d.z, 4),
                          "dist": round(d.length, 4), "angle_deg": round(angle, 2),
                          "moved": d.length > MOVED["dist"] or angle > MOVED["angle_deg"]}
    return result


def side(dx):
    return "right" if dx > 0 else "left"


def simulate_tower(blocks, level, red_side="right"):
    """Torony: a level-edik hasábtól felfelé esik le a rész (a címke szerint), alatta marad a maradék."""
    scene = setup()
    objs, cubes = build_tower(blocks, red_side)
    moves = run(scene, objs + cubes)
    falling = [moves[o.name] for o in objs[level:]]
    rest = [moves[o.name] for o in objs[:level]]
    masses = [b["w"] * b["h"] for b in blocks[level:]]          # a falling rész tömegközéppontjának elmozdulása
    com_dx = sum(m * f["dx"] for m, f in zip(masses, falling)) / sum(masses)
    top = falling[-1]
    return {
        "falls": top["moved"],                                  # SZ2/1: a felső hasáb elmozdult
        "direction": side(top["dx"]) if top["moved"] else None,  # SZ2/2: a felső hasáb x-elmozdulásának előjele
        "falling_com_direction": side(com_dx),
        "falling_all_moved": all(f["moved"] for f in falling),
        "remainder_moved": any(r["moved"] for r in rest),       # SZ2/3 (D6)
        "side_cube_moved": any(moves[c.name]["moved"] for c in cubes),
        "blocks": [moves[o.name] for o in objs],
        "cubes": {c.name: moves[c.name] for c in cubes},
    }


def simulate_object(cells):
    """B tárgy: megáll vagy feldől, és merre."""
    scene = setup()
    obj = build_object(cells)
    m = run(scene, [obj])["object"]
    return {"falls": m["moved"], "direction": side(m["dx"]) if m["moved"] else None, "motion": m}


# ------------------------------------------------------------------ összevetés a címkével (SZ2, SZ3)
def grade_tower(label, sim):
    errors, notes = [], []
    if not sim["falls"]:
        errors.append("nem dőlt le")
    elif sim["direction"] != label["direction"]:
        errors.append(f"irány: címke {label['direction']}, szimuláció {sim['direction']}")
    if sim["falls"] and sim["falling_com_direction"] != sim["direction"]:
        notes.append("a leeső rész tömegközéppontja másfelé mozdult, mint a felső hasáb")
    if sim["falls"] and not sim["falling_all_moved"]:
        notes.append("a leeső rész egyik hasábja a helyén maradt")
    if sim["remainder_moved"]:
        notes.append("a maradék torony is elmozdult")
    if sim["side_cube_moved"]:
        notes.append("egy oldalkocka elmozdult")
    return errors, notes


def grade_object(expected_status, expected_direction, sim):
    errors = []
    expected_falls = expected_status == "falls"
    if sim["falls"] != expected_falls:
        errors.append(f"címke {expected_status}, szimuláció {'falls' if sim['falls'] else 'stable'}")
    elif expected_falls and sim["direction"] != expected_direction:
        errors.append(f"irány: címke {expected_direction}, szimuláció {sim['direction']}")
    notes = []
    if sim["falls"] and abs(sim["motion"]["dy"]) > abs(sim["motion"]["dx"]):
        notes.append("előre vagy hátra dőlt (y irányban), nem oldalra")
    return errors, notes


def record(check, kind, label, sim, errors, notes):
    grade = "hiba" if errors else "jelzés" if notes else "ok"
    return {"check": check, "kind": kind, "label": label, "grade": grade,
            "errors": errors, "notes": notes, "sim": sim}


def check_all(scenes, physics, only):
    """Az összes ellenőrzés (SZ1): tornyok, majd tárgyanként az elforgatott és az eredeti helyzet."""
    records = []
    for p in physics:
        if "scene_id" in p:                                     # A torony
            sid = p["scene_id"]
            if only and sid not in only:
                continue
            sc = scenes[sid]
            sim = simulate_tower(sc["blocks"], p["level"], sc["red_side"])
            label = {"verdict": p["verdict"], "level": p["level"], "direction": p["direction"]}
            records.append(record(sid, "tower", label, sim, *grade_tower(label, sim)))
        else:                                                   # B tárgy
            oid = p["object_id"]
            if only and oid not in only:
                continue
            # elforgatott helyzet: ahogy a B-P kép mutatja (ez a B-P és a B-K címkéje)
            rot = p["rotated"]
            sim = simulate_object(scenes[f"{oid}-P"]["cells"])
            records.append(record(f"{oid}/rotated", "object", rot, sim,
                                  *grade_object(rot["status"], rot["direction"], sim)))
            # eredeti helyzet: B4, mindig meg kell állnia
            org = p["original"]
            sim = simulate_object(p["cells"])
            errors, notes = grade_object("stable", None, sim)
            if org["status"] != "stable":
                errors.append(f"B4: az eredeti helyzet címkéje {org['status']}")
            records.append(record(f"{oid}/original", "object", org, sim, errors, notes))
        print(f"{records[-1]['check']}: {records[-1]['grade']}", flush=True)
    return records


# ------------------------------------------------------------------ önellenőrzés (SZ5)
B = lambda x, w, h: {"x": x, "w": w, "h": h}                   # noqa: E731 – rövid hasábmegadás
SELFTEST = [
    # név, fajta, bemenet, elvárt (falls, irány)
    ("torony áll",            "tower",  ([B(0, 1, 0.4), B(0, 1, 0.4), B(0, 1, 0.4)], 1), (False, None)),
    ("torony jobbra dől",     "tower",  ([B(0, 1, 0.4), B(0.7, 1, 0.4)], 1), (True, "right")),
    ("torony felső része balra", "tower", ([B(0, 1, 0.4), B(0, 1, 0.4), B(-0.75, 1, 0.4)], 2), (True, "left")),
    ("L áll (margin 0,375)",  "object", [(0, 0), (1, 0), (0, 1), (0, 2)], (False, None)),
    # csapda: a befoglaló téglalap közepe (1,5) az alátámasztáson [0, 1] kívül esik, a valódi
    # tömegközéppont (0,833; margin 0,167) belül: ha a Blender rossz pontot venne tömegközéppontnak, ledőlne
    ("zászló áll (csapda)",   "object", [(0, r) for r in range(7)] + [(1, 6), (2, 6)], (False, None)),
    ("L jobbra dől (margin −0,25)", "object", [(0, 0), (0, 1), (1, 1), (2, 1)], (True, "right")),
    ("L balra dől (tükörkép)", "object", [(2, 0), (2, 1), (1, 1), (0, 1)], (True, "left")),
]


def selftest():
    failed = 0
    for name, kind, data, (falls, direction) in SELFTEST:
        if kind == "tower":
            blocks, level = data
            sim = simulate_tower(blocks, level)
            extra = f"maradék elmozdult: {sim['remainder_moved']}"
        else:
            sim = simulate_object(data)
            extra = f"elmozdulás {sim['motion']['dist']}, elfordulás {sim['motion']['angle_deg']}°"
        ok = sim["falls"] == falls and sim["direction"] == direction
        failed += not ok
        print(f"{'OK  ' if ok else 'HIBA'} {name}: elvárt {falls}/{direction}, "
              f"szimuláció {sim['falls']}/{sim['direction']} ({extra})", flush=True)
    print(f"Önellenőrzés: {len(SELFTEST) - failed}/{len(SELFTEST)} rendben")
    if failed:
        raise SystemExit(1)


# ------------------------------------------------------------------ főprogram
def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    if args == ["--selftest"]:
        selftest()
        return
    items, out = Path(args[0]), Path(args[1])
    only = set(args[args.index("--only") + 1:]) if "--only" in args else None
    if out.exists():
        raise RuntimeError(f"{out} már létezik, nem írok felül.")

    read = lambda name: [json.loads(l) for l in (items / name).read_text(encoding="utf-8").splitlines()]  # noqa: E731
    scenes = {s["scene_id"]: s for s in read("scenes.jsonl")}
    physics = read("physics.jsonl")
    records = check_all(scenes, physics, only)

    out.mkdir(parents=True)
    with open(out / "simulation.jsonl", "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    counts = {}
    for r in records:
        counts.setdefault(r["kind"], {}).setdefault(r["grade"], 0)
        counts[r["kind"]][r["grade"]] += 1
    manifest = {
        "items": str(items),
        "scenes_sha256": sha256(items / "scenes.jsonl"),
        "physics_sha256": sha256(items / "physics.jsonl"),
        "only": sorted(only) if only else None,
        "blender": bpy.app.version_string,
        "settings": {"friction": FRICTION, "restitution": RESTITUTION, "density": DENSITY, "damping": DAMPING,
                     "collision_margin": MARGIN, "fps": FPS, "substeps": SUBSTEPS, "iterations": ITERATIONS,
                     "duration_s": DURATION, "moved": MOVED, "block_depth": BLOCK_DEPTH,
                     "side_cube": SIDE_CUBE, "cube": CUBE, "object_shape": "CONVEX_HULL"},
        "counts": counts,
    }
    (out / "sim_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8")
    print(f"Kész: {out} ({len(records)} ellenőrzés) {counts}")


main()
