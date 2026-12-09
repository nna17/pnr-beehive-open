"""Build, autoroute and finish the Hive Node 2 carrier PCB (KiCad 10).

Run with KiCad's Python:
    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen_pcb.py <path-to-freerouting.jar>

Steps: module footprints + 3D bodies -> netlist from the schematic -> placement -> Specctra DSN
-> Freerouting -> import SES -> GND pours -> save kicad/HiveNode2.kicad_pcb
"""
import os
import re
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.join(HERE, "kicad")
sys.path.insert(0, HERE)
from gen_schematic import BLOCKS, block_geometry  # noqa: E402

KICAD = r"C:\Program Files\KiCad\10.0"
CLI = os.path.join(KICAD, "bin", "kicad-cli.exe")
STD_FP = os.path.join(KICAD, "share", "kicad", "footprints")
MY_FP = os.path.join(KDIR, "HiveNode2.pretty")
MM = pcbnew.FromMM
OX, OY = 100.0, 100.0                 # board origin on the page
BW, BH = 160.0, 100.0                 # board size (research node: more modules and terminal blocks)
POWER_NETS = ["GND", "+3V3", "/VSYS", "/VSYS_RAW", "/VBAT", "/SOLAR_IN", "/SOLAR_P", "/3V3_SW"]


# ---------------------------------------------------------------------------
# 1. Module footprints (pin-socket rows) + simple VRML bodies for the 3D view
# ---------------------------------------------------------------------------
def row(first, x0, y0, n, dx, dy, label):
    """n pads numbered from `first`, starting at (x0, y0) and stepping (dx, dy)."""
    return [(str(first + i), x0 + i * dx, y0 + i * dy, label) for i in range(n)]


def col(x0, y0, nums, label):
    return [(str(nm), x0, y0 + i * 2.54, label) for i, nm in enumerate(nums)]


# Footprint origin = header pin 1, KiCad axes (y down), mm.
#   pads:    (number, x, y, silk label side)
#   sockets: (pins, x, y, rotation) female socket 3D model placed at that socket's first pin
#   holes:   module mounting holes -> 2.7 mm NPTH on the carrier for M2.5 standoffs
# bq24074 and MAX17048 come from Adafruit's published Eagle boards (Adafruit-BQ24074-PCB,
# Adafruit-MAX17048-PCB). NAU7802 / LIS2DW12 / MCP23017 / load switch are generic modules: ESTIMATED, measure yours.
MODULES = {
    "Module_bq24074": dict(
        block="bq24074_Charger", verified=True, color=(0.08, 0.08, 0.08),
        pads=row(1, 0, 0, 11, -2.54, 0, "up"), sockets=[(11, 0, 0, 90)],
        body=(-31.75, -30.48, 6.35, 2.54), holes=[(-29.21, 0), (-29.21, -27.94), (3.81, -27.94), (3.81, 0)],
        extras=[(-28.5, -7.62, 7.5, 9.0, 3.3, (0.75, 0.75, 0.78)),      # USB-C
                (-27.7, -19.2, 11.0, 9.0, 6.5, (0.1, 0.1, 0.1)),        # DC jack
                (-12.0, -16.0, 4.0, 4.0, 1.0, (0.05, 0.05, 0.05))]),    # bq24074 IC
    "Module_MAX17048": dict(
        block="MAX17048_Gauge", verified=True, color=(0.08, 0.08, 0.08),
        pads=row(1, 0, 0, 6, 2.54, 0, "up") + row(7, 5.08, -8.89, 2, 2.54, 0, "up"),
        sockets=[(6, 0, 0, -90), (2, 5.08, -8.89, -90)],
        body=(-6.35, -17.78, 19.05, 2.54), holes=[(-3.81, 0), (16.51, 0), (-3.81, -15.24), (16.51, -15.24)],
        extras=[(6.35, -13.5, 2.0, 2.0, 0.9, (0.05, 0.05, 0.05))]),
    "Module_LIS2DW12": dict(
        block="LIS2DW12_Module", verified=False, color=(0.32, 0.12, 0.55),
        pads=col(0, 0, range(1, 9), "right"), sockets=[(8, 0, 0, 0)], body=(-2.5, -1.5, 17.5, 19.3), holes=[]),
    "Module_LoadSwitch": dict(
        block="Load_Switch", verified=False, color=(0.05, 0.28, 0.63),
        pads=col(0, 0, range(1, 6), "right"), sockets=[(5, 0, 0, 0)], body=(-2.5, -1.5, 12.5, 11.7), holes=[]),
    "Module_NAU7802": dict(
        block="NAU7802_Module", verified=False, color=(0.75, 0.1, 0.1),
        pads=col(0, 0, range(1, 7), "right") + col(22.86, 0, range(7, 12), "left"),
        sockets=[(6, 0, 0, 0), (5, 22.86, 0, 0)], body=(-2.5, -2.5, 25.4, 15.2), holes=[]),
    "Module_MCP23017": dict(
        block="MCP23017_Module", verified=False, color=(0.1, 0.35, 0.6),
        pads=col(0, 0, range(1, 9), "right") + col(20.32, 0, range(9, 19), "left"),
        sockets=[(8, 0, 0, 0), (10, 20.32, 0, 0)], body=(-2.5, -2.5, 22.8, 25.4), holes=[]),
}


