"""Generate the Weather Station (research node) KiCad schematic (KiCad 10).

Run:  python gen_schematic.py
Output: kicad/WeatherStation.kicad_pro, .kicad_sch, WeatherStation.kicad_sym, sym-lib-table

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
PROJECT = "WeatherStation"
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
# Custom block symbols (project library "WeatherStation")
# ---------------------------------------------------------------------------
BLOCKS = {
    "Solar_Panel": ([], ["+", "-"], "Solar panel 5 V 4.5 W"),
    # pin numbers = Adafruit header numbering (from the Adafruit-BQ24074-PCB Eagle board)
    "bq24074_Charger": ([("VBUS", "11"), ("GND", "10"), ("THERM", "9"), ("ISET", "8"), ("~{CE}", "7")],
                        [("LIPO", "2"), ("OUT", "4"), ("GND", "1"), ("GND", "3"), ("~{CHG}", "5"), ("~{PGOOD}", "6")],
                        "Adafruit bq24074 USB/DC/solar Li-ion charger (#4755)"),
    "LiIon_Protection_1S": (["B+", "B-"], ["P+", "P-"], "1S Li-ion protection board"),
    "MAX17048_Gauge": ([("VBAT", "7"), ("GND", "8")],
                       [("VIN", "1"), ("GND", "2"), ("SCL", "3"), ("SDA", "4"), ("INT", "5"), ("QSTRT", "6")],
                       "Adafruit MAX17048 LiPo fuel gauge (#5580); battery on its JST, VBAT pad to the charger"),
    "RAK4631_RAK19001": (["VIN_P3", "GND", "3V3", "GND"],
                         ["I2C1_SDA", "I2C1_SCL", "IO1", "IO2", "IO3", "IO4", "IO5", "IO6", "AIN0", "AIN1",
                          "RXD1", "TXD1", "RXD0", "TXD0", "LED1", "LED2", "LORA_RF", "BLE_RF"],
                         "RAK4631 WisBlock core (nRF52840 + SX1262) on RAK19001 dual IO base board"),
    "DS18B20_Probe": (["VDD", "DQ", "GND"], [], "DS18B20 waterproof probe (red VDD, yellow DQ, black GND)"),
    "Load_Switch": (["VIN", "EN", "GND"], ["VOUT", "GND"], "Low-leakage load switch / P-MOSFET module"),
    "Boost_5V": (["VIN", "GND", "EN"], ["VOUT", "GND"], "5 V buck-boost converter module"),
    "SHT35_Module": (["VCC", "GND", "SDA", "SCL"], [], "Grove SHT35 high-accuracy temperature / humidity (I2C 0x44)"),
    "BME688_Module": (["VCC", "GND", "SDA", "SCL"], [], "BME688 gas / T / RH / pressure module (I2C 0x76)"),
    "BMP390_Module": (["VCC", "GND", "SCL", "SDA", "CSB", "SDO"], [], "BMP390 barometric pressure module (I2C 0x77)"),
    "VEML7700_Module": (["VIN", "GND", "SCL", "SDA"], [], "VEML7700 ambient light sensor module (I2C 0x10)"),
    "RG15_RainGauge": (["V+", "GND", "TX", "RX"], ["OUT"],
                       "Hydreon RG-15 optical rain gauge: 5-35 V, 3.3 V serial, open-collector tipping output"),
    "Anemometer": (["A", "B"], [], "Cup anemometer, reed switch (pulses per turn)"),
    "WindVane": (["A", "B"], [], "Wind vane, resistor network (direction -> resistance)"),
    "PMS5003": (["VCC", "GND", "SET", "~{RST}"], ["TXD", "RXD"], "Plantower PMS5003 particulate sensor (5 V, 3.3 V UART)"),
    "SoilMoisture": (["VCC", "GND"], ["AOUT"], "Capacitive soil-moisture probe (analog)"),
    "LeafWetness": (["VCC", "GND"], ["AOUT"], "Leaf-wetness sensor (analog)"),
}
POWER_OUT_PINS = {("RAK4631_RAK19001", "3V3")}

# Parts placed on the carrier PCB (everything else is off-board: in the hive, on the platform, on the mast).
_TB = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-{n}-3.5-H_1x0{n}_P3.50mm_Horizontal"
_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
FOOTPRINTS = {
    "J1": _TB.format(n=2), "J2": _TB.format(n=4), "J3": _TB.format(n=4), "J4": _TB.format(n=4), "J5": _TB.format(n=4),
    "J6": _TB.format(n=4), "J7": _TB.format(n=4), "J8": _TB.format(n=4),
    "D1": "Diode_THT:D_DO-41_SOD81_P7.62mm_Horizontal",
    "F1": "Fuse:Fuseholder_Clip-5x20mm_Bel_FC-203-22_Lateral_P17.80x5.00mm_D1.17mm_Horizontal",
    "C1": "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "C5": "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",
    "C2": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "C3": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "C4": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "R1": _R, "R2": _R, "R3": _R, "R4": _R, "R5": _R, "R6": _R, "R7": _R, "R8": _R,
    "D2": "LED_THT:LED_D3.0mm", "D3": "LED_THT:LED_D3.0mm",
    "U1": "WeatherStation:Module_bq24074", "U3": "WeatherStation:Module_MAX17048",
    "U4": "Connector_PinHeader_2.54mm:PinHeader_2x11_P2.54mm_Vertical",
    "U5": "WeatherStation:Module_BMP390", "U7": "WeatherStation:Module_LoadSwitch",
    "U13": "WeatherStation:Module_Boost5V", "U14": "WeatherStation:Module_LoadSwitch",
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
                '  (title_block (title "Apiary Weather Station - shared outside reference for all hives")',
                '    (date "2026-11-01") (rev "0.1")',
                '    (company "PNR 2023 - Systeme connecte intelligent pour la surveillance des ruches d\'abeilles")',
                '    (comment 1 "RAK4631 + RAK19001, EU868 LoRaWAN, solar powered, one per apiary")',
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

    # ---- A. Power (same as the hive nodes) ------------------------------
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
             "I2C_SDA", "I2C_SCL", "ONEWIRE", "SW_EN", "WIND_PULSE", "LEAF_WET", "RAIN_PULSE", "PM_EN",
             "VANE", "SOIL_MOIST", "RG_TX", "RG_RX", "PM_TX", "PM_RX", "LED_G", "LED_B", "RF_LORA", None], "1, 2")
    s.part("Device:Antenna", "AE1", "868 MHz RP-SMA (via U.FL pigtail)", 258, 30, {"1": "RF_LORA"},
           ref_at=(261, 26), val_at=(242, 22), props={"PNR item": "9, 10"})
    s.part("power:PWR_FLAG", "#FLG01", "PWR_FLAG", 160, 40, {"1": "GND"}, in_bom=False,
           ref_at=(160, 40), val_at=(156, 36))
    for k, (net, color, ref_r, ref_d) in enumerate([("LED_G", "green", "R4", "D2"),
                                                     ("LED_B", "blue", "R5", "D3")]):
        x0 = 165 + k * 38
        s.part("Device:R", ref_r, "1k", x0, 100, {"1": net, "2": net + "_A"}, props={"PNR item": "-"})
        s.part("Device:LED", ref_d, f"LED {color} 3mm", x0 + 16, 110, {"1": "GND", "2": net + "_A"},
               ref_at=(x0 + 13, 104), val_at=(x0 + 10, 114))
    s.text("GNSS (RAK12500, I2C 0x42) plugs into a RAK19001 sensor slot: no carrier wiring.", 153, 120, 1.0)

    # ---- C. On the carrier: pressure, pull-ups ---------------------------
    s.frame("C. CARRIER: pressure sensor, bus and pulse pull-ups", 280, 15, 475, 127)
    s.block("BMP390_Module", "U5", "BMP390 (I2C 0x77)", 310, 45,
            ["+3V3", "GND", "I2C_SCL", "I2C_SDA", "+3V3", "+3V3"], "46")
    s.part("Device:R", "R1", "4.7k", 340, 92, {"1": "+3V3", "2": "ONEWIRE"}, props={"PNR item": "-"})
    s.part("Device:R", "R2", "2.2k DNP", 360, 92, {"1": "+3V3", "2": "I2C_SDA"}, dnp=True)
    s.part("Device:R", "R3", "2.2k DNP", 380, 92, {"1": "+3V3", "2": "I2C_SCL"}, dnp=True)
    s.part("Device:R", "R6", "10k (vane)", 400, 92, {"1": "3V3_SW", "2": "VANE"}, props={"PNR item": "-"})
    s.part("Device:R", "R7", "10k", 420, 92, {"1": "+3V3", "2": "WIND_PULSE"}, props={"PNR item": "-"})
    s.part("Device:C", "C4", "100nF (debounce)", 440, 92, {"1": "WIND_PULSE", "2": "GND"}, props={"PNR item": "28"})
    s.part("Device:R", "R8", "10k", 460, 92, {"1": "+3V3", "2": "RAIN_PULSE"}, props={"PNR item": "-"})
    s.text("U5 vents through the enclosure's pressure-compensation membrane.\n"
           "R6 forms a divider with the vane; R7/C4 pull up and debounce the anemometer reed;\n"
           "R8 pulls up the RG-15 open-collector output (wakes the MCU when rain starts).", 284, 108, 1.0)

    # ---- D. Supplies -----------------------------------------------------
    s.frame("D. SUPPLIES: switched 3.3 V, 5 V boost, switched 5 V", 10, 132, 200, 250)
    s.block("Load_Switch", "U7", "Load switch 3V3_SW", 35, 160, ["+3V3", "SW_EN", "GND", "3V3_SW", "GND"], "24")
    s.part("Device:C", "C2", "10uF", 62, 165, {"1": "3V3_SW", "2": "GND"}, props={"PNR item": "28"})
    s.part("Device:C", "C3", "100nF", 74, 165, {"1": "3V3_SW", "2": "GND"}, props={"PNR item": "28"})
    s.block("Boost_5V", "U13", "5 V buck-boost (always on)", 120, 160, ["VSYS", "GND", "VSYS", "5V", "GND"], "57")
    s.part("Device:C_Polarized", "C5", "47uF", 150, 165, {"1": "5V", "2": "GND"}, props={"PNR item": "28"})
    s.block("Load_Switch", "U14", "Load switch 5V_SW", 120, 205, ["5V", "PM_EN", "GND", "5V_SW", "GND"], "24")
    s.text("3V3_SW (IO2): vane divider, soil and leaf probes, read briefly.\n"
           "5V: RG-15 always on (about 0.1 mA dry).\n5V_SW (IO6): PMS5003 only while sampling.", 14, 228, 1.0)

    # ---- E. Radiation shield (cable A) ---------------------------------
    s.frame("E. RADIATION SHIELD, 1.5-2 m (cable A)", 205, 132, 305, 250)
    s.part("Connector_Generic:Conn_01x04", "J2", "Cable A (terminal)", 222, 152,
           ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], props={"PNR item": "13, 20"}, ref_at=(218, 146), val_at=(208, 161))
    s.block("SHT35_Module", "U9", "SHT35 outside T/RH (0x44)", 272, 152,
            ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], "37, 25")
    s.block("BME688_Module", "U15", "BME688 gas (0x76, optional)", 272, 190,
            ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], "47")
    s.text("Ventilated radiation shield, same exposure as the hives.", 209, 225, 1.0)

    # ---- F. Rain gauge (cable C) --------------------------------------
    s.frame("F. RAIN: Hydreon RG-15 (cable C + pulse on J5)", 310, 132, 475, 250)
    s.part("Connector_Generic:Conn_01x04", "J4", "Cable C (terminal)", 330, 152,
           ["5V", "GND", "RG_TX", "RG_RX"], props={"PNR item": "13"}, ref_at=(326, 146), val_at=(316, 161))
    s.block("RG15_RainGauge", "U16", "RG-15 optical rain gauge", 420, 160,
            ["5V", "GND", "RG_TX", "RG_RX", "RAIN_PULSE"], "48")
    s.text("Serial (3.3 V logic): accumulation, rate and configuration -> UART1.\n"
           "Tipping output (open collector) -> IO5 interrupt: wakes the node at rain onset.", 314, 225, 1.0)

    # ---- G. Light (cable B) + notes ------------------------------------
    s.frame("G. LIGHT: VEML7700 (cable B)", 480, 15, 585, 127)
    s.part("Connector_Generic:Conn_01x04", "J3", "Cable B (terminal)", 500, 40,
           ["+3V3", "GND", "I2C_SDA", "I2C_SCL"], props={"PNR item": "13"}, ref_at=(496, 34), val_at=(486, 49))
    s.block("VEML7700_Module", "U11", "VEML7700 (0x10)", 555, 40, ["+3V3", "GND", "I2C_SCL", "I2C_SDA"], "-")
    s.text("I2C1 bus: 0x10 VEML7700, 0x36 MAX17048,\n0x42 GNSS, 0x44 SHT35, 0x76 BME688,\n0x77 BMP390 (no conflicts).\n"
           "Pin map: IO1 1-Wire, IO2 3V3_SW, IO3 anemometer,\nIO4/AIN2 leaf wetness, IO5 rain pulse, IO6 5V_SW,\n"
           "AIN0 vane, AIN1 soil moisture,\nUART1 RG-15, UART0 PMS5003.", 484, 70, 1.0)

    # ---- H. Wind + particulate matter ----------------------------------
    s.frame("H. WIND (J5) + PARTICULATE MATTER (J6)", 480, 132, 585, 250)
    s.part("Connector_Generic:Conn_01x04", "J5", "Cable D: pulses (terminal)", 500, 152,
           ["RAIN_PULSE", "WIND_PULSE", "VANE", "GND"], props={"PNR item": "13"}, ref_at=(496, 146), val_at=(486, 161))
    s.block("Anemometer", "U17", "Cup anemometer", 560, 148, ["WIND_PULSE", "GND"], "-")
    s.block("WindVane", "U18", "Wind vane", 560, 170, ["VANE", "GND"], "-")
    s.part("Connector_Generic:Conn_01x04", "J6", "Cable E: PMS5003 (terminal)", 500, 205,
           ["5V_SW", "GND", "PM_TX", "PM_RX"], props={"PNR item": "13"}, ref_at=(496, 199), val_at=(486, 214))
    s.block("PMS5003", "U19", "PMS5003 (optional)", 560, 210, ["5V_SW", "GND", None, None, "PM_TX", "PM_RX"], "-")

    # ---- I. Soil and leaf (cables F, G) --------------------------------
    s.frame("I. SOIL AND LEAF (optional: cables F, G)", 10, 255, 300, 370)
    s.part("Connector_Generic:Conn_01x04", "J7", "Cable F: analog (terminal)", 30, 280,
           ["3V3_SW", "GND", "SOIL_MOIST", "LEAF_WET"], props={"PNR item": "13"}, ref_at=(26, 274), val_at=(16, 289))
    s.part("Connector_Generic:Conn_01x04", "J8", "Cable G: soil temperature (terminal)", 30, 325,
           ["+3V3", "ONEWIRE", "GND", None], props={"PNR item": "13"}, ref_at=(26, 319), val_at=(16, 334))
    s.block("SoilMoisture", "U20", "Soil moisture probe", 100, 278, ["3V3_SW", "GND", "SOIL_MOIST"], "-")
    s.block("LeafWetness", "U21", "Leaf-wetness sensor", 180, 278, ["3V3_SW", "GND", "LEAF_WET"], "-")
    s.block("DS18B20_Probe", "U22", "DS18B20 soil temperature", 100, 325, ["+3V3", "ONEWIRE", "GND"], "4")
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
        fh.write('(sym_lib_table\n  (version 7)\n  (lib (name "WeatherStation")(type "KiCad")'
                 '(uri "${KIPRJMOD}/WeatherStation.kicad_sym")(options "")(descr "Weather Station module blocks"))\n)\n')
    pro = os.path.join(OUT, PROJECT + ".kicad_pro")
    if not os.path.exists(pro):
        with open(pro, "w", encoding="utf8") as fh:
            json.dump({"meta": {"filename": PROJECT + ".kicad_pro", "version": 1}}, fh, indent=2)
    print("written to", OUT)


if __name__ == "__main__":
    main()
