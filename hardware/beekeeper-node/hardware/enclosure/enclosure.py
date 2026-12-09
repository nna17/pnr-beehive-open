"""Hive Node 1 enclosure - parametric FreeCAD model.

Run:  "%LOCALAPPDATA%\\Programs\\FreeCAD 1.1\\bin\\freecadcmd.exe" enclosure.py
Writes STEP + STL for the printable parts (base, lid) and for the visual parts used in renders,
and checks the carrier board (KiCad STEP export) for collisions with the enclosure.

Frame (mm): X right, Y up (the box hangs vertically, cable glands at the bottom),
Z out of the back wall. The carrier PCB occupies X 0..120, Y -85..0 (KiCad user origin 100,100).
"""
import json
import math
import os

import FreeCAD as App
import MeshPart
import Part
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
OUT = os.path.join(HERE, "output")
FONT = r"C:\Windows\Fonts\arialbd.ttf"

# ---------------- parameters ----------------
BW, BH = 120.0, 85.0          # carrier PCB
CLR = 2.0                     # PCB-to-wall clearance
BOT = 10.0                    # extra room under the terminal blocks for gland lock-nuts
WALL, FLOOR, LID_T = 5.0, 3.0, 4.0
DEPTH = 52.0                  # floor top -> rim
POST_H = 26.0                 # carrier sits on posts above the battery + RAK level
R_IN, R_OUT = 2.0, 7.0
GROOVE_OFF, GROOVE_W, GROOVE_D = 2.5, 2.2, 1.6     # for 2 mm silicone cord
INSERT_D, INSERT_L = 4.0, 8.0                      # M3 heat-set inserts
BOSS_R = 5.5

IX0, IX1, IY0, IY1 = -CLR, BW + CLR, -BH - CLR - BOT, CLR
OX0, OX1, OY0, OY1 = IX0 - WALL, IX1 + WALL, IY0 - WALL, IY1 + WALL
SCREWS = [(OX0 - 1, OY1 + 1), (OX1 + 1, OY1 + 1), (OX0 - 1, OY0 - 1), (OX1 + 1, OY0 - 1),
          ((OX0 + OX1) / 2, OY1 + 4), ((OX0 + OX1) / 2, OY0 - 4)]
PCB_HOLES = [(4, -4), (BW - 4, -4), (4, -BH + 4), (BW - 4, -BH + 4)]

BATT = dict(x0=8.5, y0=-82.0, w=41.0, l=77.0, h=21.0)          # 2 x 18650 holder (1S2P, 5000-7000 mAh)
RAK = dict(x0=53.0, y0=-71.0, w=67.0, l=60.0, t=1.6, z=3.0)   # RAK19001 60 x 67 mm in slide rails
GLANDS_X = [15.0, 42.0, 70.0, 98.0]                            # PG7: solar, cable A, cable B, cable C
GLAND_Z, GLAND_D = 36.0, 12.7
VENT = dict(y=-60.0, z=13.0, d=12.5)                           # M12 pressure-compensation vent, right wall
ANT = dict(x=100.0, z=36.0, d=6.6)                             # RP-SMA bulkhead, top wall
LEDS = [(98.27, -8.0, "TX"), (98.27, -14.0, "JOIN"), (98.27, -20.0, "ERR")]


# ---------------- helpers ----------------
def rrect(x0, y0, x1, y1, r, z=0.0):
    pts = [V(x0 + r, y0 + r, z), V(x1 - r, y0 + r, z), V(x1 - r, y1 - r, z), V(x0 + r, y1 - r, z)]
    f = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return f.makeOffset2D(r, 0) if r > 0 else f


def prism(face, h):
    return face.extrude(V(0, 0, h))


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(r, h, p, d=V(0, 0, 1)):
    return Part.makeCylinder(r, h, p, d)


def ring(off_in, off_out, z, h):
    outer = rrect(IX0 - off_out, IY0 - off_out, IX1 + off_out, IY1 + off_out, R_IN + off_out, z)
    inner = rrect(IX0 - off_in, IY0 - off_in, IX1 + off_in, IY1 + off_in, R_IN + off_in, z)
    return prism(outer, h).cut(prism(inner, h))


def hexagon(r, cx, cy, z, h, rot=0.0):
    pts = [V(cx + r * math.cos(rot + k * math.pi / 3), cy + r * math.sin(rot + k * math.pi / 3), z) for k in range(6)]
    return prism(Part.Face(Part.makePolygon(pts + [pts[0]])), h)