def vrml_box(cx, cy, zc, sx, sy, sz, rgb, shine=0.2):
    k = 1 / 2.54   # KiCad VRML unit = 0.1 inch
    return (f"Transform {{ translation {cx * k:.4f} {-cy * k:.4f} {zc * k:.4f} children [ Shape {{ "
            f"appearance Appearance {{ material Material {{ diffuseColor {rgb[0]} {rgb[1]} {rgb[2]} shininess {shine} }} }} "
            f"geometry Box {{ size {sx * k:.4f} {sy * k:.4f} {sz * k:.4f} }} }} ] }}\n")


def write_module(name):
    m = MODULES[name]
    x1, y1, x2, y2 = m["body"]
    rgb = m["color"]
    desc = BLOCKS[m["block"]][2]
    names = {num: pname for num, pname, *_ in block_geometry(m["block"])[0]}
    status = ("Dimensions and pin positions from the manufacturer's PCB files." if m["verified"] else
              "ESTIMATED generic module: measure your board and correct before ordering.")
    lines = [f'(footprint "{name}" (version 20240108) (generator "pcbnew") (layer "F.Cu")',
             f'  (descr "{desc} - plugs into female pin sockets. {status}")',
             '  (attr through_hole)',
             f'  (property "Reference" "REF**" (at {x1} {y1 - 1.5} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15)) (justify left)))',
             f'  (property "Value" "{name}" (at {x1} {y2 + 1.5} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15)) (justify left)))',
             f'  (fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))',
             f'  (fp_rect (start {x1 - 0.25} {y1 - 0.25}) (end {x2 + 0.25} {y2 + 0.25}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
             f'  (fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))']
    wrl = ["#VRML V2.0 utf8\n"]
    zb = 11.0                                   # module PCB sits on 8.5 mm sockets + 2.5 mm header plastic
    wrl.append(vrml_box((x1 + x2) / 2, (y1 + y2) / 2, zb + 0.8, x2 - x1, y2 - y1, 1.6, rgb))
    wrl.append(vrml_box((x1 + x2) / 2 + 2, (y1 + y2) / 2, zb + 2.2, (x2 - x1) * 0.28, (y2 - y1) * 0.28, 1.2, (0.05, 0.05, 0.05)))
    for k, (num, x, y, side) in enumerate(m["pads"]):
        shape = "rect" if num == "1" else "circle"
        lines.append(f'  (pad "{num}" thru_hole {shape} (at {x} {y}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
        label = names[num].replace("~{", "/").replace("}", "")
        tx, ty, rot, just = {"up": (x, y - 1.5, 90, "left"), "right": (x + 1.5, y, 0, "left"),
                             "left": (x - 1.5, y, 0, "right")}[side]
        lines.append(f'  (fp_text user "{label}" (at {tx} {ty} {rot}) (layer "F.SilkS") '
                     f'(effects (font (size 0.8 0.8) (thickness 0.12)) (justify {just})))')
    for hx, hy in m["holes"]:
        lines.append(f'  (pad "" np_thru_hole circle (at {hx} {hy}) (size 2.7 2.7) (drill 2.7) (layers "*.Cu" "*.Mask"))')
    for n, sx, sy, rot in m["sockets"]:
        lines.append(f'  (model "${{KICAD10_3DMODEL_DIR}}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x{n:02d}_P2.54mm_Vertical.step" '
                     f'(offset (xyz {sx} {-sy} 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 {rot})))')
        # male header strip under the module PCB, along the socket row
        L = (n - 1) * 2.54
        dx, dy = {0: (0, 1), 90: (-1, 0), -90: (1, 0)}[rot]   # KiCad model rotation: +90 turns the row to -x
        wrl.append(vrml_box(sx + dx * L / 2, sy + dy * L / 2, zb - 1.25,
                            2.5 + abs(dx) * L, 2.5 + abs(dy) * L, 2.5, (0.05, 0.05, 0.05)))
    for ex, ey, sx_, sy_, sz_, col_ in m.get("extras", []):
        wrl.append(vrml_box(ex, ey, zb + 1.6 + sz_ / 2, sx_, sy_, sz_, col_, 0.5))
    lines.append(f'  (model "${{KIPRJMOD}}/3d/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    lines.append(")")
    with open(os.path.join(MY_FP, name + ".kicad_mod"), "w", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(os.path.join(KDIR, "3d", name + ".wrl"), "w", encoding="utf8") as fh:
        fh.writelines(wrl)


def write_footprints():
    os.makedirs(MY_FP, exist_ok=True)
    os.makedirs(os.path.join(KDIR, "3d"), exist_ok=True)
    for name in MODULES:
        write_module(name)
    # DS18B20 TO-92 with pads renumbered to the block symbol (1 VDD, 2 DQ, 3 GND)
    src = open(os.path.join(STD_FP, "Package_TO_SOT_THT.pretty", "TO-92_Inline.kicad_mod"), encoding="utf8").read()
    src = src.replace('(pad "1"', '(pad "@3"').replace('(pad "3"', '(pad "1"').replace('(pad "@3"', '(pad "3"')
    src = src.replace('"TO-92_Inline"', '"DS18B20_TO92"', 1)
    open(os.path.join(MY_FP, "DS18B20_TO92.kicad_mod"), "w", encoding="utf8").write(src)
    with open(os.path.join(KDIR, "fp-lib-table"), "w", encoding="utf8") as fh:
        fh.write('(fp_lib_table\n  (version 7)\n  (lib (name "HiveNode2")(type "KiCad")'
                 '(uri "${KIPRJMOD}/HiveNode2.pretty")(options "")(descr "Hive Node 2 module sockets"))\n)\n')


# ---------------------------------------------------------------------------
# 2. Netlist from the schematic
# ---------------------------------------------------------------------------
def read_netlist():
    sch = os.path.join(KDIR, "HiveNode2.kicad_sch")
    net = os.path.join(KDIR, "HiveNode2.net")
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, sch], check=True)
    t = open(net, encoding="utf8").read()
    comps = {}
    for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)(.*?)\(tstamps\s+"([^"]+)"\)', t, re.S):
        ref, body, ts = m.groups()
        val = re.search(r'\(value "([^"]*)"\)', body).group(1)
        fp = re.search(r'\(footprint "([^"]*)"\)', body)
        if fp and fp.group(1):
            comps[ref] = (fp.group(1), val, ts)
    nets = {}
    heads = list(re.finditer(r'\(net\s+\(code "?\d+"?\)\s+\(name "([^"]*)"\)', t))
    for i, h in enumerate(heads):
        body = t[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(t)]
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', body):
            nets[(r, p)] = h.group(1)
    return comps, nets


