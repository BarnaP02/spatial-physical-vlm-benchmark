"""PILOT_02 – a jelenetek renderelése Blenderben (Cycles, GPU), 3. változat.

A render.py (SHA-256 eleje 07a54ab9) másolata; az eltérések (hallgató, 2026-11-22):
  - a hasábnak lehet "z" mezője (az alja): akkor azt használjuk (fa-tornyok, l3);
    ha egyiknek sincs, a régi módon egymásra rakjuk; részben z → hiba;
  - a manifest a szkript SHA-256-ját is rögzíti;
  - a main() csak közvetlen futtatáskor indul (a render_after.py importálja);
  - a nap oldaliránya a jelenet "sun_turn_deg" mezőjéből, ha van (G8; különben a SUN konstans);
  - a bábu iránya a jelenet "figure_facing" mezőjéből (G6 csapdakör; "away" = a medence körül 180°-kal elfordítva),
    és egy extra elfordítás a "figure_yaw_extra" mezőből (fok; a háttal ülő bábu lába ne legyen teljesen takarásban);
  - FIGURE_FEET_R[0] 1,2 → 0,9 (a háttal ülő közeli bábu lába is beférjen a képbe; hallgató, 2026-11-22);
  - FIG_SIZE_FAR = 2,0: a túloldali bábu további nagyítása (a talp helye nem változik).
A régi render.py változatlan (a v1/v2 item bank képei azzal készültek).

Futtatás (a pipeline/ mappából):
    blender --background --factory-startup --python-exit-code 1 --python render_v3.py -- \
        <items mappa> <kimeneti mappa> [--only <scene_id> ...]

Bemenet: <items mappa>/scenes.jsonl (csak ezt olvassa: nem számol fizikát, nem ismeri a válaszokat).
Kimenet: <kimeneti mappa>/<scene_id>.png (tower, object_table), illetve panelnél három kis kép:
<scene_id>_original.png, _1.png, _2.png (az összerakás a compose.py dolga, P3), és render_manifest.json.
Ha a kimeneti mappa létezik, leáll (RS1). Ha nincs OptiX GPU, leáll (RS3).
Terv: docs/PILOT_01_impl_plan_v1.md, 2. lépés (2.1–2.5, RS1–RS4; hallgató, 2026-10-24).
A konkrét értékek kiindulók; a próbaképek alapján állítjuk be őket.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# ------------------------------------------------------------------ konstansok (RS4)
SAMPLES = 64                       # R1: render-minták képpontonként
SEED = 0                           # R1: a Cycles zajmintájának seedje
RES_TABLE = (1024, 768)            # R2: toronykép és asztalos B kép
RES_TILE = (512, 512)              # R2: a panel kis képei

COLORS = {                         # R4: kiinduló színek (lineáris RGB), a próbaképek után véglegesítjük
    "neutral_1": (0.70, 0.70, 0.68),   # toronyhasáb, világos
    "neutral_2": (0.40, 0.40, 0.38),   # toronyhasáb, sötét
    "red":       (0.80, 0.03, 0.03),
    "blue":      (0.03, 0.10, 0.80),
    "table":     (0.12, 0.38, 0.06),   # matt fűzöld (hallgató): elkülönül a szürke hasáboktól
    "object":    (0.90, 0.30, 0.03),   # a B tárgy: telített narancs (hallgató), a zöld asztal mellett is elüt
    "figure":    (0.60, 0.45, 0.30),   # sötétebb fa árnyalat (hallgató)
    "jeans":     (0.06, 0.09, 0.20),   # a bábu lába (hallgató); sötét, tompa: ne legyen összetéveszthető a kék kockával
    "eyes":      (0.02, 0.02, 0.02),
}
BACKGROUND = ((0.85, 0.85, 0.85), 0.5)  # R3: környezeti fény színe és erőssége (a háttér is ez)
SUN = {"energy": 2.0, "tilt_deg": 30.0, "turn_deg": 25.0, "angle_deg": 5.0}   # R3: felülről, elölről (−y felől);
# turn_deg: oldalirányú elfordítás a z tengely körül (0 = bal–jobb szimmetrikus; a hallgatónak a 25° tetszett)
ROUGHNESS = {"default": 0.7, "figure": 1.0}   # anyag érdessége: 1,0 = teljesen matt, csillogás nélkül

# A irány (konstans-táblázat, 1a; T1–T4)
BLOCK_DEPTH = 0.6                  # T1
SIDE_CUBE = {"x": 2.5, "size": 0.4}
FIGURE_FEET_R = {0: 0.9, 180: 3.46}   # a bábu talpának távolsága a torony közepétől (takarási szabály)
CAM_A = {"loc": (0.0, -3.46, 4.0), "target": (0.0, 0.4, 0.4), "lens": 26.0}   # a 0°-os bábu is beleférjen
TABLE_SIZE = 60.0                  # T4: a széle ne látszódjon (a B képeken sem)

# a bábu (T2): saját koordinátái, a medence az origóban (z = 0 az asztal), +y felé néz
FIG = {
    "leg_r": 0.045, "hip_x": 0.05, "leg_len": 0.34,           # kinyújtott lábak
    "foot": (0.06, 0.04, 0.09),                               # felfelé álló lábfej a láb végén
    "torso": (0.18, 0.11, 0.30),                              # szélesség, mélység, magasság (z 0,02-től)
    "head_r": 0.11,
    "arm_r": 0.032, "shoulder": (0.115, 0.0, 0.30), "knee_y": 0.20,   # váll → térd (a kéz a térden)
    "eye_r": 0.018, "eye_x": 0.04, "eye_z": 0.02,
}
FIG_SCALE = 1.25                   # a bábu nagyítása (ülve így kb. 0,68 magas)
FIG_SIZE_FAR = 2.0                 # a túloldali (180°) bábu további nagyítása (hallgató, 2026-11-22: „a nagy bábu jól néz ki”)
FIG_REACH = FIG["leg_len"] + FIG["foot"][1]   # a talp ennyivel van a medence előtt (nagyítás előtt)

# B irány (1b; U1–U4)
CUBE = 0.4                         # kockaél
BEVEL = 0.02                       # U2: lekerekített élek, a kockahatárok látszanak
CAM_B = {"loc": (0.0, -6.0, 3.2), "target": (0.0, 0.0, 0.9), "lens": 60.0}   # magasabban: nincs horizont, jobban látszik a teteje
SENSOR_HEIGHT = 27.0               # függőleges illesztés: a függőleges látómező a képaránytól független


# ------------------------------------------------------------------ alap
def setup(resolution):
    """Üres jelenet a közös beállításokkal (R1, R3). Minden kép előtt lefut, így a képek nem hatnak egymásra."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()                                      # a régi anyagok a visszaállítással törlődtek
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    gpus = [d for d in prefs.devices if d.type == "OPTIX"]
    if not gpus:                                            # RS3: nincs CPU-tartalék
        raise RuntimeError("Nincs OptiX GPU; a renderelés leáll.")
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.seed = SEED
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.view_settings.view_transform = "Standard"        # a megadott RGB ne torzuljon (AgX helyett)
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*BACKGROUND[0], 1.0)
    bg.inputs["Strength"].default_value = BACKGROUND[1]
    scene.world = world

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = SUN["energy"]
    sun.data.angle = math.radians(SUN["angle_deg"])
    sun.rotation_euler = (math.radians(SUN["tilt_deg"]), 0.0, math.radians(SUN["turn_deg"]))   # a fény −y felől, felülről jön
    scene.collection.objects.link(sun)
    return scene, gpus[0].name


