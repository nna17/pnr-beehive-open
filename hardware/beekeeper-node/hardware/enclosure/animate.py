"""Cinematic animation of the Hive Node 1 enclosure (black ASA) - Blender 5.x, EEVEE on the GPU.

Run:  blender -b -P animate.py -- test              4 test stills
      blender -b -P animate.py -- frames 1 60       PNG frames 1..60 into renders/frames (existing ones are skipped)
      blender -b -P animate.py -- encode            join renders/frames into renders/HiveNode1_cinematic.mp4
Rendering in chunks (render_video.ps1) keeps a long EEVEE run from exhausting the laptop GPU.
Output: 1920x1080, 30 fps, ~26 s
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
REN = os.path.join(HERE, "renders")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = ARGS[0] if ARGS else "frames"
TEST = MODE == "test"
FPS, END = 30, 780
POST_H = 0.026
FRAMES = os.path.join(REN, "frames")
VIDEO = os.path.join(REN, "HiveNode1_cinematic.mp4")


def set_video_output(scene):
    ims = scene.render.image_settings
    if hasattr(ims, "media_type"):
        ims.media_type = "VIDEO"
    ims.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = VIDEO


if MODE == "encode":
    # join the PNG frames with the video sequencer (no scene to build)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    files = sorted(f for f in os.listdir(FRAMES) if f.endswith(".png"))
    se = sc.sequence_editor_create()
    coll = se.strips if hasattr(se, "strips") else se.sequences
    strip = coll.new_image("frames", os.path.join(FRAMES, files[0]), 1, 1)
    for f in files[1:]:
        strip.elements.append(f)
    sc.frame_start, sc.frame_end = 1, len(files)
    sc.render.fps = FPS
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    set_video_output(sc)
    bpy.ops.render.render(animation=True)
    print(f"video written: {VIDEO} ({len(files)} frames)")
    sys.exit(0)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, END
scene.render.fps = FPS
os.makedirs(REN, exist_ok=True)
CAD = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(0.001, 4)


# ---------------- materials ----------------
def mat(name, rgb, rough=0.5, metal=0.0, emit=None, strength=0.0, alpha=1.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Alpha"].default_value = alpha
    p.inputs["Coat Weight"].default_value = coat
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = strength
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED" if alpha < 1 or name.startswith("title") else "DITHERED"
    return m


M = {
    "shell": mat("black ASA", (0.016, 0.016, 0.018), 0.38, coat=0.15),
    "detail": mat("black rubber", (0.03, 0.03, 0.032), 0.65),
    "gasket": mat("silicone", (0.09, 0.09, 0.09), 0.8),
    "cells": mat("18650 wrap", (0.04, 0.22, 0.6), 0.25, coat=0.6),
    "rak": mat("RAK pcb", (0.04, 0.2, 0.5), 0.4),
    "core": mat("RAK core", (0.02, 0.02, 0.02), 0.35),
    "steel": mat("steel", (0.8, 0.8, 0.82), 0.22, metal=1.0),
    "pipe": mat("light pipe", (0.2, 1.0, 0.45), 0.05, emit=(0.15, 1.0, 0.35), strength=0.0),
    "floor": mat("studio floor", (0.012, 0.012, 0.014), 0.22),
}
PARTS = {
    "HiveNode1_enclosure_base": "shell", "HiveNode1_enclosure_lid": "shell",
    "vis_battery_holder": "core", "vis_battery_cells": "cells", "vis_rak19001": "rak", "vis_rak4631": "core",
    "vis_rak_shield": "steel", "vis_glands": "detail", "vis_cables": "detail", "vis_vent": "detail",
    "vis_antenna": "detail", "vis_gasket": "gasket", "vis_light_pipes": "pipe",
}

# ---------------- geometry ----------------
objs = {}
for name, mname in PARTS.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, name + ".stl"))
    o = bpy.context.selected_objects[0]
    o.name = name
    o.data.transform(CAD)                       # bake the CAD frame into the mesh, origin at its centre
    o.data.materials.clear()
    o.data.materials.append(M[mname])
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception:
        pass
    objs[name] = o

before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "build", "carrier.glb"))
carrier = bpy.data.objects.new("carrier", None)
scene.collection.objects.link(carrier)
for o in set(bpy.data.objects) - before:
    if o.parent is None and o is not carrier:
        o.parent = carrier
carrier.matrix_world = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Translation((0, 0, POST_H))

lid, pipes, gasket = objs["HiveNode1_enclosure_lid"], objs["vis_light_pipes"], objs["vis_gasket"]
pipes.parent = lid
pipes.matrix_parent_inverse = lid.matrix_world.inverted()

# studio
bpy.ops.mesh.primitive_plane_add(size=6, location=(0.06, 0.2, -0.2))
bpy.context.object.data.materials.append(M["floor"])
world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.006, 0.007, 0.009, 1)
bg.inputs[1].default_value = 1.0


def light(name, kind, loc, rot, energy, size=0.3, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    scene.collection.objects.link(o)
    return d


key = light("key", "AREA", (-0.4, -0.45, 0.45), (55, 0, -40), 30, 0.45, (1.0, 0.93, 0.85))
rim_l = light("rim left", "AREA", (-0.45, 0.35, 0.25), (-60, 0, -125), 45, 0.25, (0.7, 0.82, 1.0))
rim_r = light("rim right", "AREA", (0.55, 0.3, 0.2), (-65, 0, 120), 40, 0.25, (0.7, 0.82, 1.0))
top = light("top", "AREA", (0.06, -0.05, 0.6), (0, 0, 0), 20, 0.6)
amber = light("amber rim", "AREA", (0.42, 0.32, 0.05), (0, 0, 0), 5, 0.2, (1.0, 0.62, 0.18))   # honey accent
amber_ob = bpy.data.objects["amber rim"]
amber_ob.rotation_euler = (Vector((0.06, -0.03, 0.01)) - amber_ob.location).to_track_quat("-Z", "Y").to_euler()

# ---------------- camera rig ----------------
target = bpy.data.objects.new("cam target", None)
scene.collection.objects.link(target)
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
tr = cam.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
cam_d.lens = 50
cam_d.dof.use_dof = True
cam_d.dof.focus_object = target


def key_at(f, obj, path, value):
    setattr(obj, path, value)
    obj.keyframe_insert(path, frame=f)


def shot(f, cam_loc, tgt, fstop=4.0, lens=50):
    key_at(f, cam, "location", cam_loc)
    key_at(f, target, "location", tgt)
    cam_d.dof.aperture_fstop = fstop
    cam_d.dof.keyframe_insert("aperture_fstop", frame=f)
    cam_d.lens = lens
    cam_d.keyframe_insert("lens", frame=f)


C = (0.06, -0.03, -0.045)          # box centre
B = (0.06, -0.1, -0.042)           # carrier centre when exploded
shot(1, (-0.55, -0.9, 0.02), C, 8, 50)
shot(110, (-0.26, -0.48, 0.12), C, 5, 50)
shot(240, (0.36, -0.36, 0.26), (0.06, -0.03, -0.02), 5, 45)
shot(300, (0.30, -0.50, 0.20), C, 6, 40)
shot(390, (-0.30, -0.58, 0.22), (0.06, -0.08, -0.05), 7, 38)
shot(450, (0.17, -0.34, 0.04), B, 7, 55)
shot(510, (-0.03, -0.32, 0.0), (0.05, -0.105, -0.035), 6, 55)
shot(580, (-0.16, -0.40, 0.07), (0.03, -0.01, -0.04), 8, 42)
shot(690, (0.28, -0.52, 0.16), C, 6, 45)
shot(780, (-0.18, -0.55, 0.10), C, 8, 50)

# ---------------- exploded view ----------------
def keyloc(obj, f, delta=(0, 0, 0), rot=(0, 0, 0)):
    """Key an offset from the part's assembled pose (keeps its own rest rotation, e.g. the upright carrier)."""
    if "rest" not in obj:
        obj["rest"] = list(obj.location)
        obj["rest_rot"] = list(obj.rotation_euler)
    obj.location = Vector(obj["rest"]) + Vector(delta)
    obj.rotation_euler = [r + math.radians(a) for r, a in zip(obj["rest_rot"], rot)]
    obj.keyframe_insert("location", frame=f)
    obj.keyframe_insert("rotation_euler", frame=f)