# ---------------------------------------------------------------------------
# 3. Placement (board-relative mm, rotation deg)
# ---------------------------------------------------------------------------
PLACE = {
    "U1": (40, 38, 0), "U3": (56, 24, 0), "U4": (80, 8, 0),
    "R4": (88, 8, 0), "D2": (99, 8, 0), "R5": (88, 14, 0), "D3": (99, 14, 0),
    "R1": (106, 8, 0), "R2": (106, 14, 0), "R3": (106, 20, 0),
    "U7": (10, 46, 0), "C2": (26, 47, 0), "C3": (26, 54, 0), "U8": (44, 50, 0), "U5": (84, 42, 0),
    "U12": (122, 34, 0), "U6": (108, 68, 0),
    "D1": (10, 74, 0), "F1": (17, 64, 0), "C1": (48, 74, 0),
    "J1": (12, 92, 0), "J2": (26, 92, 0), "J3": (42, 92, 0), "J4": (58, 92, 0), "J6": (74, 92, 0),
    "J7": (90, 92, 0), "J5": (106, 92, 0), "J8": (122, 92, 0), "J9": (138, 92, 0),
}
LABELS = {"J1": "SOLAR", "J2": "HIVE A-1", "J3": "HIVE A-2", "J4": "LOAD CELLS", "J5": "ROOF LIGHT",
          "J6": "POD D-1", "J7": "POD D-2 I2S", "J8": "ENTRANCE E-1", "J9": "ENTRANCE E-2",
          "U4": "TO RAK19001", "D2": "TX", "D3": "JOIN"}


