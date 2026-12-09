"""Generate the Hive Node 2 (research node) KiCad schematic (KiCad 10).

Run:  python gen_schematic.py
Output: kicad/HiveNode2.kicad_pro, .kicad_sch, HiveNode2.kicad_sym, sym-lib-table

Modules (RAK, HX711, SHT31...) are drawn as block symbols from a project library;
passives, LEDs and power symbols come from the standard KiCad libraries.
Every pin gets a short wire stub ending in a net label or power symbol.
"""
import json
import math
import os
import re
import uuid

KICAD_SYMBOLS = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kicad")
PROJECT = "HiveNode2"
G = 2.54
NS = uuid.UUID("6f1c2d9e-5b1a-4c3e-9d7a-1a2b3c4d5e6f")

_count = 0


def uid(*parts):
    global _count
    _count += 1
    return str(uuid.uuid5(NS, "/".join(map(str, parts)) + f"#{_count}"))


ROOT_UUID = str(uuid.uuid5(NS, "root"))


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------------------
# Custom block symbols (project library "HiveNode2")
# ---------------------------------------------------------------------------
BLOCKS = {
    "Solar_Panel": ([], ["+", "-"], "Solar panel 5 V 4.5 W"),
    # pin numbers = Adafruit header numbering (from the Adafruit-BQ24074-PCB Eagle board)
    "bq24074_Charger": ([("VBUS", "11"), ("GND", "10"), ("THERM", "9"), ("ISET", "8"), ("~{CE}", "7")],
                        [("LIPO", "2"), ("OUT", "4"), ("GND", "1"), ("GND", "3"), ("~{CHG}", "5"), ("~{PGOOD}", "6")],
                        "Adafruit bq24074 USB/DC/solar Li-ion charger (#4755)"),
    "LiIon_Protection_1S": (["B+", "B-"], ["P+", "P-"], "1S Li-ion protection board"),
    # header JP1 pins 1-6 + VBAT/GND pad pair JP2 (7, 8), from the Adafruit-MAX17048-PCB Eagle board
    "MAX17048_Gauge": ([("VBAT", "7"), ("GND", "8")],
                       [("VIN", "1"), ("GND", "2"), ("SCL", "3"), ("SDA", "4"), ("INT", "5"), ("QSTRT", "6")],
                       "Adafruit MAX17048 LiPo fuel gauge (#5580); battery on its JST, VBAT pad to the charger"),
    "RAK4631_RAK19001": (["VIN_P3", "GND", "3V3", "GND"],
                         ["I2C1_SDA", "I2C1_SCL", "IO1", "IO2", "IO3", "IO4", "IO5", "IO6", "AIN1",
                          "AIN0", "LED1", "LED2", "LORA_RF", "BLE_RF"],
                         "RAK4631 WisBlock core (nRF52840 + SX1262) on RAK19001 dual IO base board"),
    "LIS2DW12_Module": (["VIN", "GND", "SDO", "CS"], ["SCL", "SDA", "INT1", "INT2"], "LIS2DW12 low-power 3-axis accelerometer module"),
    "NAU7802_Module": (["3V3", "GND", "SDA", "SCL", "INT", "AVDD"], ["E+", "E-", "A-", "A+", "SHLD"],
                       "NAU7802 24-bit load-cell ADC module (I2C 0x2A, Qwiic Scale type)"),
    "MCP23017_Module": (["VDD", "GND", "SCL", "SDA", "~{RST}", "A0", "A1", "A2"],
                        ["INTA", "INTB", "GPA0", "GPA1", "GPA2", "GPA3", "GPA4", "GPA5", "GPA6", "GPA7"],
                        "MCP23017 16-bit I2C I/O expander module"),
    "SCD41_Module": (["VDD", "GND", "SCL", "SDA"], [], "Sensirion SCD41 NDIR CO2 sensor module (I2C 0x62)"),
    "BME688_Module": (["VCC", "GND", "SDA", "SCL"], [], "BME688 gas / T / RH / pressure module (I2C 0x76)"),
    "INMP441_Mic": (["VDD", "GND", "L/R"], ["WS", "SCK", "SD"], "INMP441 I2S MEMS microphone module"),
    "IR_BeamPair": (["VCC", "GND"], ["OUT"], "IR break-beam pair: emitter + receiver (open collector)"),
    "DS18B20_Probe": (["VDD", "DQ", "GND"], [], "DS18B20 waterproof probe (red VDD, yellow DQ, black GND)"),
    "Load_Switch": (["VIN", "EN", "GND"], ["VOUT", "GND"], "Low-leakage load switch / P-MOSFET module"),
    "SHT35_Module": (["VCC", "GND", "SDA", "SCL"], [], "Grove SHT35 high-accuracy temperature / humidity (I2C 0x44)"),
    "BH1750_Module": (["VCC", "GND", "SCL", "SDA"], ["ADDR"], "GY-30 BH1750 light sensor module (I2C)"),
    "LoadCell_HalfBridge": (["RED", "WHITE", "BLACK"], [], "50 kg 3-wire half-bridge load cell"),
}
POWER_OUT_PINS = {("RAK4631_RAK19001", "3V3")}

