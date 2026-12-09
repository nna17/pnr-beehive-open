# Apiary Weather Station: carrier board rev 0.1

PNR 2023: *Système connecté intelligent pour la surveillance des ruches d'abeilles*

There are three devices, each with its own mission:

| Device | Mission | Hardware folder | Firmware profile |
|---|---|---|---|
| **Beekeeper Node** | One per hive. The Core hive variables at the lowest cost. | `HiveNode1/` | `rak4631_hive_v1` |
| **Research Node** | One per hive. Adds research variables (CO2, gas, sound, entrance traffic). | `HiveNode2/` | `rak4631_hive_v2` |
| **Apiary Weather Station** | One per apiary. The outside reference for all hives. | `WeatherStation/` | `rak4631_weather_v2` |

The folder and firmware-profile names are kept for compatibility with the code.

## Files

- **Schematic:** `hardware/kicad/WeatherStation.kicad_sch`, also as PDF in `WeatherStation_schematic.pdf`.
- **PCB (150 × 100 mm, 2 layers):** `hardware/kicad/WeatherStation.kicad_pcb`.
- **Regenerate:** run `python hardware/gen_schematic.py`, then `"C:\Program Files\KiCad\10.0\bin\python.exe" hardware/gen_pcb.py`.
- **Checks:** ERC 0 errors and 0 warnings. DRC 0 errors and 0 unconnected nets (silkscreen warnings only).

## Sensors and interfaces

| Sensor | Interface | Supply |
|---|---|---|
| SHT35 in radiation shield (cable A, J2), BME688 optional | I2C 0x44, 0x76 | 3V3 |
| BMP390 on the board | I2C 0x77 | 3V3 |
| VEML7700 light (cable B, J3) | I2C 0x10 | 3V3 |
| RG-15 rain gauge (J4 + pulse on J5) | UART1 (3.3 V serial) + open-collector pulse on IO5 (wake) | 5 V always on (about 0.1 mA dry) |
| Cup anemometer (J5) | reed pulse on IO3, 10 k pull-up + 100 nF | 3V3 |
| Wind vane (J5) | resistive divider (10 k) on AIN0 | 3V3_SW |
| PMS5003 (J6), optional | UART0 | 5V_SW (IO6) |
| Soil moisture, leaf wetness (J7), optional | AIN1, AIN2 (IO4) | 3V3_SW (IO2) |
| DS18B20 soil temperature (J8), optional | 1-Wire IO1 | 3V3 |
| RAK12500 GNSS, optional | I2C 0x42, RAK19001 sensor slot | — |

## To verify before ordering

- The footprints of the BMP390, buck-boost and load-switch modules are **estimated**. Measure your modules.
- Check that UART0/UART1, AIN0 and IO4 are reachable on the RAK19001 header you use.
- The VEML6075 UV sensor is left out: its address (0x10) conflicts with the VEML7700. Add it on I2C2 if needed.
- No enclosure is designed yet. It needs a vent membrane for the BMP390 and a clear window for the VEML7700.
