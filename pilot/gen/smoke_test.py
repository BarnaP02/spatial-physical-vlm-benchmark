"""Blender headless smoke test for PILOT_01.

Run: blender --background --factory-startup --python smoke_test.py -- OUT.png
Builds a table + 3 stacked blocks (top one overhanging to the right in camera
view), renders 512x512 with Cycles, and prints the device that was used.
"""
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    return m


def box(name, loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    return o


# table top (x = camera left/right axis, y = depth, z = up)
box("table", (0, 0, -0.05), (3.0, 2.0, 0.1), material("wood", (0.45, 0.32, 0.2)))
box("blue", (0.0, 0, 0.2), (0.6, 0.6, 0.4), material("blue", (0.05, 0.15, 0.7)))
box("green", (0.05, 0, 0.6), (0.5, 0.5, 0.4), material("green", (0.05, 0.5, 0.12)))
box("red", (0.35, 0, 1.0), (0.55, 0.5, 0.4), material("red", (0.75, 0.05, 0.05)))

# camera in front of the table, looking at the stack, ~30 deg down
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -4.2, 2.6)
cam.rotation_euler = (1.05, 0, 0)
scene.camera = cam

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (0.7, 0.2, 0.5)
scene.collection.objects.link(sun)

world = bpy.data.worlds.new("world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
scene.world = world

# Cycles on GPU if available
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
device = "CPU"
for dev_type in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = dev_type
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == dev_type]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == dev_type
            scene.cycles.device = "GPU"
            device = dev_type
            break
    except TypeError:
        continue
scene.cycles.samples = 32
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print(f"SMOKE_OK device={device} out={out}")
