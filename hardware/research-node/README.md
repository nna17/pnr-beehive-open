# Research Node (Hive Node 2): carrier board rev 0.1

PNR 2023: *Système connecté intelligent pour la surveillance des ruches d'abeilles*

Upgrade of Hive Node 1 for research hives. Same RAK4631 + RAK19001 core, power section, 1-Wire bus and lid switch;
a V1 node is upgraded by exchanging the carrier board and probes.

## Files

- **Schematic:** `hardware/kicad/HiveNode2.kicad_sch`, also as PDF in `HiveNode2_schematic.pdf`. Regenerate it with `python hardware/gen_schematic.py`.
- **PCB (160 × 100 mm, 2 layers):** `hardware/kicad/HiveNode2.kicad_pcb`. Regenerate it with `"C:\Program Files\KiCad\10.0\bin\python.exe" hardware/gen_pcb.py`.
- **Checks:** ERC 0 errors and 0 warnings. DRC 0 errors and 0 unconnected nets (silkscreen warnings only).
- **Renders:** `hardware/renders/` (3D view, top view, routing PDF).

## Changes from Hive Node 1

| V1 | V2 | Interface |
|---|---|---|
| SHT31 | SHT35 (Grove) | I2C 0x44 |
| HX711 | NAU7802 | I2C 0x2A (frees IO3/IO4) |
| LIS3DH 0x18 | LIS2DW12 0x19 | I2C, INT1 on IO6 |
| one brood DS18B20 | + DS18B20 in the upper box | 1-Wire, IO1 |
| HX711 power switch | switched supply `3V3_SW` | load switch on IO2 |
| — | hive-top pod: SCD41 (0x62), BME688 (0x76), INMP441 I2S microphone | cable D: I2C + IO3 SCK, IO4 SD, IO5 WS |
| — | entrance counter: 5 IR break-beam pairs via MCP23017 (0x20) | cable E, INTA on AIN0 |
| red status LED on IO5 | removed (IO5 is I2S WS) | base-board LEDs remain |
| — | RAK12500 GNSS (0x42) | RAK19001 sensor slot, no carrier wiring |

## To verify before ordering

- The footprints of NAU7802, LIS2DW12, MCP23017 and load-switch modules are **estimated**. Measure your modules.
- Check that AIN0 is reachable on the RAK19001 header you use.
- The pod cable carries I2S, so keep it **≤ 0.5 m**.
- The enclosure for the larger board is not designed yet. The V1 enclosure (`HiveNode1/hardware/enclosure/enclosure.py`) is parametric: set `BW, BH = 160, 100` and add two glands.