def vec(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


def load_fp(fpid):
    lib, name = fpid.split(":")
    path = MY_FP if lib == "HiveNode2" else os.path.join(STD_FP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError("footprint not found: " + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def silk_text(board, s, x, y, size=1.0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(vec(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.15))
    t.SetMirrored(layer == pcbnew.B_SilkS)     # back-side text reads correctly from below
    board.Add(t)


def build_board(comps, nets):
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(2)
    netinfo = {}

    def net(name):
        if name not in netinfo:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            netinfo[name] = ni
        return netinfo[name]

    for ref, (fpid, val, ts) in comps.items():
        fp = load_fp(fpid)
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetPath(pcbnew.KIID_PATH("/" + ts))
        x, y, rot = PLACE[ref]
        fp.SetPosition(vec(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        for pad in fp.Pads():
            n = nets.get((ref, pad.GetNumber()))
            if n and not n.startswith("unconnected-"):
                pad.SetNet(net(n))
        # terminal blocks: wire entry must face the board edge (body below the pads)
        if ref.startswith("J"):
            bb = fp.GetBoundingBox(False)
            if (bb.GetCenter().y - fp.GetPosition().y) < 0:
                fp.SetOrientationDegrees(180)
                fp.SetPosition(vec(x + 3.5 * (len(fp.Pads()) - 1), y))
        if ref in LABELS:
            bb = fp.GetBoundingBox(False)
            silk_text(board, LABELS[ref], pcbnew.ToMM(bb.GetCenter().x) - OX,
                      pcbnew.ToMM(bb.GetTop()) - OY - 1.2, 0.9)

    # outline + mounting holes
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(vec(0, 0)); edge.SetEnd(vec(BW, BH))
    edge.SetLayer(pcbnew.Edge_Cuts); edge.SetWidth(MM(0.1))
    board.Add(edge)
    for i, (hx, hy) in enumerate([(4, 4), (BW - 4, 4), (4, BH - 4), (BW - 4, BH - 4)]):
        h = load_fp("MountingHole:MountingHole_3.2mm_M3_Pad")
        h.SetReference(f"H{i + 1}"); h.SetPosition(vec(hx, hy))
        board.Add(h)
        for pad in h.Pads():
            pad.SetNet(net("GND"))
    silk_text(board, "HIVE NODE 2 CARRIER (RESEARCH)  -  PNR 2023  -  rev 0.1", BW / 2, BH / 2 - 2, 2.0, pcbnew.B_SilkS)
    silk_text(board, "Smart beehive LoRaWAN node", BW / 2, BH / 2 + 1.5, 1.5, pcbnew.B_SilkS)
    return board


# ---------------------------------------------------------------------------
# 4. Autoroute with Freerouting
# ---------------------------------------------------------------------------
def patch_dsn(path):
    """Wider tracks for power nets: move them from the default class into a 'power' class."""
    t = open(path, encoding="utf8").read()
    start = t.index("(class kicad_default")
    depth, end = 0, start
    for end in range(start, len(t)):           # find the matching close paren of the class
        depth += {"(": 1, ")": -1}.get(t[end], 0)
        if depth == 0:
            break
    head = t[start + len("(class kicad_default"):t.index("(circuit", start)]
    via = re.search(r'\(use_via "([^"]+)"\)', t[start:end]).group(1)
    names = re.findall(r'"[^"]*"|[^\s()]+', head)
    keep = [n for n in names if n.strip('"') not in POWER_NETS]
    power = [n for n in names if n.strip('"') in POWER_NETS]
    classes = (f'(class kicad_default {" ".join(keep)}\n      (circuit (use_via "{via}"))\n'
               f'      (rule (width 300) (clearance 250))\n    )\n'
               f'    (class power {" ".join(power)}\n      (circuit (use_via "{via}"))\n'
               f'      (rule (width 800) (clearance 300))\n    )')
    t = t[:start] + classes + t[end + 1:]
    open(path, "w", encoding="utf8").write(t)


def main():
    jar = sys.argv[1] if len(sys.argv) > 1 else None   # no jar: place only, leave routing for later
    write_footprints()
    comps, nets = read_netlist()
    board = build_board(comps, nets)
    pcb_path = os.path.join(KDIR, "HiveNode2.kicad_pcb")
    pcbnew.SaveBoard(pcb_path, board)

    dsn = os.path.join(KDIR, "HiveNode2.dsn")
    ses = os.path.join(KDIR, "HiveNode2.ses")
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise RuntimeError("DSN export failed")
    patch_dsn(dsn)
    board = pcbnew.LoadBoard(pcb_path)
    if jar:
        if os.path.exists(ses):
            os.remove(ses)
        subprocess.run(["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", "60", "-dct", "0"], timeout=900)
        if not os.path.exists(ses):
            raise RuntimeError("Freerouting produced no session file")
    if os.path.exists(ses):
        if not pcbnew.ImportSpecctraSES(board, ses):
            raise RuntimeError("SES import failed")
    else:                                   # no Freerouting result: use the built-in grid router
        import time
        from router import Router
        t0 = time.time()
        first = []
        for attempt in range(5):            # rip up everything and retry with the failed nets first
            r = Router(board, OX, OY, BW, BH, POWER_NETS)
            failed = r.route_all(first)
            print(f"attempt {attempt + 1}: failed {failed}")
            if not failed:
                break
            first = failed + [n for n in first if n not in failed]
        r.apply()
        print(f"routed {len(r.tracks)} segments, {len(r.vias)} vias in {time.time() - t0:.0f} s; failed: {failed}")

    # GND pours on both layers
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetMinThickness(MM(0.25))
        z.SetLocalClearance(MM(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        o = z.Outline()
        o.NewOutline()
        for x, y in [(0.5, 0.5), (BW - 0.5, 0.5), (BW - 0.5, BH - 0.5), (0.5, BH - 0.5)]:
            o.Append(MM(OX + x), MM(OY + y))
        board.Add(z)
    solid_header_gnd(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(pcb_path, board)
    print("saved", pcb_path, "tracks:", len(board.GetTracks()))


def solid_header_gnd(board):
    """Crowded GND pads only have room for one thermal spoke: connect them solidly."""
    for ref in ("U4", "U1", "D2"):
        for pad in board.FindFootprintByReference(ref).Pads():
            if pad.GetNetname() == "GND":
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


if __name__ == "__main__":
    main()
