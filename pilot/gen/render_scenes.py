"""PILOT_01 – renderelő: lerajzolja a scenes.jsonl-ben (make_items.py) megadott jeleneteket.

A lánc 2. lépése:  make_items.py → render_scenes.py → compose_panels.py → run_models.py

Csak rajzol: a helyes válaszokat SOHA nem itt számoljuk, hanem a make_items.py-ban.
A "panel" típusú sorokat kihagyja, azokat a compose_panels.py rakja össze a *_float képekből.

Futtatás (Blenderrel, ablak nélkül):
  blender --background --factory-startup --python render_scenes.py -- ITEMS_DIR [--only ID ...]
Kimenet: ITEMS_DIR/images/<scene_id>.png; a már meglévő képeket kihagyja.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# a "--" utáni argumentumok a mieink (az előttük lévők a Blenderéi)
args = sys.argv[sys.argv.index("--") + 1:]
ITEMS = Path(args[0])
ONLY = set(args[args.index("--only") + 1:]) if "--only" in args else None
IMAGES = ITEMS / "images"
IMAGES.mkdir(exist_ok=True)

CUBE = 0.4               # B: egy kocka élhossza
RES = 512                # képméret (px)
SAMPLES = 32             # Cycles mintaszám (több = kevésbé zajos, de lassabb)


# ---------------------------------------------------------------- segédfüggvények

def reset():
    """Üres jelenetet készít a közös beállításokkal: Cycles motor GPU-n (OptiX, ha nincs,
    akkor CUDA, végső esetben CPU), felbontás, szürke háttérvilágítás és egy napfény.
    Minden kép előtt meghívjuk, így a jelenetek nem hatnak egymásra."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type == dev_type for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == dev_type
                scene.cycles.device = "GPU"
                break
        except TypeError:
            continue
    scene.cycles.samples = SAMPLES
    scene.render.resolution_x = scene.render.resolution_y = RES
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.6
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    scene.collection.objects.link(sun)
    return scene


_mats = {}   # anyag-gyorsítótár: azonos szín → ugyanaz az anyag (képenként ürítjük)


def material(rgb, roughness=0.6):
    """Visszaad egy egyszínű, matt anyagot a megadott RGB-vel (gyorsítótárazva)."""
    key = (tuple(round(c, 3) for c in rgb), roughness)
    if key not in _mats:
        m = bpy.data.materials.new(f"m{len(_mats)}")
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        _mats[key] = m
    return _mats[key]


def finish(obj, rgb, name):
    """Elnevez egy objektumot, és ráteszi a színét."""
    obj.name = name
    obj.data.materials.append(material(rgb))
    return obj