def text_solid(s, size, x, y, z, h):
    try:
        chars = Part.makeWireString(s, FONT, size, 0)
    except Exception as e:                           # font problems should not stop the build
        print("text skipped:", e)
        return None
    faces = []
    for wires in chars:
        if wires:
            faces.append(Part.makeFace(wires, "Part::FaceMakerBullseye"))
    if not faces:
        return None
    t = Part.Compound(faces).extrude(V(0, 0, h))
    t.translate(V(x, y, z))
    return t


# ---------------- base ----------------
def make_base():
    body = prism(rrect(OX0, OY0, OX1, OY1, R_OUT, -FLOOR), FLOOR + DEPTH)
    for sx, sy in SCREWS:
        body = body.fuse(cyl(BOSS_R, FLOOR + DEPTH, V(sx, sy, -FLOOR)))
    # mounting flanges on the back plane, top and bottom, with slots for M5 screws / U-bolts
    for y0, y1 in ((OY1 - 6, OY1 + 20), (OY0 - 20, OY0 + 6)):
        body = body.fuse(prism(rrect(OX0 + 8, y0, OX1 - 8, y1, 4, -FLOOR), 5))
    body = body.removeSplitter()
    body = body.cut(prism(rrect(IX0, IY0, IX1, IY1, R_IN, 0), DEPTH + 1))
    for y in (OY1 + 12, OY0 - 12):
        for x in (OX0 + 22, OX1 - 22):
            slot = prism(rrect(x - 3, y - 6, x + 3, y + 6, 2.99, -FLOOR - 1), 10)
            body = body.cut(slot)
    # gasket groove + lid screw inserts
    body = body.cut(ring(GROOVE_OFF - GROOVE_W / 2, GROOVE_OFF + GROOVE_W / 2, DEPTH - GROOVE_D, GROOVE_D + 1))
    for sx, sy in SCREWS:
        body = body.cut(cyl(INSERT_D / 2, INSERT_L + 1, V(sx, sy, DEPTH - INSERT_L)))
    # carrier posts with M3 inserts
    for x, y in PCB_HOLES:
        post = cyl(3.6, POST_H, V(x, y, 0)).fuse(cyl(4.2, 2.0, V(x, y, 0)))
        body = body.fuse(post).cut(cyl(INSERT_D / 2, 7.5, V(x, y, POST_H - 7)))
    # battery cradle: side rails with strap windows + end stops
    b = BATT
    for x0 in (b["x0"] - 2.2, b["x0"] + b["w"] + 0.2):
        rail = box(x0, b["y0"] + 10, 0, x0 + 2.0, b["y0"] + b["l"] - 10, 12)
        rail = rail.cut(box(x0 - 1, b["y0"] + 27, 2, x0 + 3, b["y0"] + 50, 6))   # 20 mm hook-and-loop strap
        body = body.fuse(rail)
    for y0 in (b["y0"] - 2.2, b["y0"] + b["l"] + 0.2):
        body = body.fuse(box(b["x0"] + 10, y0, 0, b["x0"] + b["w"] - 10, y0 + 2.0, 8))
    # RAK19001 slide rails (groove holds the 60 mm board edges)
    r = RAK
    ylo, yhi = r["y0"], r["y0"] + r["l"]
    # (rail Y span, groove Y span): the board edge sits 1 mm deep in each groove; open toward -X, stop at +X
    for (ra, rb), (ga, gb) in (((ylo - 4, ylo + 1), (ylo - 0.2, ylo + 1)), ((yhi - 1, yhi + 4), (yhi - 1, yhi + 0.2))):
        rail = box(r["x0"], ra, 0, IX1, rb, r["z"] + r["t"] + 2.5)
        groove = box(r["x0"] - 1, ga, r["z"] - 0.1, IX1 - 2, gb, r["z"] + r["t"] + 0.2)
        body = body.fuse(rail.cut(groove))
    # openings: glands (bottom wall), vent (right wall), antenna (top wall)
    for x in GLANDS_X:
        body = body.cut(cyl(GLAND_D / 2, WALL + 2, V(x, IY0 + 1, GLAND_Z), V(0, -1, 0)))
    body = body.cut(cyl(VENT["d"] / 2, WALL + 2, V(IX1 - 1, VENT["y"], VENT["z"]), V(1, 0, 0)))
    body = body.cut(cyl(ANT["d"] / 2, WALL + 2, V(ANT["x"], IY1 - 1, ANT["z"]), V(0, 1, 0)))
    # embossed "UP" arrow on the top wall + drip lip over the glands
    arrow = Part.Face(Part.makePolygon([V(55, OY1, 30), V(65, OY1, 30), V(60, OY1, 40), V(55, OY1, 30)]))
    body = body.fuse(arrow.extrude(V(0, 0.8, 0)))
    body = body.fuse(box(OX0 + 4, OY0 - 6, DEPTH - 6, OX1 - 4, OY0, DEPTH - 2))
    return body.removeSplitter()