for f in (1, 250):
    keyloc(lid, f)
    keyloc(gasket, f)
    keyloc(carrier, f)
LID_OPEN = ((0.17, -0.10, 0.02), (0, 0, -40))     # swings out to the right like a door, clear of the camera
keyloc(lid, 330, *LID_OPEN)
keyloc(gasket, 350, (0, -0.10, 0))
keyloc(carrier, 380, (0, -0.075, 0))
for f in (590,):
    keyloc(lid, f, *LID_OPEN)
    keyloc(gasket, f, (0, -0.10, 0))
    keyloc(carrier, f, (0, -0.075, 0))
keyloc(carrier, 630)
keyloc(gasket, 645)
keyloc(lid, 680)

# ---------------- lights coming up + LED blinks ----------------
for d, e in ((key, 30), (rim_l, 45), (rim_r, 40), (top, 20), (amber, 5)):
    d.energy = 0
    d.keyframe_insert("energy", frame=1)
    d.energy = e
    d.keyframe_insert("energy", frame=70)
emit = M["pipe"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for f in range(20, END, 45):
    for df, v in ((0, 0.0), (2, 25.0), (7, 25.0), (10, 0.0)):
        emit.default_value = v
        emit.keyframe_insert("default_value", frame=f + df)

# ---------------- titles (parented to the camera) ----------------
def title(text, size, x, y, f_in, f_out, bold=True):
    cu = bpy.data.curves.new(text, "FONT")
    cu.body = text
    cu.size = size
    try:
        cu.font = bpy.data.fonts.load(r"C:\Windows\Fonts\%s" % ("segoeuib.ttf" if bold else "segoeui.ttf"))
    except Exception:
        pass
    ob = bpy.data.objects.new("title " + text, cu)
    scene.collection.objects.link(ob)
    ob.parent = cam
    ob.location = (x, y, -0.2)
    m = mat("title " + text, (1, 1, 1), emit=(1.0, 0.95, 0.85), strength=2.5, alpha=0.0)
    cu.materials.append(m)
    a = m.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
    for f, v in ((f_in, 0.0), (f_in + 18, 1.0), (f_out - 18, 1.0), (f_out, 0.0)):
        a.default_value = v
        a.keyframe_insert("default_value", frame=f)


title("SMART BEEHIVE MONITOR", 0.0055, -0.066, -0.033, 15, 105, False)
title("HIVE NODE 1", 0.013, -0.066, -0.026, 15, 105)
title("HIVE NODE 1", 0.013, -0.066, 0.022, 700, END + 1)
title("Smart beehive LoRaWAN node  ·  PNR 2023", 0.0045, -0.066, 0.015, 712, END + 1, False)
# keep the titles sharp: no depth of field while they are on screen
for f, on in ((1, False), (106, True), (690, False)):
    cam_d.dof.use_dof = on
    cam_d.dof.keyframe_insert("use_dof", frame=f)

# ---------------- render settings ----------------
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        continue
ee = scene.eevee
ee.taa_render_samples = 32
for attr, val in (("use_raytracing", True), ("use_shadows", True), ("use_gtao", True)):
    if hasattr(ee, attr):
        setattr(ee, attr, val)
if hasattr(scene.render, "use_motion_blur"):
    scene.render.use_motion_blur = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100

if TEST:
    scene.render.image_settings.file_format = "PNG"
    for f in (90, 300, 470, 760):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(REN, f"anim_test_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered test frame", f)
else:
    first, last = (int(ARGS[1]), int(ARGS[2])) if len(ARGS) >= 3 else (1, END)
    os.makedirs(FRAMES, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_overwrite = False            # already-rendered frames are skipped
    scene.render.filepath = os.path.join(FRAMES, "f_####")
    scene.frame_start, scene.frame_end = first, min(last, END)
    bpy.ops.render.render(animation=True)
    print(f"frames {first}-{last} done")
