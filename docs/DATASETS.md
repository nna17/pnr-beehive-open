# Public beehive datasets: what they record, when and how

Checked on 2026-11-01 against the repositories themselves (file lists, CSV headers, Excel sheets, and the German dataset's R code).
"Not verified" marks information taken only from a paper or abstract.

## Summary

| Dataset | Climate / place | Period | Hives | Interval | Weight | In-hive T / RH | Outside reference | Labels | Access |
|---|---|---|---|---|---|---|---|---|---|
| **German (BOB)** | Temperate, Germany, citizen science | 2019–2022 | 78 | raw 5–10 s; 1 min, 1 h, 1 day | ✅ continuous | ✅ 5 T + RH | ✅ T, RH, pressure **per hive** | ✅ swarming, death, queen cells, feeding, honey, treatment, inspections | Open (Zenodo 10407693, 9.4 GB) |
| **MSPB** | Cold, Québec, Canada | Apr 2020–Apr 2021 | 53 (2 apiaries) | seconds–minutes | ❌ (only before winter) | ✅ T + RH + 16 sound bands | ❌ | ✅ inspections, phenotypes | Open (Zenodo 11398835) |
| **MSPB 2.0** | Cold, Québec | Apr 2021–Apr 2022 (+ 2022–23 as pickle) | up to 100 (5 apiaries) | seconds–minutes | ⚠️ manual at visits | ✅ T + RH + 16 sound bands | ✅ **on-site weather stations, 10 min** | ✅ timed events calendar, phenotypes | Open (Zenodo 21499431) |
| **UrBAN** | Cold, Montréal | 2021–2022 | 10 | not verified | ❌ | ✅ T + RH + raw audio | ❌ | ✅ queen, Varroa, population, mortality | Open (FRDR, Globus) |
| **UFC Brazil** | Tropical, Fortaleza | Dec 2024–Mar 2025 (*Apis*) | 2 *Apis* (+ stingless bees) | ~10 min | ✅ continuous | ✅ T + RH | ✅ T, RH per hive + daily rainfall | ❌ | Open (Zenodo 20399470) |
| **Tucson (Kulyukin)** | Semi-arid, Arizona | Jun–Oct 2022 | 10 | 5 min, published as hourly means | ✅ | T only | ❌ (separate Arizona weather network) | ❌ (events only in paper text) | Paper supplement (MDPI blocked our download) |
| Honey Production | Unknown (Spanish project) | 2023–2024 | unknown | daily | ✅ total + honey | ✅ | ✅ T, RH, wind | "extract honey" flag | Open (Mendeley mmcnjdwt3n) |

## German (BOB), Senger et al. 2024, *Data in Brief*

**How:** each hive has a scale, 5 temperature probes inside, 1 outside probe and a combined T/RH/pressure sensor. Beekeepers report observations in a web app.

**Sensor columns** (from `config.r`):

| Column | Meaning | Unit |
|---|---|---|
| `t_i_1` … `t_i_5` | 5 in-hive temperatures | °C |
| `t_o` | outside temperature | °C |
| `weight_kg` | hive weight | kg |
| `h`, `t`, `p` | humidity, temperature, air pressure of the combined sensor | %, °C, hPa |
| `weight_kg_noOutlier` | weight with jumps > 0.3 kg/min removed (beekeeper manipulations) | kg |
| `weight_delta`, `t_diff_*`, `t_cor_*` | derived: weight change, inside-outside differences, 3-day correlations | |
| `time`, `key` | timestamp, anonymised hive ID | |

**Label columns** added to every row, for each event: `<event>.last`, `<event>.next`, `<event>.last.dif`, `<event>.next.dif` (time since the previous / until the next event), for:
`queencell` (queen cells built), `feeding`, `honey` (harvest), `treatment`, `died`, `swarming`.

**Inspection table** (`wideJune23.csv`): inspection type (complete, lifted cover, tilted cover, visual), impression, attention, flight activity, placidity, Varroa, notes, rounded GPS position.

**Cleaning:** weight outside −50…150 kg, RH outside 0–100 %, temperatures outside −40…85 °C set to missing.

**Folders:** per year (`2019`…`2022`) × raw/preprocessed × minute/hour/day, plus event subsets `swarming`, `not_swarming`, `died`, `not_died`.

## MSPB and MSPB 2.0 (Zhu et al. 2024; Abdollahi et al.), Nectar Technologies hubs

**Sensor columns** (CSV header): `published_at, temperature, humidity, tag_number, beehub_name, geolocation, hive_power, lat, long, date, time`, 16 sound bands `hz_122` … `hz_580`, `audio_density, audio_density_ratio, density_variation`.
- `beehub_name` = apiary, `tag_number` = in-hive sensor unit. GPS columns are empty (0,0); apiary positions are in the visit sheet.
- Sound is sent as **features**, not audio.

**MSPB periods:** D1 = 16 Apr–5 Nov 2020 (2 apiaries, 85 tags), D2 = 6 Nov 2020–14 Apr 2021.
**MSPB 2.0 periods:** D3 = 1 Apr–14 Nov 2021 (5 apiaries, 208 tags), D4 = 16 Nov 2021–16 Apr 2022 (2 apiaries, 40 tags), D5–D6 = fall 2022–winter 2023 (**Python pickle, not opened for safety**).

**Labels (Excel):**
- MSPB: visit log, 6 evaluations of frames covered by bees per box, phenotypes (capped/uncapped brood cells, Varroa per 100 bees, defensive and hygienic behaviour, honey production, cluster size and weight before winter).
- MSPB 2.0: 52 hives × 74 columns (queen origin, frames of bees, brood cells, queen cells at 7 dates, hand-measured weight and weight changes between visits, November weight) and an **events calendar** with 55 dated, time-stamped interventions per hive.

**Weather stations (MSPB 2.0, apiaries Côté and Dubuc):** 27 May–4 Nov 2021, every 10 min: solar radiation, temperature, RH, rainfall, wind direction, gust, speed, dew point.

## UFC Brazil (Federal University of Ceará)

**Columns:** `time, id, id_sensor, temperature, humidity, weight, ext_temperature, ext_humidity` (+ `voltage` for stingless-bee hives). Rainfall files: daily values.
**Periods:** hive 2 = 14 Dec 2024–10 Feb 2025, hive 1 = 2 Feb–2 Mar 2025, stingless bees Sep 2025–Mar 2026, rainfall Jan–May 2025 and Sep 2025–Apr 2026.
**Note:** outside sensor faults are stored as 0 instead of missing (142 rows).

## Tucson, Arizona (Kulyukin et al. 2024, *Sensors*), not verified on files

**Recorded:** weight and in-hive temperature every 5 min; 30-s entrance videos every 5 min from 7:00 to 20:55; published as hourly means with bee-traffic counts from three detectors.
**Fields shown in the paper:** hive ID, hour, mean weight, mean temperature, mean traffic counts.
**Periods:** weight 18 Jun–23 Sep 2022, temperature 21 Jun–11 Oct 2022.

## UrBAN (Abdollahi et al. 2025, *Scientific Data*), not verified on files

10 hives in Montréal, 2021–2022: >2000 h raw audio, temperature, humidity; inspections with population, queen condition, Varroa and winter mortality. Files are downloaded through Globus.

## Mapping to the PNR devices

| PNR variable | German | MSPB / 2.0 | UFC | Tucson |
|---|---|---|---|---|
| Brood temperature | `t_i_1..5` | `temperature` | `temperature` | ✅ |
| In-hive humidity | `h` (BME280 between frames, with `t`, `p`) | `humidity` | `humidity` | ❌ |
| Weight | `weight_kg` | ❌ | `weight` | ✅ |
| Outside T / RH (weather station) | `t_o` only (probe hanging at the hive, no RH) | 2.0 weather stations | `ext_*` | ❌ |
| Sound features (researcher node) | ❌ | 16 bands | ❌ | ❌ |
| Event labels | swarming, death, queen cells, feeding, honey, treatment | events calendar, phenotypes | ❌ | ❌ |