# ---------------- lid ----------------
def make_lid():
    z0 = DEPTH
    lid = prism(rrect(OX0, OY0, OX1, OY1, R_OUT, z0), LID_T)
    for sx, sy in SCREWS:
        lid = lid.fuse(cyl(BOSS_R, LID_T, V(sx, sy, z0)))
    lid = lid.removeSplitter()
    # compression tongue for the silicone cord
    lid = lid.fuse(ring(GROOVE_OFF - 0.7, GROOVE_OFF + 0.7, z0 - 1.0, 1.0))
    for sx, sy in SCREWS:
        lid = lid.cut(cyl(1.7, LID_T + 2, V(sx, sy, z0 - 1)))
        lid = lid.cut(cyl(3.2, 2.6, V(sx, sy, z0 + LID_T - 2.6)))
    # light-pipe holes over the status LEDs (3 mm acrylic rods)
    top = z0 + LID_T
    for x, y, _ in LEDS:
        lid = lid.cut(cyl(1.65, LID_T + 2, V(x, y, z0 - 1)))
    # engraved branding (0.6 mm deep)
    engr = [hexagon(13, 20, -36, top - 0.6, 1, math.pi / 6).cut(hexagon(10.5, 20, -36, top - 0.7, 1.2, math.pi / 6)),
            hexagon(6.5, 20, -36, top - 0.6, 1, math.pi / 6)]
    for s, size, x, y in (("HIVE NODE 1", 9.0, 38, -40), ("SMART BEEHIVE MONITOR", 4.2, 38, -50),
                          ("PNR 2023", 4.2, 38, -57), ("TX", 2.4, 101.5, -9), ("JOIN", 2.4, 101.5, -15),
                          ("ERR", 2.4, 101.5, -21)):
        t = text_solid(s, size, x, y, top - 0.6, 1)
        if t:
            engr.append(t)
    for e in engr:
        lid = lid.cut(e)
    return lid


# ---------------- visual-only parts ----------------
def make_visuals():
    v = {}
    b = BATT
    holder = box(b["x0"], b["y0"], 0, b["x0"] + b["w"], b["y0"] + b["l"], 11)
    holder = holder.cut(box(b["x0"] + 1.5, b["y0"] + 1.5, 1.5, b["x0"] + b["w"] - 1.5, b["y0"] + b["l"] - 1.5, 12))
    v["battery_holder"] = holder
    cells = [cyl(9.3, 65, V(b["x0"] + 10.5 + i * 20, b["y0"] + 6, 10.3), V(0, 1, 0)) for i in range(2)]
    v["battery_cells"] = cells[0].fuse(cells[1])
    r = RAK
    rak = box(r["x0"] + 0.3, r["y0"] + 0.2, r["z"], r["x0"] + r["w"] - 0.3, r["y0"] + r["l"] - 0.2, r["z"] + r["t"])
    v["rak19001"] = rak
    v["rak4631"] = box(r["x0"] + 10, r["y0"] + 18, r["z"] + r["t"], r["x0"] + 30, r["y0"] + 48, r["z"] + r["t"] + 3.5)
    v["rak_shield"] = box(r["x0"] + 12, r["y0"] + 22, r["z"] + r["t"] + 3.5, r["x0"] + 28, r["y0"] + 40, r["z"] + r["t"] + 5.5)
    glands = []
    for x in GLANDS_X:
        y = OY0
        dome = cyl(6.0, 14, V(x, y, GLAND_Z), V(0, -1, 0)).fuse(Part.makeCone(6.0, 4.0, 6, V(x, y - 14, GLAND_Z), V(0, -1, 0)))
        nut = hexagon(9.5, 0, 0, 0, 4)
        nut.rotate(V(0, 0, 0), V(1, 0, 0), 90)
        nut.translate(V(x, y, GLAND_Z))
        inner = hexagon(9.5, 0, 0, 0, 4)
        inner.rotate(V(0, 0, 0), V(1, 0, 0), -90)
        inner.translate(V(x, IY0, GLAND_Z))
        glands += [dome, nut, inner]
    v["glands"] = Part.Compound(glands)
    cables = []
    for x in GLANDS_X:
        pts = [V(x, OY0 - 18, GLAND_Z), V(x, OY0 - 60, GLAND_Z - 10), V(x + (x - 60) * 0.4, OY0 - 120, GLAND_Z - 25)]
        path = Part.BSplineCurve()
        path.interpolate(pts)
        w = Part.Wire(Part.Edge(path))
        circ = Part.Wire(Part.makeCircle(3.2, pts[0], V(0, -1, 0)))
        cables.append(w.makePipeShell([circ], True, True))
    v["cables"] = Part.Compound(cables)
    vent = cyl(7.5, 6, V(OX1, VENT["y"], VENT["z"]), V(1, 0, 0)).fuse(cyl(5.5, 9, V(OX1, VENT["y"], VENT["z"]), V(1, 0, 0)))
    v["vent"] = vent
    ant = cyl(4.2, 8, V(ANT["x"], OY1, ANT["z"]), V(0, 1, 0))
    ant = ant.fuse(cyl(5.0, 14, V(ANT["x"], OY1 + 8, ANT["z"]), V(0, 1, 0)))
    ant = ant.fuse(cyl(6.0, 180, V(ANT["x"], OY1 + 22, ANT["z"]), V(0, 1, 0)))
    ant = ant.fuse(Part.makeSphere(6.0, V(ANT["x"], OY1 + 202, ANT["z"])))
    v["antenna"] = ant
    v["gasket"] = ring(GROOVE_OFF - 1.0, GROOVE_OFF + 1.0, DEPTH - GROOVE_D, 2.0)
    v["light_pipes"] = Part.Compound([cyl(1.5, DEPTH + LID_T - (POST_H + 1.6 + 5.3) + 0.5,
                                          V(x, y, POST_H + 1.6 + 5.3)) for x, y, _ in LEDS])
    return v


