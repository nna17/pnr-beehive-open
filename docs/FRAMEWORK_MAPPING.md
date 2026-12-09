# Unified beehive data model: alignment with BeeXML and BEEP, mapping of public datasets

Built 2026-11-01 from schema files and column headers only (no dataset downloaded).

## 1. What exists

| Initiative | What it defines | Status (checked) |
|---|---|---|
| **BeeXML, AWG 15 draft** (Apimondia working group, `github.com/honeybee-data-standard/BeeXML`, `BeeDataSetSchema.xsd`) | **Metadata only**: apiary (ID, latitude, longitude, country, time zone, environment, orientation, hive type, hive count, start date, last visited), beekeeper (ID, role, method, beekeeper since …) | Draft, last updated Dec 2019. **No sensor readings, no events.** |
| **BeeXML, hopchop draft** (`github.com/hopchop/beeXML`, `beeXML.xsd`, referenced from beexml.org) | **Events**, GPX-like: `time`, `hiveID`, `apiaryID`, `srcApiaryID`, `type`, `object`, `count`, `unit`, `temperature`, `weight`, `lat`/`lon`, `timePrecision`, `geoPrecision`, `ele`, `desc`, `cmt`. Event types: Inspection, Treatment, Winter Treatment, Swarming, Loss, Addition, Removal, Transhumance, Recording, Check, Transport, Inventory … Objects: Colony, Queen, Honey super, Brood frame, Feeder, Formic acid, Oxalic acid, Sugar syrup … | Self-described "work in progress, quick and dirty"; last update Feb 2025. **Events only; no time-series sensor data.** |
| **BEEP** (open-source device + app, used by EU project B-GOOD; measurement list at `api.beep.nl/api/sensors/measurement_types`) | **Sensor measurement keys** (below) | In production. **Sensors only; no sensor position, no quality flags, no event vocabulary.** |

**Gap:** no single model links metadata, sensor time series with quality and position, and events. The public datasets each invent their own columns. The German BOB dataset is the exception: it follows BEEP keys.

## 2. Proposed model (three layers)

1. **Metadata (from BeeXML AWG 15):** apiary, hive, beekeeper, plus added **device** and **sensor** records: model, **position** (brood centre, brood edge, above frames, entrance, outside shaded, outside open), calibration date, reference to the apiary weather station.
2. **Readings (BEEP keys, extended):** long format `time (UTC) | hive_id | sensor_id | variable | value | unit | quality`.
   `quality` ∈ {ok, missing, implausible, stuck, calibration, manipulation}; **missing is never stored as 0**.
3. **Events (hopchop BeeXML vocabulary, extended):** `time | hive_id | type | object | count | unit | source` with `source` ∈ {beekeeper, device, platform}.

### Variable names

| Unified key | Meaning | Unit | Source of the name |
|---|---|---|---|
| `t_i_<n>` | In-hive temperature, sensor n (position in sensor metadata) | °C | BEEP |
| `h_i` | In-hive relative humidity | % | BEEP |
| `t_o`, `h_o`, `p_o` | Outside temperature, humidity, pressure (hive-mounted) | °C, %, hPa | BOB (`t_o`); `h_o`/`p_o` proposed |
| `weight_kg` | Gross hive weight | kg | BEEP |
| `net_weight_kg` | Weight with manipulations removed | kg | BEEP |
| `s_spl`, `s_bin_<f1>_<f2>` | Sound level and band energy (Hz range in the name) | dB | BEEP |
| `bc_i`, `bc_o` | Bees entering / leaving | count | BEEP |
| `l` | Light | lux | BEEP |
| `bv`, `rssi`, `snr` | Battery voltage, radio signal | V, dBm, dB | BEEP |
| `tilt_deg`, `lid_open` | Hive tilt, lid state | °, bool | **proposed (PNR node)** |
| `co2_i` | In-hive CO₂ | ppm | **proposed (PNR researcher node)** |
| `ws_t`, `ws_h`, `ws_p`, `ws_rain`, `ws_wind`, `ws_wind_dir`, `ws_gust`, `ws_solar` | Apiary weather station | °C, %, hPa, mm, km/h, °, km/h, W/m² | **proposed** |

### Event vocabulary

| Unified type | BeeXML (hopchop) | BOB label | MSPB 2.0 calendar |
|---|---|---|---|
| `inspection` (+ `inspection_kind`: complete, lifted_cover, tilted_cover, visual) | Inspection, Check | `inspection_type` | evaluations |
| `swarming` | Swarming | `swarming` | — |
| `colony_loss` | Loss | `died` | dead queen / mortality (phenotypes) |
| `queen_cells` | — | `queencell` | queen cells present |
| `queen_introduced` | Addition + Queen | — | queen introduced |
| `feeding` | Addition + Sugar syrup | `feeding` | — |
| `harvest` | Removal + Honey | `honey` | honey production |
| `treatment` | Treatment, Winter Treatment | `treatment` | Varroa treatment |
| `super_added` / `super_removed` | Addition / Removal + Honey super | — | super added |
| `equipment_change` | Change | — | brick, entrance reducer, wooden base |
| `transhumance` | Transhumance, Transport | — | — |
| `varroa_count` | — | Varroa (inspection) | Varroa per 100 bees |

### Variable dictionary (from the project's sensor requirement specification, `pnr.md`)

Each variable carries placement, hardware range (→ `implausible` quality flag), biological range (→ prior for anomaly
detection), accuracy and priority tier. M = mandatory, R = recommended, O = optional; V1/V2 = hive nodes,
WS = weather station, "–" = not covered by any current device. Images and cameras are excluded.

