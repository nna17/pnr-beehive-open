"""One-off patch: turn the copied Hive Node 2 generators into the Apiary Weather Station generators."""
import pathlib

HW = pathlib.Path(__file__).parent / "hardware"

BLOCKS = '''BLOCKS = {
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
'''

FOOTPRINTS = '''FOOTPRINTS = {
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
'''


def cut(s, start, end_marker, new):
    a = s.index(start)
    b = s.index(end_marker, a)
    return s[:a] + new + s[b:]


p = HW / "gen_schematic.py"
s = p.read_text(encoding="utf8")
s = cut(s, "BLOCKS = {", "POWER_OUT_PINS", BLOCKS)
s = cut(s, "FOOTPRINTS = {", "\n\ndef pin_name", FOOTPRINTS.rstrip("\n"))
s = s.replace("Hive Node 2 (research) - smart beehive LoRaWAN node", "Apiary Weather Station - smart beehive LoRaWAN node")
s = s.replace('"""Generate the Hive Node 2 (research node) KiCad schematic', '"""Generate the Apiary Weather Station KiCad schematic')
a0 = s.index("def build():")
a1 = s.index("def main():")
s = s[:a0] + (HW.parent / "build_ws.txt").read_text(encoding="utf8") + "\n\n" + s[a1:]
p.write_text(s, encoding="utf8")

p = HW / "gen_pcb.py"
s = p.read_text(encoding="utf8")
s = s.replace("BW, BH = 160.0, 100.0                 # board size (research node: more modules and terminal blocks)",
              "BW, BH = 150.0, 100.0                 # board size (weather station)")
s = s.replace('"/SOLAR_IN", "/SOLAR_P", "/3V3_SW"]', '"/SOLAR_IN", "/SOLAR_P", "/3V3_SW", "/5V", "/5V_SW"]')
modules_ws = '''    "Module_BMP390": dict(
        block="BMP390_Module", verified=False, color=(0.1, 0.35, 0.6),
        pads=col(0, 0, range(1, 7), "right"), sockets=[(6, 0, 0, 0)], body=(-2.5, -1.5, 17.5, 14.2), holes=[]),
    "Module_Boost5V": dict(
        block="Boost_5V", verified=False, color=(0.1, 0.42, 0.15),
        pads=col(0, 0, range(1, 6), "right"), sockets=[(5, 0, 0, 0)], body=(-2.5, -1.5, 20.0, 11.7), holes=[]),
}
'''
s = cut(s, '    "Module_LIS2DW12": dict(', "\n\ndef vrml_box", modules_ws.rstrip("\n"))
place = '''PLACE = {
    "U1": (40, 38, 0), "U3": (56, 24, 0), "U4": (80, 6, 0),
    "R4": (88, 8, 0), "D2": (99, 8, 0), "R5": (88, 14, 0), "D3": (99, 14, 0),
    "R1": (106, 8, 0), "R2": (106, 14, 0), "R3": (106, 20, 0),
    "R6": (118, 8, 0), "R7": (118, 14, 0), "R8": (118, 20, 0), "C4": (131, 14, 0),
    "U7": (10, 46, 0), "C2": (26, 47, 0), "C3": (26, 54, 0),
    "U13": (44, 48, 0), "U14": (70, 48, 0), "C5": (90, 52, 0), "U5": (104, 44, 0),
    "D1": (10, 74, 0), "F1": (17, 64, 0), "C1": (48, 74, 0),
    "J1": (12, 92, 0), "J2": (26, 92, 0), "J3": (42, 92, 0), "J4": (58, 92, 0), "J5": (74, 92, 0),
    "J6": (90, 92, 0), "J7": (106, 92, 0), "J8": (122, 92, 0),
}
LABELS = {"J1": "SOLAR", "J2": "SHIELD T/RH", "J3": "LIGHT", "J4": "RG-15", "J5": "RAIN/WIND",
          "J6": "PM2.5", "J7": "SOIL/LEAF", "J8": "SOIL TEMP", "U4": "TO RAK19001", "D2": "TX", "D3": "JOIN"}
'''
s = cut(s, "PLACE = {", "\n\ndef vec", place.rstrip("\n"))
s = s.replace('"HIVE NODE 2 CARRIER (RESEARCH)  -  PNR 2023  -  rev 0.1"', '"APIARY WEATHER STATION CARRIER  -  PNR 2023  -  rev 0.1"')
s = s.replace('"Smart beehive LoRaWAN node"', '"Apiary weather station - LoRaWAN"')
s = s.replace("NAU7802 / LIS2DW12 / MCP23017 / load switch are generic modules", "BMP390 / boost / load-switch modules are generic")
p.write_text(s, encoding="utf8")
print("patched")