# Parts placed on the carrier PCB (everything else is off-board: in the hive, on the platform, on the mast).
_TB = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-{n}-3.5-H_1x0{n}_P3.50mm_Horizontal"
_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
FOOTPRINTS = {
    "J1": _TB.format(n=2), "J2": _TB.format(n=4), "J3": _TB.format(n=4), "J4": _TB.format(n=4), "J5": _TB.format(n=4),
    "J6": _TB.format(n=4), "J7": _TB.format(n=4), "J8": _TB.format(n=4), "J9": _TB.format(n=4),
    "D1": "Diode_THT:D_DO-41_SOD81_P7.62mm_Horizontal",
    "F1": "Fuse:Fuseholder_Clip-5x20mm_Bel_FC-203-22_Lateral_P17.80x5.00mm_D1.17mm_Horizontal",
    "C1": "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",
    "C2": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "C3": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "R1": _R, "R2": _R, "R3": _R, "R4": _R, "R5": _R,
    "D2": "LED_THT:LED_D3.0mm", "D3": "LED_THT:LED_D3.0mm",
    "U1": "HiveNode2:Module_bq24074", "U3": "HiveNode2:Module_MAX17048",
    "U4": "Connector_PinHeader_2.54mm:PinHeader_2x09_P2.54mm_Vertical",
    "U5": "HiveNode2:Module_LIS2DW12", "U6": "HiveNode2:DS18B20_TO92", "U7": "HiveNode2:Module_LoadSwitch",
    "U8": "HiveNode2:Module_NAU7802", "U12": "HiveNode2:Module_MCP23017",
}


def pin_name(p):
    return p[0] if isinstance(p, tuple) else p


def block_geometry(name):
    """Pins may be "NAME" (numbered in order) or ("NAME", "number") to follow a real module header."""
    left, right, _ = BLOCKS[name]
    longest = max([len(pin_name(p).replace("~{", "").replace("}", "")) for p in left + right] + [1])
    w = 2 * G * max(2, math.ceil((longest * 1.3 + 2) / G))
    if left and right:
        w = 2 * G * max(3, math.ceil((longest * 1.3 * 2 + 4) / (2 * G)))
    n = max(len(left), len(right))
    top = math.floor((n - 1) / 2) * G
    pins = []  # (number, name, x, y, angle, type)
    num = 1
    for side, x, ang in ((left, -w / 2 - G, 0), (right, w / 2 + G, 180)):
        for i, p in enumerate(side):
            pnum = p[1] if isinstance(p, tuple) else str(num)
            pins.append((pnum, pin_name(p), x, top - i * G, ang)); num += 1
    box = (-w / 2, top + G, w / 2, top - (n - 1) * G - G)
    return pins, box