# ---------------- carrier + fit check ----------------
def load_carrier():
    pcb = Part.read(os.path.join(BUILD, "carrier.step"))
    pcb.translate(V(0, 0, POST_H))
    mods = []
    for m in json.load(open(os.path.join(BUILD, "modules.json"))):
        mods.append(box(m["x1"], -m["y2"], POST_H + m["z1"], m["x2"], -m["y1"], POST_H + m["z2"]))
    return pcb, Part.Compound(mods)


def export(shape, name, step=True):
    os.makedirs(OUT, exist_ok=True)
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False)
    mesh.write(os.path.join(OUT, name + ".stl"))
    if step:
        shape.exportStep(os.path.join(OUT, name + ".step"))


def main():
    base = make_base()
    lid = make_lid()
    print(f"base valid={base.isValid()} volume={base.Volume / 1000:.1f} cm3  bbox={base.BoundBox}")
    print(f"lid  valid={lid.isValid()} volume={lid.Volume / 1000:.1f} cm3  bbox={lid.BoundBox}")
    export(base, "HiveNode1_enclosure_base")
    export(lid, "HiveNode1_enclosure_lid")
    vis = make_visuals()
    for k, s in vis.items():
        export(s, "vis_" + k, step=False)
    pcb, mods = load_carrier()
    print("carrier bbox:", pcb.BoundBox)
    print("module boxes top Z:", mods.BoundBox.ZMax, " lid underside Z:", DEPTH - 1.0)
    export(mods, "vis_module_boxes", step=False)
    # collision check: carrier, modules, battery, RAK vs printed parts
    things = {"carrier PCB + parts": pcb, "plug-in modules": mods, "battery": vis["battery_holder"].fuse(vis["battery_cells"]),
              "RAK19001": vis["rak19001"].fuse(vis["rak4631"]).fuse(vis["rak_shield"])}
    for pn, part in (("base", base), ("lid", lid)):
        for tn, t in things.items():
            vol = 0.0
            for solid in (t.Solids or [t]):
                try:
                    vol += solid.common(part).Volume
                except Exception:
                    pass
            print(f"  overlap {tn:22s} x {pn}: {vol:.3f} mm3")
    # minimum gaps that matter
    print("battery top -> carrier underside gap:", POST_H - BATT["h"], "mm")
    print("tallest carrier part -> lid underside gap:", round(DEPTH - 1.0 - max(pcb.BoundBox.ZMax, mods.BoundBox.ZMax), 2), "mm")
    asm = Part.Compound([base, lid] + [pcb, mods] + list(vis.values()))
    asm.exportStep(os.path.join(OUT, "HiveNode1_enclosure_assembly.step"))
    ob = OX1 - OX0, OY1 - OY0, FLOOR + DEPTH + LID_T
    print(f"outer body {ob[0]:.0f} x {ob[1]:.0f} x {ob[2]:.0f} mm (without screw bosses / flanges)")


main()
