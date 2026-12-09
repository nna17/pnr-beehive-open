# Beekeeper Node (Hive Node 1): design v1.1

PNR 2023: *Système connecté intelligent pour la surveillance des ruches d'abeilles*

> **Rev 1.1 (2026-11-01).** The lid sensor is now a normally-closed
> mechanical micro limit switch pressed by the roof (`SW1`, same `LID` net and pin). The external SHT31 (0x45) is removed,
> because outside temperature and humidity come from the apiary weather station; cable B / `J5` now goes to a BH1750
> (0x23) under the roof. DS18B20 #1 is the brood backup probe; DS18B20 #2 (enclosure temperature) is optional.
> The schematic, PCB, routing and renders are regenerated. The sections below still describe rev 1.0 where they
> mention the reed switch or the external SHT31.

Hive Node 1 is the low-cost node fitted to every hive. It covers the **Mandatory** rows of the sensor table
(brood temperature/RH, external temperature/RH, weight, battery, electronics temperature, lid opening)
plus tilt/theft detection. It uses only parts from the PNR purchase list (item numbers in brackets).

---

**Hardware files:**
- **KiCad 10 schematic:** [`hardware/kicad/HiveNode1.kicad_pro`](hardware/kicad/HiveNode1.kicad_pro). Exported as a PDF in [`HiveNode1_schematic.pdf`](hardware/kicad/HiveNode1_schematic.pdf). Regenerate it with `python hardware/gen_schematic.py`.
- **Interactive 3D assembly:** [`hardware/device3d.html`](hardware/device3d.html). Open it in a browser.
- **Weatherproof enclosure (3D-printable, STEP + STL):** [`hardware/enclosure/`](hardware/enclosure/README.md). Fits the carrier PCB, the RAK19001 and a 2 × 18650 battery pack, and has been fit-checked against the real KiCad board.
- **Carrier PCB (120 × 85 mm, 2 layers):** [`hardware/kicad/HiveNode1.kicad_pcb`](hardware/kicad/HiveNode1.kicad_pcb).
  - **What's on it:** the modules plug into female pin sockets; it also carries the terminal blocks, LEDs, resistors, capacitors and fuse. A 2×9 header goes to the RAK19001 via a ribbon cable.
  - **Routing:** done by [`hardware/router.py`](hardware/router.py). Power tracks are 0.8 mm, GND 0.6 mm, signals 0.3 mm, with ground pours on both layers.
  - **DRC:** 0 errors, 0 unconnected (silkscreen warnings only).
  - **Rebuild:** run `"C:\Program Files\KiCad\10.0\bin\python.exe" hardware/gen_pcb.py`.
  - **3D renders:** in [`hardware/renders/`](hardware/renders/).
  - **To see it in 3D:** open the `.kicad_pro` in KiCad → PCB Editor → **View → 3D Viewer (Alt+3)**.
  - **Footprint accuracy:**

    | Footprint | Status |
    |---|---|
    | Resistors, capacitors, LEDs, diode, fuse clip, TO-92, terminal blocks, header, M3 holes | Standard KiCad library parts: exact |
    | **bq24074 (Adafruit #4755)** | **Verified** from Adafruit's Eagle board: 38.10 × 33.02 mm, 11-pin row (1 GND, 2 LIPO, 3 GND, 4 OUT, 5 /CHG, 6 /PGOOD, 7 /CE, 8 ISET, 9 THERM, 10 GND, 11 VBUS), 4 × M2.5 holes |
    | **MAX17048 (Adafruit #5580)** | **Verified** from Adafruit's Eagle board: 25.40 × 20.32 mm, 6-pin row (VIN, GND, SCL, SDA, INT, QSTART) + VBAT/GND pad pair, 4 holes |
    | HX711, LIS3DH, load-switch modules | ⚠️ **Estimated.** Generic modules differ between sellers: measure yours before ordering |
    | 2×9 header to the RAK19001 | ⚠️ Own pin order. Needs a matching ribbon cable to the RAK19001 J10/J15 pins |

  - **Wiring note:** solar enters the bq24074 through its **VBUS** pin (pin 11), after the carrier's reverse-polarity diode. Its DC jack and USB-C stay free. The battery plugs into one of the MAX17048's JST ports, and the carrier links MAX17048 **VBAT** to bq24074 **LIPO**. For battery-temperature protection, cut the THERM jumper on the bq24074 and wire the pack's NTC to THERM.

## 1. Block diagram

```
                         ┌──────────────────────── IP67 enclosure 150×100×70 [11] ─────────────────────────┐
 Solar 5 V 4.5 W [8] ──► │ bq24074 solar charger [17] ──BAT──► MAX17048 gauge [7] ──► Li-ion 1S 5–7 Ah [22]   │
   (2-pin IP68 [16])     │        │ OUT (3.5–4.4 V)                                   (+ protection [23])    │
                         │        └─ fuse 1 A [43] ─► RAK19001 P3 input (3.3–5.5 V) [2]                      │
                         │                              │                                                   │
                         │                     RAK4631 core (nRF52840 + SX1262) [1] ── U.FL ─► pigtail [10] ─┼─► 868 MHz antenna [9]
                         │                              │                                                   │
                         │   I2C1 bus ── MAX17048 0x36 · LIS3DH 0x18/0x19 [6]                               │
                         │   1-Wire ─── DS18B20 #2 (electronics temperature) [4]                            │
                         │   IO2 ─► load switch [24] ─► HX711 [5] ◄── 4 wires ── 4 × 50 kg load cells [5]    │
                         └────┬──────────────────────┬──────────────────────────┬─────────────────────────────┘
                              │ cable A (9-core) [38] │ cable B (5-core) [20]    │ cable C (5-core) [20]
                              ▼                       ▼                          ▼
                Inside the hive (brood box):   Radiation shield [25]:     Weighing platform [27]:
                SHT31 0x44 + PTFE cap [3][26]  SHT31 0x45 (ADDR→3V3) [3]  4 load cells, ring-wired
                DS18B20 #1 brood probe [4]
                Reed switch on the roof [21]
```

## 2. Power chain (read this first)

| Step | Connection | Why |
|---|---|---|
| Solar panel → bq24074 **DC/Solar IN** | Via a 2-pin IP68 connector [16] | A "5 V" panel reads ~6 V open-circuit. That exceeds the RAK19001's own solar input (5.5 V max), so the bq24074 does the charging. |
| bq24074 **BAT** → MAX17048 → battery | JST-PH pass-through on the MAX17048 board | The gauge measures the real cell voltage and state of charge. |
| bq24074 **OUT** → 1 A fuse → **RAK19001 P3** (non-rechargeable input) | Set the selector slide switch to **non-rechargeable** | ⚠️ **Do not use P1 (rechargeable battery input).** P1's absolute maximum is **4.3 V**, and the bq24074 OUT rises to ~4.4 V in sunlight. P3 accepts 3.3–5.5 V. |
| Leave the RAK19001 solar connector (P2) and P1 **unconnected** | | Prevents two chargers fighting. |

- **Battery temperature:** if your battery pack has a third wire (10 kΩ NTC), connect it to the bq24074 **THERM** pin and cut the THERM jumper on the Adafruit board. Charging then stops above ~45–50 °C, which matters in a sun-heated box in Djelfa.
- **Electronics on the always-on 3V3 rail:** SHT31 ×2, DS18B20 ×2, MAX17048 and LIS3DH. Their idle current is only microamps.
- **HX711 + load cells (≈5 mA when on):** these run through the load switch [24], controlled by **IO2**, and are powered only during the ~1.5 s weighing.

## 3. Pin assignment (RAK4631 on RAK19001)

All signals are taken from the RAK19001 header **J10/J15** (40-pin core breakout) or **J11/J12** (I2C/UART).
Signals are named after the RAK pins (`WB_IO1` …).

| RAK signal | nRF52840 | Connected to | Notes |
|---|---|---|---|
| I2C1_SDA / I2C1_SCL | P0.13 / P0.14 | SHT31 int (0x44), SHT31 ext (0x45), MAX17048 (0x36), LIS3DH (0x18/0x19) | 100 kHz. Pull-ups come from the modules (keep total ≈ 2.2–4.7 kΩ). |
| IO1 | P0.17 | DS18B20 #1 + #2 (1-Wire bus) | **4.7 kΩ pull-up to 3V3** |
| IO2 | P1.02 | Load switch EN → HX711 VCC | High = on (change `HX_PWR_ACTIVE_HIGH` if your module is inverted) |
| IO3 | P0.21 | HX711 DOUT | |
| IO4 | P0.04 | HX711 SCK | Driven LOW before power-off (avoids back-powering) |
| IO6 | P0.10 (NFC2) | LIS3DH INT1 | NFC is disabled by default on the RAK4631, so the pin is a normal GPIO. |
| AIN1 | P0.31 | Reed switch (other side → GND) | Internal pull-up. Used as a digital input. |
| IO5 | P0.09 (NFC1) | Red status LED via 1 kΩ | Sensor error / low battery |
| LED1 / LED2 | P1.03 / P1.04 | Green / blue status LEDs via 1 kΩ (+ RAK19001 on-board LEDs) | Green = uplink sent, blue = joined. Active 30 min after reset and while the lid is open |
| 3V3 / GND | | All sensors | |

## 4. Cables and wiring

**Cable A: into the hive** (9-core 26 AWG [38], PG7 gland [12], corrugated conduit [15])

| Core | Signal | Goes to |
|---|---|---|
| 1 | 3V3 | SHT31 int VIN, DS18B20 #1 red |
| 2 | GND | SHT31 int GND, DS18B20 #1 black |
| 3 | SDA | SHT31 int SDA |
| 4 | SCL | SHT31 int SCL |
| 5 | 1-Wire | DS18B20 #1 yellow |
| 6 | LID | Reed switch pin 1 |
| 7 | GND | Reed switch pin 2 |
| 8–9 | GND (spare) | Twist with SDA/SCL if the cable is long |

- SHT31 internal: place it in the brood box, central frames, top-bar level. Fit it **inside the PTFE cap [26] and steel mesh [14]** so the bees cannot propolise it.
- DS18B20 #1: lay it next to the SHT31, as a cross-check if the SHT31 drifts.
- Reed switch (normally closed): fix it on the top box edge with the magnet under the roof. With the roof on, the magnet holds it open, so it draws zero current. When the roof is removed it closes, pulls the pin LOW and triggers an immediate uplink.

**Cable B: external temperature/RH** (5-core 22 AWG [20], ≤ 2 m) → SHT31 #2 in the radiation shield [25]
- 3V3, GND, SDA, SCL. **Tie the SHT31 ADDR pad to 3V3 → address 0x45.**
- Mount the shield at hive height on the shaded side, ≥ 30 cm from the hive wall.

**Cable C: load cells** (5-core 22 AWG [20]) → HX711 E+, E−, A+, A− (+ shield/GND)
- The four 3-wire 50 kg cells are wired as one full bridge (4 × 50 kg = 200 kg capacity):
  - Link neighbouring cells **white–white** and **black–black** to form a ring around the platform.
  - The **red (centre) wires** of two diagonally opposite cells → **E+** and **E−**.
  - The red wires of the other diagonal → **A+** and **A−**.
  - Wire colours vary by vendor. If the reading goes *down* when you add weight, swap A+/A−.
- HX711 VCC ← load switch output, GND, DT → IO3, SCK → IO4. Leave RATE on 10 SPS (default).

**Inside the enclosure:**
- DS18B20 #2 (electronics temperature).
- LIS3DH (fixed flat to the enclosure floor). Its SDO pin sets the address: SDO → GND gives 0x18, SDO → 3V3 gives 0x19; the firmware finds either. INT1 → IO6.
- Use the pluggable terminal blocks [13] for cables A–C, so a hive can be swapped without soldering.

**Antenna:** RAK4631 **LoRa** U.FL (not the BLE one) → RP-SMA pigtail [10] → bulkhead on the enclosure → 868 MHz antenna [9], vertical, above the hive roof if possible.
⚠️ Never power the node with no antenna attached, or you can damage the SX1262.

## 5. Mechanical placement

- **Mount the enclosure on the fixed base frame, not on the weighed top plate.**
  - Only cable A crosses from the fixed frame to the weighed part. Leave it slack and light, otherwise it carries part of the load and the weight drifts.
- **Keep the enclosure in shade** (under the platform, north side).
  - A black ABS box in Djelfa sun can exceed 70 °C, which shortens battery life and pauses charging.
  - Painting the enclosure white or adding a small sun hat also helps.
- **Point the cable glands downward** so rain cannot run in.

## 6. Power budget (estimate, 5-minute interval)

| Item | Current / charge | Per day |
|---|---|---|
| Sleep: RAK4631 2 µA, LIS3DH ~4 µA, MAX17048 ~4–23 µA, sensors ~2 µA, base board + charger ~20 µA | ≈ 50–60 µA | ≈ 1.4 mAh |
| Measurement: MCU 3 mA × 2.5 s + HX711/cells 5 mA × 1.6 s + DS18B20 | ≈ 18 mAs × 288 | ≈ 1.4 mAh |
| LoRa uplink SF9, 22 B, 14 dBm: ≈ 230 ms TX + RX windows | ≈ 16 mAs × 288 | ≈ 1.3 mAh |
| **Total** | | **≈ 4–5 mAh/day** |

- **Battery:** a 5 000 mAh pack covers **more than a year with no sun at all**. The 4.5 W panel is generously oversized; one sunny hour recharges about a month of use.
- **Airtime:** at SF9 one uplink every 5 minutes is ~0.08 % airtime, far under the EU868 1 % duty-cycle limit.