def block_symbol_text(name, prefixed):
    pins, (x1, y1, x2, y2) = block_geometry(name)
    desc = BLOCKS[name][2]
    full = f"{PROJECT}:{name}" if prefixed else name
    out = [f'(symbol {q(full)} (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
           f'  (property "Reference" "U" (at {f(x1)} {f(y1 + 1.27)} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))',
           f'  (property "Value" {q(name)} (at {f(x1)} {f(y2 - 1.27)} 0) (effects (font (size 1.27 1.27)) (justify left top)))',
           '  (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
           '  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
           f'  (property "Description" {q(desc)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
           f'  (symbol {q(name + "_0_1")} (rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
           '(stroke (width 0.254) (type default)) (fill (type background))))',
           f'  (symbol {q(name + "_1_1")}']
    for num, pname, x, y, ang in pins:
        ptype = "power_out" if (name, pname) in POWER_OUT_PINS else "passive"
        out.append(f'    (pin {ptype} line (at {f(x)} {f(y)} {ang}) (length {G}) '
                   f'(name {q(pname)} (effects (font (size 1.27 1.27)))) (number {q(num)} (effects (font (size 1.27 1.27)))))')
    out.append("  )")
    out.append(")")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Standard library symbols
# ---------------------------------------------------------------------------
_lib_cache = {}


def std_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib not in _lib_cache:
        _lib_cache[lib] = open(os.path.join(KICAD_SYMBOLS, lib + ".kicad_sym"), encoding="utf8").read()
    t = _lib_cache[lib]
    i = t.index(f'\n\t(symbol "{name}"')
    j = t.find('\n\t(symbol "', i + 5)
    end = t.rfind(")", 0, j if j > 0 else len(t) - 1)
    text = t[i:j if j > 0 else end].strip()
    text = text.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
    pins = []
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)(?:.|\n)*?\(number "([^"]*)"', text):
        pins.append((m.group(4), float(m.group(1)), float(m.group(2)), int(m.group(3))))
    return text, pins