| Key | Variable | Placement | Hardware range | Biological range | Accuracy | Tier | Profile |
|---|---|---|---|---|---|---|---|
| `t_i_1` | Brood temperature | centre of brood frames, protected from propolis | −40…125 °C | 34–36 °C | ±0.1–0.3 °C | M | V1, V2 |
| `h_i` | In-hive humidity | brood box, PTFE filter | 0–100 % | 40–80 % | ±1.5–3 % | M | V1, V2 |
| `weight_kg` | Hive weight | under hive, 4 load cells | 0–200 kg | 15–100 kg | 10–50 g resolution | M | V1, V2 |
| `ws_t` | Outside temperature | shaded radiation shield | −40…85 °C | site (−10…55 °C in Algeria) | ±0.2–0.5 °C | M | WS |
| `ws_h` | Outside humidity | shaded radiation shield | 0–100 % | 10–100 % | ±2–3 % | M | WS |
| `bv` | Battery voltage | electronics box | 0–5 V (1S) | 3.0–4.2 V | 1–10 mV | M | V1, V2, WS |
| `bi` | Battery current | power path | −5…5 A | µA (sleep) to mA | 1 mA | M | – |
| `t_enc` | Electronics temperature | inside electronics box | −40…85 °C | < 60–70 °C | ±0.5–1 °C | M | – |
| `lid_open` | Lid opening | under roof | binary | closed | event | R | V1, V2 |
| `tilt_deg` | Tilt / shock | hive body | ±2–4 g, ±90° | ≈ 0° | 0.01–0.1° | R | V1, V2 |
| `t_i_n` | Further in-hive temperatures | upper box, bottom, frame array | −40…125 °C | gradient from brood | ±0.2–0.5 °C | R | V2 |
| `co2_i` | In-hive CO₂ (NDIR) | upper central air space | 0–10 000 ppm | 400 to thousands | ±50 ppm + % | R | V2 |
| `s_spl`, `s_bin_*` | Sound level / band energies | upper cover, isolated | 30–120 dB SPL | 100 Hz – several kHz | features only | R | V2 |
| `bc_i`, `bc_o` | Bees in / out | entrance tunnel | > 20 bees/s | seasonal | > 90–95 % | R | V2 |
| `l` | Light | hive (lid context) or outside | 0–120 000 lux | 0 – >100 000 | 1 lux | R | V1, WS |
| `ws_p` | Pressure | outside, vented port | 300–1100 hPa | 900–1050 hPa | ±0.5–1 hPa | R | WS |
| `ws_rain` | Rain | outside, above splash | 0–200 mm/h | mostly 0 | 0.1–0.2 mm | R | WS |
| `ws_wind`, `ws_wind_dir` | Wind speed / direction | mast above obstacles | 0–60 m/s, 0–360° | site | ±0.3–0.5 m/s, 1–5° | R | WS |
| `ws_solar` | Solar irradiance | horizontal, unshaded | 0–1500 W/m² | 700–1100 (sun) | ±3–10 % | R | – |
| `rssi`, `snr` | Radio link quality | gateway metadata | −140…−30 dBm | site | 1 dB | O | all |

Gaps against the specification: battery current (`bi`), electronics temperature (`t_enc`) and solar irradiance
(`ws_solar`) are not measured by any current device.

## 3. Mapping of public datasets to the unified model

| Unified key | German BOB | MSPB / MSPB 2.0 | UFC Brazil | Tucson | PNR Hive Node 1 |
|---|---|---|---|---|---|
| `t_i_<n>` | `t_i_1`…`t_i_5` | `temperature` | `temperature` | mean temperature | SHT31 brood, DS18B20 |
| `h_i` | ? (`h`, position to confirm) | `humidity` | `humidity` | — | SHT31 brood |
| `t_o`/`h_o`/`p_o` | `t_o`, `t`, `h`, `p` (position to confirm) | — | `ext_temperature`, `ext_humidity` | — | SHT31 external |
| `weight_kg` | `weight_kg` | — (manual visits only) | `weight` | mean weight | HX711 |
| `net_weight_kg` | `weight_kg_noOutlier` | — | — | — | platform |
| `s_bin_*` | — | `hz_122` … `hz_580` (16 bands) | — | — | researcher node |
| `bc_i`/`bc_o` | — | — | — | traffic counts (video) | — |
| `bv` | — | `hive_power`? (to confirm) | `voltage` (stingless only) | — | MAX17048 |
| `ws_*` | — | MSPB 2.0 stations (10 min) | rainfall (daily) | — | weather station |
| `tilt_deg`, `lid_open` | — | — | — | — | LIS3DH, reed switch |
| events | 6 labels + inspections | calendar + phenotypes | — | (paper text) | lid/tilt + logbook |
| hive ID | `key` | `tag_number` | `id_sensor` | hive ID | DevEUI |
| apiary ID | (rounded coordinates) | `beehub_name` | — | — | gateway / apiary |
| interval | 5–10 s raw; 1 min/1 h/1 d | s–min | ~10 min | 5 min → hourly | 5 min |

**Known quality issues to encode with `quality`:** BOB weight outside −50…150 kg, RH outside 0–100 %, temperatures outside −40…85 °C; MSPB −50 °C / RH > 100 %; UFC outside values stored as 0.

## 4. Open questions to resolve before the paper

1. Position of the BOB combined sensor (`h`, `t`, `p`): inside or outside? Check Senger et al. 2024.
2. Meaning of MSPB `hive_power`.
3. Contact AWG 15 (Apimondia) and BEEP to propose the extensions (sensor position, quality flags, weather-station keys, tilt/lid/CO₂) instead of creating a separate standard.