def box(name, loc, size, rgb):
    """Téglatest: loc = középpont (x, y, z), size = méret (szélesség, mélység, magasság)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.scale = size
    return finish(o, rgb, name)


def camera(scene, loc, target, lens=50):
    """Kamera a loc pontban, a target pontra nézve (a nézési irányból számolt forgatással)."""
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lens
    scene.collection.objects.link(cam)
    cam.location = loc
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam


def table(w=4.4, d=4.4):
    """Barna asztallap; a felső síkja z = 0, minden ezen áll."""
    box("table", (0, 0, -0.05), (w, d, 0.1), (0.45, 0.32, 0.2))


def figure(x, y, facing):
    """Kis emberalakú figura az asztalon, primitívekből (láb, törzs, kar, fej, orr, szem).

    facing = +1: +y felé néz (háttal a kamerának, a 0°-os eset),
    facing = -1: a kamera felé néz (szemben, a 180°-os eset).
    Az orr és a szemek a nézési irány felőli oldalra kerülnek, így látszik, merre néz."""
    skin, shirt, trousers, dark = (0.8, 0.6, 0.45), (0.1, 0.45, 0.45), (0.15, 0.15, 0.2), (0.02, 0.02, 0.02)
    for dx in (-0.06, 0.06):                                    # lábak
        bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.36, location=(x + dx, y, 0.18))
        finish(bpy.context.active_object, trousers, "leg")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=0.34, location=(x, y, 0.53))
    finish(bpy.context.active_object, shirt, "torso")
    for dx in (-0.16, 0.16):                                    # karok
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.3, location=(x + dx, y, 0.55))
        finish(bpy.context.active_object, shirt, "arm")
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(x, y, 0.82))
    finish(bpy.context.active_object, skin, "head")
    # arc: az orr (kúp) a nézési irányba mutat, a szemek az arc felőli oldalon
    bpy.ops.mesh.primitive_cone_add(radius1=0.03, depth=0.07, location=(x, y + facing * 0.12, 0.81),
                                    rotation=(-facing * math.pi / 2, 0, 0))
    finish(bpy.context.active_object, skin, "nose")
    for dx in (-0.04, 0.04):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(x + dx, y + facing * 0.1, 0.86))
        finish(bpy.context.active_object, dark, "eye")


# ------------------------------------------------------------------ jelenettípusok

def render_tower(sc):
    """A irány: asztal, a torony hasábjai alulról felfelé egymásra rakva, a különálló
    piros kocka és a figura; a kamera elölről, felülről (kb. 30°) néz."""
    scene = reset()
    table()
    z = 0.0
    for i, b in enumerate(sc["blocks"]):
        box(f"block{i}", (b["x"], 0, z + b["h"] / 2), (b["w"], b["d"], b["h"]), b["rgb"])
        z += b["h"]
    rc = sc["red_cube"]
    box("red_cube", (rc["x"], rc["y"], rc["size"] / 2), (rc["size"],) * 3, rc["rgb"])
    fg = sc["figure"]
    figure(fg["x"], fg["y"], +1 if fg["angle"] == 0 else -1)
    camera(scene, (0, -6.0, 3.6), (0, 0, 0.5), lens=40)
    return scene


def render_poly(sc):
    """B irány: a kockatárgy. on_table = True → az asztalon áll (a legalsó sora z = 0-n),
    különben asztal nélkül lebeg (a panelekhez). A jelölt kocka eltérő színű.
    A kamera majdnem szemből néz, hogy a képsíkbeli forgatás jól látsszon."""
    scene = reset()
    cells = sc["cells"]
    mean_x = sum(c[0] for c in cells) / len(cells)          # vízszintesen középre igazítjuk
    if sc["on_table"]:
        table()
        z0 = 0.0
    else:
        height = max(c[1] for c in cells) + 1
        z0 = 1.0 - height * CUBE / 2                         # függőlegesen z = 1,0 körül
    for i, (cx, cz, marker) in enumerate(cells):
        rgb = sc["marker_rgb"] if marker else sc["main_rgb"]
        # kicsit kisebb, mint CUBE, hogy a kockák határa látsszon
        box(f"cube{i}", ((cx - mean_x) * CUBE, 0, z0 + (cz + 0.5) * CUBE), (CUBE * 0.97,) * 3, rgb)
    camera(scene, (0, -6.5, 1.6), (0, 0, 0.9), lens=45)
    return scene


def main():
    """Végigmegy a scenes.jsonl sorain, és minden még nem létező képet lerenderel."""
    scenes = [json.loads(l) for l in (ITEMS / "scenes.jsonl").open()]
    done = skipped = 0
    for sc in scenes:
        if sc["kind"] == "panel" or (ONLY and sc["scene_id"] not in ONLY):
            continue
        out = IMAGES / f"{sc['scene_id']}.png"
        if out.exists():
            skipped += 1
            continue
        _mats.clear()
        scene = render_tower(sc) if sc["kind"] == "tower" else render_poly(sc)
        scene.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)
        done += 1
    print(f"RENDER_DONE rendered={done} skipped_existing={skipped}")


main()