# ---------------------------------------------------------------------------
# Schematic builder
# ---------------------------------------------------------------------------
class Sheet:
    def __init__(self):
        self.items = []
        self.lib_texts = {}
        self.pwr_n = 0

    def _pins(self, lib_id):
        if lib_id.startswith(PROJECT + ":"):
            name = lib_id.split(":")[1]
            self.lib_texts.setdefault(lib_id, block_symbol_text(name, True))
            pins, _ = block_geometry(name)
            return [(n, x, y, a) for n, _, x, y, a in pins]
        if lib_id not in self.lib_texts:
            self.lib_texts[lib_id] = std_symbol(lib_id)[0]
        return std_symbol(lib_id)[1]

    def symbol(self, lib_id, ref, value, x, y, rot=0, props=None, ref_at=None, val_at=None,
               in_bom=True, dnp=False, hide_value=False, val_centered=False):
        pins = self._pins(lib_id)
        u = uid(ref)
        ra = ref_at or (x + 3.81, y - 1.27)
        va = val_at or (x + 3.81, y + 1.27)
        # field angles are stored relative to the symbol rotation; rot keeps the text horizontal
        val_just = "" if val_centered else " (justify left)"
        on_board = ref.startswith("#") or ref in FOOTPRINTS
        lines = [f'(symbol (lib_id {q(lib_id)}) (at {f(x)} {f(y)} {rot}) (unit 1) (exclude_from_sim no) '
                 f'(in_bom {"yes" if in_bom else "no"}) (on_board {"yes" if on_board else "no"}) '
                 f'(dnp {"yes" if dnp else "no"}) (uuid {q(u)})',
                 f'  (property "Reference" {q(ref)} (at {f(ra[0])} {f(ra[1])} {rot}) (effects (font (size 1.27 1.27)) (justify left)'
                 f'{" (hide yes)" if ref.startswith("#") else ""}))',
                 f'  (property "Value" {q(value)} (at {f(va[0])} {f(va[1])} {rot}) (effects (font (size 1.27 1.27)){val_just}'
                 f'{" (hide yes)" if hide_value else ""}))',
                 f'  (property "Footprint" {q(FOOTPRINTS.get(ref, ""))} (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
                 f'  (property "Datasheet" "" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
                 f'  (property "Description" "" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))']
        for k, v in (props or {}).items():
            lines.append(f'  (property {q(k)} {q(v)} (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        for n, *_ in pins:
            lines.append(f'  (pin {q(n)} (uuid {q(uid(ref, "pin", n))}))')
        lines.append(f'  (instances (project {q(PROJECT)} (path {q("/" + ROOT_UUID)} (reference {q(ref)}) (unit 1))))')
        lines.append(")")
        self.items.append("\n".join(lines))
        # absolute pin ends and outward directions (unrotated symbols only)
        out = {}
        for n, px, py, a in pins:
            d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]
            out[n] = (x + px, y - py, d)
        return out

    def wire(self, x1, y1, x2, y2):
        self.items.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) '
                          f'(uuid {q(uid("w", x1, y1))}))')

    def label(self, name, x, y, d):
        ang, just = {(-1, 0): (180, "right bottom"), (1, 0): (0, "left bottom"),
                     (0, -1): (90, "left bottom"), (0, 1): (270, "right bottom")}[d]
        self.items.append(f'(label {q(name)} (at {f(x)} {f(y)} {ang}) (fields_autoplaced yes) '
                          f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid("l", name, x, y))}))')

    def power(self, kind, x, y, d):
        self.pwr_n += 1
        if kind == "GND":
            rot = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[d]
        else:
            rot = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[d]
        lib = "power:GND" if kind == "GND" else "power:+3V3"
        reach = 5.6 if d[0] else 4.6                    # text sits just beyond the symbol body
        self.symbol(lib, f"#PWR{self.pwr_n:03d}", kind, x, y, rot, in_bom=False, val_centered=True,
                    ref_at=(x, y), val_at=(x + d[0] * reach, y + d[1] * reach))

    def no_connect(self, x, y):
        self.items.append(f'(no_connect (at {f(x)} {f(y)}) (uuid {q(uid("nc", x, y))}))')

    def connect(self, pins, nets):
        """nets: {pin_number: net_name or None}"""
        for n, (x, y, d) in pins.items():
            net = nets.get(n, "__missing__")
            if net == "__missing__":
                raise ValueError(f"pin {n} has no net at {x},{y}")
            if net is None:
                self.no_connect(x, y)
                continue
            ex, ey = x + d[0] * G, y + d[1] * G
            self.wire(x, y, ex, ey)
            if net in ("GND", "+3V3"):
                self.power(net, ex, ey, d)
            else:
                self.label(net, ex, ey, d)

    def part(self, lib_id, ref, value, x, y, nets, **kw):
        x, y = round(x / G) * G, round(y / G) * G   # keep every pin on the connection grid
        pins = self.symbol(lib_id, ref, value, x, y, **kw)
        if isinstance(nets, (list, tuple)):
            nets = {str(i + 1): n for i, n in enumerate(nets)}
        self.connect(pins, nets)
        return pins

    def block(self, name, ref, value, x, y, nets, item=""):
        x, y = round(x / G) * G, round(y / G) * G
        pins, (x1, y1, x2, y2) = block_geometry(name)
        nets = {p[0]: n for p, n in zip(pins, nets)}     # nets are given in drawing order (left, then right)
        return self.part(f"{PROJECT}:{name}", ref, value, x, y, nets,
                         ref_at=(x + x1, y - y1 - 1.27), val_at=(x + x1, y - y2 + 2.0),
                         props={"PNR item": item} if item else None)

    def text(self, s, x, y, size=1.27, bold=False):
        self.items.append(f'(text {q(s)} (exclude_from_sim no) (at {f(x)} {f(y)} 0) '
                          f'(effects (font (size {size} {size}){" (bold yes)" if bold else ""}) (justify left top)) '
                          f'(uuid {q(uid("t", x, y))}))')

    def frame(self, title, x1, y1, x2, y2):
        self.items.append(f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
                          f'(stroke (width 0.2) (type dash)) (fill (type none)) (uuid {q(uid("r", x1, y1))}))')
        self.text(title, x1 + 2, y1 + 2, 2.0, True)

    def write(self, path):
        head = [f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0")',
                f'  (uuid {q(ROOT_UUID)})',
                '  (paper "A2")',
                '  (title_block (title "Hive Node 2 (research) - smart beehive LoRaWAN node")',
                '    (date "2026-11-01") (rev "0.1")',
                '    (company "PNR 2023 - Systeme connecte intelligent pour la surveillance des ruches d\'abeilles")',
                '    (comment 1 "RAK4631 + RAK19001, EU868 LoRaWAN, solar powered")',
                '    (comment 2 "Module-level wiring schematic. Item numbers refer to the PNR purchase list.")',
                '  )',
                '  (lib_symbols']
        body = ["\n".join("    " + l for l in t.splitlines()) for t in self.lib_texts.values()]
        tail = ["  )"] + ["\n".join("  " + l for l in it.splitlines()) for it in self.items] + \
               ['  (sheet_instances (path "/" (page "1")))', ")"]
        with open(path, "w", encoding="utf8", newline="\n") as fh:
            fh.write("\n".join(head + body + tail) + "\n")


