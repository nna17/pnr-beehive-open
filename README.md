# PNR BeeHive Open: open hardware for a hardware-independent beehive recording protocol

This repository accompanies the article

> N. A. Nouri, *A hardware-independent recording protocol for interoperable precision beekeeping data: cross-climate
> evaluation and open-hardware LoRaWAN devices*, submitted to Computers and Electronics in Agriculture.

It contains the open hardware designs of the three devices of the reference implementation (schematics, circuit
boards and enclosure) and the scripts that produced the results of the article. The firmware and the cloud platform
are under active development and are not part of this release.

The work was carried out at the University of Djelfa (Algeria) within the 2023 National Research Programme (PNR 2023)
of the DGRSDT, project *Système connecté intelligent pour la surveillance des ruches d'abeilles*.

## The idea

Colony data become comparable when they are **recorded the same way**, not when they are produced by the same device.
The protocol (article, Section 3) fixes what is recorded inside and outside the hive, where, how often, in which
format and with which quality information, in eight requirements (R1–R8) and fifteen implementation rules (I1–I15).
Any device that follows the rules conforms. The devices in this repository show that the standard can be met at low
cost and low energy use in apiaries without grid power or internet.

## The devices

| Device | Deployment | Main sensors | Protocol level |
|---|---|---|---|
| Beekeeper Node | one per hive | SHT31 temperature and humidity, DS18B20, four 50 kg load cells + HX711, LIS3DH tilt and vibration, lid switch, MAX17048 battery gauge, BH1750 light | Core (hive) |
| Research Node | one per hive (research apiaries) | Beekeeper Node concepts with SHT35, NAU7802, LIS2DW12; I²S microphone, infrared entrance counter, SCD41 CO₂, BME688, optional GNSS | Extended |
| Apiary Weather Station | one per apiary | SHT35 in a radiation shield, BMP390, RG-15 rain gauge, wind speed and direction, VEML7700; optional particulate, soil and leaf-wetness probes | Core (outside) and Station |

All three are built on the RAK4631 WisBlock core (nRF52840 + SX1262) on a RAK19001 base board, are solar powered,
and communicate over LoRaWAN (EU868) through one RAK7268CV2 LTE gateway per apiary.

## Repository layout

```
hardware/
  beekeeper-node/     KiCad project, schematic PDF, renders, board generators, FreeCAD enclosure (STEP, STL)
  research-node/      KiCad project, schematic PDF, renders, board generators
  weather-station/    KiCad project, schematic PDF, renders, board generators
analysis/             scripts that produce the results of the article
results/              outputs of the analysis scripts (Markdown tables)
docs/                 dataset descriptions, mapping of the datasets onto the protocol, component price sources
```

## Building the hardware

* **Boards.** Open `hardware/<device>/hardware/kicad/*.kicad_pro` in KiCad 10 or later. Schematic PDFs and renders are
  included for viewing without KiCad. All three boards pass the KiCad electrical and design-rule checks.
* **Enclosure.** `hardware/beekeeper-node/hardware/enclosure/output/` holds the STEP and STL files; `enclosure.py`
  regenerates them in FreeCAD.
* **Components.** `hardware/beekeeper-node/README.md` gives the power chain, pin assignment, wiring and mechanical
  placement; `docs/COST_SOURCES.md` gives the price sources of the cost table in the article.

## Reproducing the analysis

The public datasets are not redistributed here. Download them from their sources into `raw/` (ignored by git):

* German citizen-science dataset (Senger et al., Zenodo 10407693). `analysis/remote_zip.py` extracts only the hourly
  files and inspection records from the remote archive.
* MSPB (Zhu et al., 2024) and MSPB 2.0 (Zenodo).
* UFC Brazil dataset (Zenodo).

The header of each script gives the folder it reads under `raw/`; `docs/DATASETS.md` describes the datasets and
`docs/FRAMEWORK_MAPPING.md` the mapping of every dataset onto the protocol. Run the scripts in numerical order with
Python 3.11+ (pandas, numpy, matplotlib); each writes its tables to `results/`. `05_schedule_budget.py` needs no data.

## Licence

Released under the MIT licence (see `LICENSE`), so that anyone can build, adapt or improve the devices, including
commercially, as long as the copyright notice is kept.

## Citation

If you use the protocol, the hardware or the scripts, please cite the article (see `CITATION.cff`).