_materials = {}


def material(color):
    """Matt anyag a COLORS egyik színével (képenként újra létrejön a setup() miatt)."""
    m = _materials.get(color)
    if m is None:
        m = bpy.data.materials.new(color)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*COLORS[color], 1.0)
        bsdf.inputs["Roughness"].default_value = ROUGHNESS.get(color, ROUGHNESS["default"])
        _materials[color] = m
    return m


def finish(obj, name, color, parent=None, smooth=False):
    """Elnevezés, szín, opcionálisan szülő (a bábu részeinél) és sima árnyalás."""
    obj.name = name
    obj.data.materials.append(material(color))
    if smooth:
        bpy.ops.object.shade_smooth()
    if parent is not None:
        obj.parent = parent
    return obj


def box(name, center, size, color, bevel=0.0, parent=None):
    """Téglatest a megadott középponttal és mérettel (szélesség x, mélység y, magasság z).
    A méretet a hálóba égetjük, így a bevel valódi (világ-)méretben értendő."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, scale=size)
    obj = bpy.context.active_object
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return finish(obj, name, color, parent)


def rod(name, p1, p2, radius, color, parent):
    """Henger p1-től p2-ig (a bábu végtagjai)."""
    p1, p2 = Vector(p1), Vector(p2)
    direction = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=direction.length, location=(p1 + p2) / 2,
                                        rotation=direction.to_track_quat("Z", "Y").to_euler())
    return finish(bpy.context.active_object, name, color, parent, smooth=True)


def ball(name, center, radius, color, parent):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=center)
    return finish(bpy.context.active_object, name, color, parent, smooth=True)


def camera(scene, cam):
    """Kamera a loc pontban, a target felé nézve; függőleges szenzorillesztéssel."""
    obj = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    obj.data.lens = cam["lens"]
    obj.data.sensor_fit = "VERTICAL"
    obj.data.sensor_height = SENSOR_HEIGHT
    scene.collection.objects.link(obj)
    obj.location = cam["loc"]
    obj.rotation_euler = (Vector(cam["target"]) - Vector(cam["loc"])).to_track_quat("-Z", "Y").to_euler()
    scene.camera = obj


def table():
    """T4: egyszínű, matt asztallap; a felső síkja z = 0."""
    box("table", (0.0, 0.0, -0.05), (TABLE_SIZE, TABLE_SIZE, 0.1), "table")


# ------------------------------------------------------------------ A irány
def figure(angle_deg, feet_r, facing="toward", yaw_extra=0.0):
    """Az ülő bábu (T2, T3). angle_deg: a helye a torony körül (0° = kamera felőli oldal, 180° = túloldal,
    a pozitív irány felülről nézve az óramutatóval ellentétes); mindig a torony közepe felé néz.
    feet_r: a talp távolsága a torony közepétől (a torony felé néző bábunál).
    facing: "toward" (alap) vagy "away": a bábu ugyanott ül (a medence helye nem változik),
    de 180°-kal elfordul, a lába a toronytól elfelé mutat (hallgató, 2026-11-22: (a)).
    yaw_extra: további elfordítás fokban a medence körül (pozitív = felülről nézve az óramutatóval ellentétes)."""
    f = FIG
    root = bpy.data.objects.new("figure", None)              # üres szülő: ezt fordítjuk és helyezzük el
    bpy.context.scene.collection.objects.link(root)

    leg_z = f["leg_r"]
    for side in (-1, 1):
        hip = (side * f["hip_x"], 0.0, leg_z)
        ankle = (side * f["hip_x"], f["leg_len"], leg_z)
        rod("leg", hip, ankle, f["leg_r"], "jeans", root)
        fw, fd, fh = f["foot"]
        box("foot", (side * f["hip_x"], f["leg_len"] + fd / 2, fh / 2), (fw, fd, fh), "figure", parent=root)
        sx, sy, sz = f["shoulder"]
        knee = (side * f["hip_x"], f["knee_y"], 2 * leg_z)  # a kéz a térden nyugszik
        rod("arm", (side * sx, sy, sz), knee, f["arm_r"], "figure", root)

    tw, td, th = f["torso"]
    box("torso", (0.0, 0.0, 0.02 + th / 2), (tw, td, th), "figure", parent=root)
    head_z = 0.02 + th + f["head_r"]
    ball("head", (0.0, 0.0, head_z), f["head_r"], "figure", root)
    eye_y = math.sqrt(f["head_r"] ** 2 - f["eye_x"] ** 2 - f["eye_z"] ** 2)   # a fej felszínén, elöl
    for side in (-1, 1):
        ball("eye", (side * f["eye_x"], eye_y, head_z + f["eye_z"]), f["eye_r"], "eyes", root)

    theta = math.radians(angle_deg)
    scale = FIG_SCALE * (FIG_SIZE_FAR if feet_r == FIGURE_FEET_R[180] else 1.0)
    r = feet_r + FIG_REACH * scale                           # a medence távolsága (a talp marad feet_r-en)
    root.scale = (scale,) * 3
    root.location = (r * math.sin(theta), -r * math.cos(theta), 0.0)
    turn = math.pi if facing == "away" else 0.0
    root.rotation_euler = (0.0, 0.0, theta + turn + math.radians(yaw_extra))   # toward, 0: a helyi +y a torony felé
    return root


def build_tower(scene, sc):
    """Toronykép: asztal, hasábok alulról egymásra, piros és kék kocka, bábu (1a, T1–T4)."""
    table()
    blocks = sc["blocks"]
    has_z = ["z" in b for b in blocks]
    if any(has_z) and not all(has_z):
        raise ValueError(f"{sc['scene_id']}: csak néhány hasábnak van z mezője")
    z = 0.0
    for i, b in enumerate(blocks):
        bottom = b["z"] if all(has_z) else z          # fa: a tárolt alj; hasábsor: egymásra
        box(f"block{i}", (b["x"], 0.0, bottom + b["h"] / 2), (b["w"], BLOCK_DEPTH, b["h"]), b["color"])
        z += b["h"]
    s = SIDE_CUBE["size"]
    red_x = SIDE_CUBE["x"] if sc["red_side"] == "right" else -SIDE_CUBE["x"]
    box("red_cube", (red_x, 0.0, s / 2), (s, s, s), "red")
    box("blue_cube", (-red_x, 0.0, s / 2), (s, s, s), "blue")
    figure(sc["figure_base"] + sc["figure_offset"], FIGURE_FEET_R[sc["figure_base"]],
           sc.get("figure_facing", "toward"), sc.get("figure_yaw_extra", 0.0))
    if "sun_turn_deg" in sc:                                # G8: jelenetenként sorsolt napirány
        bpy.data.objects["sun"].rotation_euler[2] = math.radians(sc["sun_turn_deg"])
    camera(scene, CAM_A)


# ------------------------------------------------------------------ B irány
def build_object(scene, cells, with_table):
    """B tárgy (U1, U2): a kockák a cells lista szerint, a befoglaló téglalap közepe x = 0-n,
    a legalsó sor az asztalon (z = 0). Panelnél asztal nélkül (U4)."""
    if with_table:
        table()
    width = max(c for c, r in cells) + 1
    for i, (c, r) in enumerate(cells):
        x = (c + 0.5 - width / 2) * CUBE
        center = (x, 0.0, (r + 0.5) * CUBE)
        box(f"cube{i}", center, (CUBE, CUBE, CUBE), "object", bevel=BEVEL)
        # belső mag lekerekítés nélkül: kitölti a négy kocka sarkánál keletkező rést; elöl-hátul
        # BEVEL-lel beljebb van, oldalt egy hajszállal kisebb, hogy ne ütközzön a kocka lapjaival
        box(f"core{i}", center, (CUBE - 0.004, CUBE - 2 * BEVEL, CUBE - 0.004), "object")
    camera(scene, CAM_B)


# ------------------------------------------------------------------ renderelés
def render_to(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def render_scene(sc, out):
    """Egy jelenet képei: tower és object_table → 1 kép; panel → 3 kis kép. Visszaadja a fájlneveket és a GPU nevét."""
    if sc["kind"] == "tower":
        scene, gpu = setup(RES_TABLE)
        build_tower(scene, sc)
        names = [f"{sc['scene_id']}.png"]
        render_to(scene, out / names[0])
    elif sc["kind"] == "object_table":
        scene, gpu = setup(RES_TABLE)
        build_object(scene, sc["cells"], with_table=True)
        names = [f"{sc['scene_id']}.png"]
        render_to(scene, out / names[0])
    elif sc["kind"] == "panel":
        names = []
        for part in ("original", "panel_1", "panel_2"):
            scene, gpu = setup(RES_TILE)
            build_object(scene, sc[part], with_table=False)
            name = f"{sc['scene_id']}_{part.replace('panel_', '')}.png"
            render_to(scene, out / name)
            names.append(name)
    else:
        raise ValueError(f"ismeretlen jelenetfajta: {sc['kind']}")
    return names, gpu


def apply_override(override):
    """Próbához: {"SUN": {"turn_deg": 35}, "COLORS": {"figure": [..]}, "FIG_SCALE": 1.3} alakú felülírás.
    Szótár-konstansnál csak a megadott kulcsok változnak; csak létező konstans és kulcs írható felül."""
    g = globals()
    for name, value in override.items():
        if name not in g or not name.isupper():
            raise KeyError(f"nincs ilyen konstans: {name}")
        if isinstance(g[name], dict):
            unknown = set(value) - set(g[name])
            if unknown:
                raise KeyError(f"{name}: ismeretlen kulcs {sorted(unknown)}")
            g[name].update({k: tuple(v) if isinstance(v, list) else v for k, v in value.items()})
        else:
            g[name] = value


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    items, out = Path(args[0]), Path(args[1])
    override = None
    if "--override" in args:                                # próbához: konstansok felülírása egy JSON-ból
        i = args.index("--override")
        override = json.loads(args[i + 1])
        apply_override(override)
        del args[i:i + 2]
    only = set(args[args.index("--only") + 1:]) if "--only" in args else None
    if out.exists():
        raise RuntimeError(f"{out} már létezik, nem írok felül (RS1).")

    scenes_path = items / "scenes.jsonl"
    scenes = [json.loads(line) for line in scenes_path.read_text(encoding="utf-8").splitlines()]
    if only is not None:
        missing = only - {s["scene_id"] for s in scenes}
        if missing:
            raise RuntimeError(f"nincs ilyen jelenet: {sorted(missing)}")
        scenes = [s for s in scenes if s["scene_id"] in only]

    out.mkdir(parents=True)
    images, gpu = {}, None
    for i, sc in enumerate(scenes, start=1):
        names, gpu = render_scene(sc, out)
        for n in names:
            images[n] = sha256(out / n)
        print(f"[{i}/{len(scenes)}] {sc['scene_id']}", flush=True)

    manifest = {                                            # RS2
        "items": str(items),
        "scenes_sha256": sha256(scenes_path),
        "only": sorted(only) if only is not None else None,
        "override": override,
        "render_script_sha256": sha256(__file__),
        "blender": bpy.app.version_string,
        "gpu": gpu,
        "settings": {
            "samples": SAMPLES, "seed": SEED, "denoiser": "OPENIMAGEDENOISE", "view_transform": "Standard",
            "res_table": RES_TABLE, "res_tile": RES_TILE, "colors": COLORS, "background": BACKGROUND,
            "sun": SUN, "block_depth": BLOCK_DEPTH, "side_cube": SIDE_CUBE, "figure_feet_r": FIGURE_FEET_R,
            "cam_a": CAM_A, "table_size": TABLE_SIZE, "figure": FIG, "cube": CUBE, "bevel": BEVEL,
            "cam_b": CAM_B, "sensor_height": SENSOR_HEIGHT, "roughness": ROUGHNESS, "figure_scale": FIG_SCALE,
            "figure_size_far": FIG_SIZE_FAR,
        },
        "images": images,
    }
    (out / "render_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
    print(f"Kész: {out} ({len(images)} kép)")


if __name__ == "__main__":     # így a render_after.py importálhatja a jelenetépítő függvényeket
    main()