# ---------------------------------------------------------------------------
# The circuit
# ---------------------------------------------------------------------------
def build():
    s = Sheet()

    # ---- A. Power (same as Hive Node 1) -------------------------------
    s.frame("A. POWER: solar, charger, battery, fuel gauge", 10, 15, 147, 127)
    s.block("Solar_Panel", "PV1", "Solar 5V 4.5W 165x165", 22, 35, ["SOLAR_P", "GND"], "8")
    s.part("Connector_Generic:Conn_01x02", "J1", "IP68 2-pin (panel)", 60, 35, ["SOLAR_P", "GND"],
           props={"PNR item": "16"})
    s.part("Device:D_Schottky", "D1", "1N5819 (reverse polarity)", 92, 35, {"1": "SOLAR_IN", "2": "SOLAR_P"},
           ref_at=(88, 30), val_at=(84, 40), props={"PNR item": "42"})
    s.part("Device:Fuse", "F1", "1A", 118, 35, {"1": "VSYS_RAW", "2": "VSYS"}, props={"PNR item": "43"})
    s.part("Device:C_Polarized", "C1", "100uF 10V", 135, 35, {"1": "VSYS", "2": "GND"}, props={"PNR item": "28"})
    s.block("bq24074_Charger", "U1", "bq24074 solar charger", 45, 75,
            ["SOLAR_IN", "GND", "BQ_TS", None, None,
             "VBAT", "VSYS_RAW", "GND", "GND", None, None], "17")
    s.block("MAX17048_Gauge", "U3", "MAX17048 fuel gauge", 110, 75,
            ["VBAT", "GND", "+3V3", "GND", "I2C_SCL", "I2C_SDA", None, None], "7")
    s.part("Device:Battery_Cell", "BT1", "Li-ion 1S2P 18650", 22, 108, {"1": "CELL+", "2": "CELL-"},
           props={"PNR item": "22"})
    s.block("LiIon_Protection_1S", "U2", "1S protection", 75, 106, ["CELL+", "CELL-", "VBAT", "GND"], "23")
    s.part("Device:Thermistor_NTC", "TH1", "10k NTC (opt.)", 130, 106, {"1": "BQ_TS", "2": "GND"}, dnp=True)
    s.text("U1 OUT -> F1 -> RAK19001 P3 (3.3-5.5 V input),\nselector switch = non-rechargeable.\n"
           "NEVER feed P1: its abs. max is 4.3 V and\nthe bq24074 OUT reaches 4.4 V in sun.", 62, 116, 1.0)

    # ---- B. MCU, radio, status LEDs ------------------------------------
    s.frame("B. MCU + LoRa + STATUS LEDs", 150, 15, 277, 127)
    s.block("RAK4631_RAK19001", "U4", "RAK4631 + RAK19001", 205, 62,
            ["VSYS", "GND", "+3V3", "GND",
             "I2C_SDA", "I2C_SCL", "ONEWIRE", "SW_EN", "I2S_SCK", "I2S_SD", "I2S_WS", "ACC_INT1", "LID",
             "CNT_INT", "LED_G", "LED_B", "RF_LORA", None], "1, 2")
    s.part("Device:Antenna", "AE1", "868 MHz RP-SMA (via U.FL pigtail)", 258, 34, {"1": "RF_LORA"},
           ref_at=(261, 30), val_at=(242, 26), props={"PNR item": "9, 10"})
    s.part("power:PWR_FLAG", "#FLG01", "PWR_FLAG", 160, 45, {"1": "GND"}, in_bom=False,
           ref_at=(160, 45), val_at=(156, 41))
    for k, (net, color, ref_r, ref_d) in enumerate([("LED_G", "green", "R4", "D2"),
                                                     ("LED_B", "blue", "R5", "D3")]):
        x0 = 165 + k * 38
        s.part("Device:R", ref_r, "1k", x0, 97, {"1": net, "2": net + "_A"}, props={"PNR item": "-"})
        s.part("Device:LED", ref_d, f"LED {color} 3mm", x0 + 16, 107, {"1": "GND", "2": net + "_A"},
               ref_at=(x0 + 13, 101), val_at=(x0 + 10, 111))
    s.text("Status LEDs: blue = joining, green = uplink sent (IO5 is now I2S WS).\n"
           "GNSS (RAK12500, I2C 0x42) plugs into a RAK19001 sensor slot: no carrier wiring.", 153, 117, 1.0)

    # ---- C. Sensors on the carrier -------------------------------------
    s.frame("C. CARRIER: tilt, entrance-counter expander, optional enclosure temperature", 280, 15, 475, 127)
    s.block("LIS2DW12_Module", "U5", "LIS2DW12 (I2C 0x19)", 305, 42,
            ["+3V3", "GND", "+3V3", "+3V3", "I2C_SCL", "I2C_SDA", "ACC_INT1", None], "-")
    s.block("DS18B20_Probe", "U6", "DS18B20 #3 enclosure (optional)", 378, 42, ["+3V3", "ONEWIRE", "GND"], "4")
    s.block("MCP23017_Module", "U12", "MCP23017 (I2C 0x20)", 445, 62,
            ["+3V3", "GND", "I2C_SCL", "I2C_SDA", "+3V3", "GND", "GND", "GND",
             "CNT_INT", None, "BEAM1", "BEAM2", "BEAM3", "BEAM4", "BEAM5", None, None, None], "-")
    s.part("Device:R", "R1", "4.7k", 330, 92, {"1": "+3V3", "2": "ONEWIRE"}, props={"PNR item": "-"})
    s.part("Device:R", "R2", "2.2k DNP", 360, 92, {"1": "+3V3", "2": "I2C_SDA"}, dnp=True)
    s.part("Device:R", "R3", "2.2k DNP", 390, 92, {"1": "+3V3", "2": "I2C_SCL"}, dnp=True)
    s.text("R1: 1-Wire pull-up (required).  R2/R3: fit only if the I2C bus fails on long cables.\n"
           "U12: beam inputs use the MCP23017 internal pull-ups; INTA -> AIN0 wakes the MCU on a beam change.",
           284, 110, 1.0)

    # ---- D. Weighing + switched sensor supply ----------------------------
    s.frame("D. WEIGHING (NAU7802, 4 load cells, cable C) + SWITCHED SENSOR SUPPLY", 10, 132, 200, 250)
    s.block("Load_Switch", "U7", "Load switch", 35, 160, ["+3V3", "SW_EN", "GND", "3V3_SW", "GND"], "24")
    s.part("Device:C", "C2", "10uF", 62, 165, {"1": "3V3_SW", "2": "GND"}, props={"PNR item": "28"})
    s.part("Device:C", "C3", "100nF", 74, 165, {"1": "3V3_SW", "2": "GND"}, props={"PNR item": "28"})
    s.block("NAU7802_Module", "U8", "NAU7802 (I2C 0x2A)", 108, 165,
            ["+3V3", "GND", "I2C_SDA", "I2C_SCL", None, None, "LC_E+", "LC_E-", "LC_A-", "LC_A+", None], "-")
    s.part("Connector_Generic:Conn_01x04", "J4", "Cable C (terminal 3.5mm)", 150, 163,
           ["LC_E+", "LC_E-", "LC_A+", "LC_A-"], props={"PNR item": "13"}, ref_at=(146, 157), val_at=(140, 172))
    cells = [("LC1", "LC_E+", "RING_A", "RING_D"), ("LC2", "LC_A+", "RING_A", "RING_B"),
             ("LC3", "LC_E-", "RING_C", "RING_B"), ("LC4", "LC_A-", "RING_C", "RING_D")]
    for i, (ref, red, white, black) in enumerate(cells):
        s.block("LoadCell_HalfBridge", ref, f"{ref} 50/100 kg", 186, 148 + i * 24, [red, white, black], "5")
    s.text("3V3_SW (U7, enabled by IO2) feeds the CO2, gas and microphone pod\n"
           "and the entrance beams only while they are measured.\n"
           "Ring: diagonal LC1/LC3 reds = E+/E-, LC2/LC4 reds = A+/A-.", 14, 222, 1.0)

    # ---- E. Inside the hive (cable A) -----------------------------------
    s.frame("E. INSIDE THE HIVE (cable A)", 205, 132, 305, 250)
    s.part("Connector_Generic:Conn_01x04", "J2", "Cable A-1 (terminal)", 222, 152,
           ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], props={"PNR item": "13, 38"}, ref_at=(218, 146), val_at=(208, 161))
    s.part("Connector_Generic:Conn_01x04", "J3", "Cable A-2 (terminal)", 222, 192,
           ["ONEWIRE", "LID", "GND", None], props={"PNR item": "13, 38"}, ref_at=(218, 186), val_at=(208, 201))
    s.block("SHT35_Module", "U9", "SHT35 brood (0x44) + PTFE cap", 272, 152,
            ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], "37, 26")
    s.block("DS18B20_Probe", "U10", "DS18B20 #1 brood", 272, 183, ["+3V3", "ONEWIRE", "GND"], "4")
    s.block("DS18B20_Probe", "U13", "DS18B20 #2 upper box", 272, 205, ["+3V3", "ONEWIRE", "GND"], "4")
    s.part("Switch:SW_Push_Open", "SW1", "Micro limit switch NC, pressed by roof", 262, 232, {"1": "LID", "2": "GND"},
           ref_at=(258, 226), val_at=(244, 238), props={"PNR item": "21"})

    # ---- F. Hive-top pod (cable D) -------------------------------------
    s.frame("F. HIVE-TOP POD: CO2, gas, sound (cable D, <= 0.5 m)", 310, 132, 475, 250)
    s.part("Connector_Generic:Conn_01x04", "J6", "Cable D-1 (terminal)", 330, 152,
           ["3V3_SW", "GND", "I2C_SDA", "I2C_SCL"], props={"PNR item": "13"}, ref_at=(326, 146), val_at=(316, 161))
    s.part("Connector_Generic:Conn_01x04", "J7", "Cable D-2 (terminal)", 330, 195,
           ["I2S_SCK", "I2S_WS", "I2S_SD", "GND"], props={"PNR item": "13"}, ref_at=(326, 189), val_at=(316, 204))
    s.block("SCD41_Module", "U14", "SCD41 CO2 (0x62)", 390, 152, ["3V3_SW", "GND", "I2C_SCL", "I2C_SDA"], "36")
    s.block("BME688_Module", "U15", "BME688 gas (0x76)", 450, 152, ["3V3_SW", "GND", "I2C_SDA", "I2C_SCL"], "47")
    s.block("INMP441_Mic", "U16", "INMP441 I2S microphone", 420, 200,
            ["3V3_SW", "GND", "GND", "I2S_WS", "I2S_SCK", "I2S_SD"], "45")
    s.text("Pod under the cover, above the frames. The microphone is read in short bursts;\n"
           "only band energies and features are sent, never raw audio.", 314, 228, 1.0)

    # ---- G. Under the roof (cable B) + notes -----------------------------
    s.frame("G. UNDER THE ROOF: BH1750 (cable B)", 480, 15, 585, 127)
    s.part("Connector_Generic:Conn_01x04", "J5", "Cable B (terminal)", 500, 40,
           ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], props={"PNR item": "13, 20"}, ref_at=(496, 34), val_at=(486, 49))
    s.block("BH1750_Module", "U11", "BH1750 GY-30 (0x23)", 555, 40,
            ["+3V3", "GND", "I2C_SCL", "I2C_SDA", "GND"], "29")
    s.text("I2C1 bus: 0x19 LIS2DW12, 0x20 MCP23017, 0x23 BH1750,\n0x2A NAU7802, 0x36 MAX17048, 0x42 GNSS,\n"
           "0x44 SHT35, 0x62 SCD41, 0x76 BME688 (no conflicts).\n"
           "Pin map: IO1 1-Wire, IO2 switched supply,\nIO3 I2S SCK, IO4 I2S SD, IO5 I2S WS,\n"
           "IO6 LIS2DW12 INT1, AIN1 lid, AIN0 counter INT.\n"
           "Outside T/RH: apiary weather station.", 484, 70, 1.0)

    # ---- H. Entrance counter (cable E) -----------------------------------
    s.frame("H. ENTRANCE COUNTER: 5 IR break-beam pairs (cable E)", 480, 132, 585, 250)
    s.part("Connector_Generic:Conn_01x04", "J8", "Cable E-1 (terminal)", 500, 152,
           ["3V3_SW", "GND", "BEAM1", "BEAM2"], props={"PNR item": "13"}, ref_at=(496, 146), val_at=(486, 161))
    s.part("Connector_Generic:Conn_01x04", "J9", "Cable E-2 (terminal)", 500, 195,
           ["BEAM3", "BEAM4", "BEAM5", "GND"], props={"PNR item": "13"}, ref_at=(496, 189), val_at=(486, 204))
    for i in range(5):
        s.block("IR_BeamPair", f"U{20 + i}", f"Beam {i + 1}", 562, 145 + i * 20, ["3V3_SW", "GND", f"BEAM{i + 1}"], "35")
    return s


