"""Blender renders of the Hive Node 1 enclosure.

Run:  blender -b -P render.py -- [preview]
Scene units are metres. The CAD frame (mm, Y up, Z out of the back wall) is mapped to Blender
by a +90 deg rotation about X, so the box stands upright facing -Y.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
REN = os.path.join(HERE, "renders")
PREVIEW = "preview" in sys.argv
POST_H = 0.026

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
os.makedirs(REN, exist_ok=True)

CAD = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(0.001, 4)


def mat(name, rgb, rough=0.5, metal=0.0, alpha=1.0, emit=None, trans=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Alpha"].default_value = alpha
    if trans:
        p.inputs["Transmission Weight"].default_value = trans
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = 6
    if alpha < 1 and hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


M = {
    "shell": mat("ASA white", (0.72, 0.71, 0.67), 0.4),
    "shell_glass": mat("ASA see-through", (0.9, 0.9, 0.88), 0.2, alpha=0.18),
    "black": mat("black plastic", (0.006, 0.006, 0.007), 0.42),
    "rubber": mat("silicone", (0.12, 0.12, 0.12), 0.8),
    "cells": mat("18650 wrap", (0.05, 0.25, 0.65), 0.3),
    "rak": mat("RAK pcb", (0.05, 0.22, 0.55), 0.4),
    "core": mat("RAK core", (0.03, 0.03, 0.03), 0.4),
    "steel": mat("steel", (0.8, 0.8, 0.82), 0.25, metal=1.0),
    "pipe": mat("light pipe", (0.6, 1.0, 0.7), 0.05, emit=(0.2, 1.0, 0.4)),
}

PARTS = {  # stl name -> material
    "HiveNode1_enclosure_base": "shell", "HiveNode1_enclosure_lid": "shell",
    "vis_battery_holder": "black", "vis_battery_cells": "cells", "vis_rak19001": "rak", "vis_rak4631": "core",
    "vis_rak_shield": "steel", "vis_glands": "black", "vis_cables": "black", "vis_vent": "black",
    "vis_antenna": "black", "vis_gasket": "rubber", "vis_light_pipes": "pipe",
}
objs = {}
for name, mname in PARTS.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, name + ".stl"))
    o = bpy.context.selected_objects[0]
    o.name = name
    o.matrix_world = CAD
    o.data.materials.clear()
    o.data.materials.append(M[mname])
    bpy.context.view_layer.objects.active = o
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception:
        pass
    objs[name] = o

# carrier board from KiCad (GLB, metres, user origin = board top-left)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "build", "carrier.glb"))
board = [o for o in bpy.data.objects if o not in before]
root = bpy.data.objects.new("carrier", None)
scene.collection.objects.link(root)
for o in board:
    if o.parent is None:
        o.parent = root
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in board if o.type == "MESH" for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
print("carrier glb bbox", tuple(round(v, 4) for v in lo), tuple(round(v, 4) for v in hi))
# expected: X 0..0.12, Z -0.085..0 (board plane), Y = minus height above the PCB bottom
# GLB comes in flat (CAD X/Y, Z = height above the PCB bottom, metres): stand it up like the CAD parts
root.matrix_world = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Translation((0, 0, POST_H))

# studio: floor, lights, world
bpy.ops.mesh.primitive_plane_add(size=4, location=(0.06, 0, -0.205))
floor = bpy.context.object
floor.data.materials.append(mat("floor", (0.93, 0.93, 0.92), 0.6))
world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.93, 0.95, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.22


def area(name, loc, power, size, rot):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size = power, size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    scene.collection.objects.link(o)


area("key", (-0.35, -0.45, 0.45), 28, 0.5, (55, 0, -35))
area("fill", (0.5, -0.35, 0.15), 9, 0.6, (75, 0, 50))
area("rim", (0.1, 0.45, 0.4), 14, 0.4, (-55, 0, 180))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
cam_d.lens = 50

scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if PREVIEW else 160
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = (960, 640) if PREVIEW else (1800, 1200)
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"


def look(loc, target):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def shift(names, dz_mm):
    """Move parts along the CAD Z axis (out of the back wall = Blender -Y)."""
    for n in names:
        o = objs.get(n) or bpy.data.objects.get(n)
        o.matrix_world = Matrix.Translation((0, -dz_mm / 1000, 0)) @ CAD


def render(name):
    scene.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)


center = (0.06, -0.03, -0.045)
# 1. closed, three-quarter front view
look((-0.22, -0.42, 0.16), center)
render("01_closed")

# 2. lid off and lifted, inside visible
shift(["HiveNode1_enclosure_lid", "vis_light_pipes"], 90)
look((0.02, -0.46, 0.22), (0.06, -0.04, -0.04))
render("02_open")

# 3. exploded: lid, carrier and gasket pulled out; battery + RAK level visible
shift(["HiveNode1_enclosure_lid", "vis_light_pipes"], 160)
shift(["vis_gasket"], 95)
root.location.y -= 0.075
look((-0.3, -0.5, 0.2), (0.06, -0.08, -0.05))
render("03_exploded")

# 4. see-through shell, assembled (fit check view)
shift(["HiveNode1_enclosure_lid", "vis_light_pipes", "vis_gasket"], 0)
root.location.y += 0.075
for n in ("HiveNode1_enclosure_base", "HiveNode1_enclosure_lid"):
    objs[n].data.materials[0] = M["shell_glass"]
look((0.32, -0.38, 0.14), center)
render("04_xray")
