# Hive Node 1: weatherproof enclosure

A 3D-printable, gasket-sealed enclosure for the Hive Node 1 carrier PCB, the RAK4631/RAK19001 and a 2 × 18650 battery pack.
It hangs vertically on the hive stand: cable glands at the bottom (rain runs off), antenna on top.

![closed](renders/01_closed.png)
![exploded](renders/03_exploded.png)

## Files

| File | Use |
|---|---|
| [`output/HiveNode1_enclosure_base.stl`](output/HiveNode1_enclosure_base.stl) / [`.step`](output/HiveNode1_enclosure_base.step) | Printed base (body) |
| [`output/HiveNode1_enclosure_lid.stl`](output/HiveNode1_enclosure_lid.stl) / [`.step`](output/HiveNode1_enclosure_lid.step) | Printed lid |
| [`output/HiveNode1_enclosure_assembly.step`](output/HiveNode1_enclosure_assembly.step) | Full assembly incl. the real KiCad board, for any CAD tool |
| [`enclosure.py`](enclosure.py) | Parametric FreeCAD source (all dimensions at the top) |
| [`render.py`](render.py) | Blender renders in [`renders/`](renders/) |

**Rebuild after changing a dimension:**
```
"%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\freecadcmd.exe" enclosure.py
"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" -b -P render.py
```

## Main dimensions

- **Body:** 134 × 109 × 59 mm (W × H × D, lid included).
  - With screw ears and mounting flanges: 147 × 149 mm.
- **Inside:** 124 × 99 × 52 mm.
- **Walls:** 5 mm side walls, 3 mm floor, 4 mm lid.
- **Weight:** about 222 cm³ (base) + 60 cm³ (lid) of plastic, ≈ 330 g in ASA.

## What is inside (two levels)

| Level | Part | Holding |
|---|---|---|
| Floor | **Battery: 2 × 18650 holder, 1S2P (3.7 V, 5000–7000 mAh)** | Cradle with side rails and end stops. A 20 mm hook-and-loop strap passes through the rail windows over the cells. |
| Floor | **RAK19001 + RAK4631** (60 × 67 mm) | Slides into two grooved rails, so no screws are needed (RAK publishes no hole drawing). Remove the battery to slide it in or out. |
| Top | **Carrier PCB** (120 × 85 mm) | 4 posts, 26 mm high, with M3 heat-set inserts. It covers the battery and RAK level. |

**Fit check:** the real KiCad board (STEP export) was tested against the printed parts in FreeCAD.
- **Collisions:** 0 mm³ overlap between the base or lid and the PCB and its parts, the plug-in modules, the battery or the RAK19001.
- **Battery top → solder leads under the PCB:** 2.1 mm.
- **Tallest part (bq24074 DC jack) → lid:** 4.3 mm.

## Sealing and openings

- **Gasket:** a groove of 2.2 × 1.6 mm all around the rim takes **2 mm silicone cord**. The lid has a 1 mm tongue that compresses it.
- **Lid screws:** 6 × M3 into brass heat-set inserts, in screw ears outside the gasket.
- **Bottom face:**
  - 4 × **PG7 cable glands** (Ø12.7 holes) under the terminal blocks: solar, cable A (hive), cable B (outside sensor), cable C (load cells).
  - A **rain hood** over the glands.
- **Right wall:** **M12 pressure-equalising membrane vent**. It stops the box from "breathing" moist air through the gasket during day/night temperature swings, which is the main cause of condensation in outdoor boxes.
- **Top face:** **RP-SMA bulkhead** (Ø6.6) for the 868 MHz antenna, and an embossed "UP" arrow.
- **Lid:**
  - 3 × Ø3.3 holes for **3 mm acrylic light pipes** above the TX / JOIN / ERR LEDs.
  - Engraved logo and "HIVE NODE 1 · SMART BEEHIVE MONITOR · PNR 2023".
- **Back:** two flanges with 4 slots (6 × 12 mm) for M5 screws or U-bolts on the hive stand.

## Printing

| Setting | Value |
|---|---|
| Material | **ASA** (best for sun/UV and heat in Djelfa). PETG works if painted. Avoid PLA, which softens in the sun. |
| Colour | **White or light grey**, to keep the box cool. |
| Layer / walls | 0.2 mm, **5 perimeters**, 6 top/bottom layers (watertight walls) |
| Infill | 30–40 % gyroid |
| Base orientation | Floor on the bed, open side up. Supports only under the rain hood and the flanges' slot ends. |
| Lid orientation | Top face down on the bed (smooth outer face); the engraving prints fine. |

Printed parts are not certified IP67 out of the printer. For a reliable seal:
- **Water test:** dunk the closed box (no electronics inside) for 30 minutes before first use.
- **Leaks:** if it leaks, coat the inside with a thin layer of epoxy or conformal varnish.

## Extra hardware (not in the PNR list unless noted)

| Qty | Part |
|---|---|
| 10 | M3 brass heat-set inserts (Ø4.0 mm hole, ≤ 8 mm long): 6 for the lid, 4 for the PCB posts |
| 6 | M3 × 10 stainless socket screws (lid) |
| 4 | M3 × 6 screws (PCB) |
| 0.5 m | 2 mm silicone cord (gasket) |
| 4 | PG7 cable glands (**PNR item 12**) |
| 1 | M12 × 1.5 membrane vent (ePTFE, IP68) |
| 1 | RP-SMA bulkhead pigtail (**PNR item 10**) + 868 MHz antenna (**item 9**) |
| 1 | 2 × 18650 parallel holder + 2 identical protected 18650 cells (**item 22/23**), with a JST-PH lead |
| 3 | 3 mm clear acrylic rod, 25 mm long (light pipes) |
| 1 | 20 mm hook-and-loop strap, 200 mm |
| 4 | M5 screws or 2 U-bolts for the hive stand |

## Assembly

1. Melt in the 10 heat-set inserts with a soldering iron at about 220 °C.
2. Fit the PG7 glands (lock-nuts inside), the vent and the RP-SMA bulkhead.
3. Slide the RAK19001 + RAK4631 into the floor rails from the left. Connect the U.FL pigtail to the RAK4631 **LoRa** port.
4. Place the battery holder in its cradle and strap it. Plug the battery into one of the MAX17048 JST ports.
5. Connect the ribbon cable from the carrier's 2×9 header to the RAK19001. Screw the carrier onto its posts.
6. Pass the cables through the glands into the terminal blocks, then tighten the glands.
7. Press the silicone cord into the groove (join the ends with a drop of silicone glue). Push the light pipes into the lid and close it with the 6 M3 screws, tightening crosswise.

## To verify before printing

- **Battery holder size:** the cradle is sized for a 77 × 41 × 21 mm holder. If yours differs, change `BATT` in `enclosure.py` and rebuild.
- **RAK19001 thickness:** the rails assume a 1.6 mm PCB and 1 mm edge engagement on the 60 mm sides. Check that the board has no parts within 1 mm of those edges.
- **Glands:** PG7 thread Ø12.5 mm (hole 12.7 mm). Check your glands; some "PG7" glands are M12.