def main():
    os.makedirs(OUT, exist_ok=True)
    s = build()
    s.write(os.path.join(OUT, PROJECT + ".kicad_sch"))
    lib = ['(kicad_symbol_lib (version 20231120) (generator "hivenode1_gen") (generator_version "1.0")']
    lib += [block_symbol_text(n, False) for n in BLOCKS]
    lib.append(")")
    with open(os.path.join(OUT, PROJECT + ".kicad_sym"), "w", encoding="utf8", newline="\n") as fh:
        fh.write("\n".join(lib) + "\n")
    with open(os.path.join(OUT, "sym-lib-table"), "w", encoding="utf8", newline="\n") as fh:
        fh.write('(sym_lib_table\n  (version 7)\n  (lib (name "HiveNode2")(type "KiCad")'
                 '(uri "${KIPRJMOD}/HiveNode2.kicad_sym")(options "")(descr "Hive Node 2 module blocks"))\n)\n')
    pro = os.path.join(OUT, PROJECT + ".kicad_pro")
    if not os.path.exists(pro):
        with open(pro, "w", encoding="utf8") as fh:
            json.dump({"meta": {"filename": PROJECT + ".kicad_pro", "version": 1}}, fh, indent=2)
    print("written to", OUT)


if __name__ == "__main__":
    main()
