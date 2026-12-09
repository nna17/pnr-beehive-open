"""Readings, uplinks and LoRa airtime per day of the Hive Node V1 schedule at Djelfa, versus fixed-interval schedules.

Schedule values from Pnr-BeeHive docs (message_flow_and_activity_scheduling.md, sun_cycle_scheduling.md,
messages/telemetry.md). Sunrise/sunset from the NOAA solar equations. LoRa airtime from the Semtech SX1276/SX1262
formula (BW 125 kHz, CR 4/5, 8-symbol preamble, explicit header, CRC on, low-data-rate optimisation at SF11/SF12).
Output: ../results/schedule_budget.md
"""
import math
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "results"
LAT, LON, TZ = 34.67, 3.26, 1.0      # Djelfa, UTC+1 (no daylight saving in Algeria)

# cadence (min) per phase for SHT31, DS18B20, HX711, LIS3DH, MAX17048 and upload interval
CAD = {"night": (30, 60, 60, 30, 120, 60), "pre": (10, 20, 10, 10, 60, 30), "morning": (5, 10, 2, 10, 60, 15),
       "day": (10, 20, 15, 15, 60, 30), "evening": (5, 10, 2, 10, 60, 15), "post": (30, 60, 60, 30, 120, 60)}
NAMES = ("temp/RH", "backup T", "weight", "motion", "battery")
LORAWAN_OVERHEAD = 13      # MHDR 1 + FHDR 7 + FPort 1 + MIC 4
TELEMETRY_FULL = 36        # all V1 groups
TELEMETRY_TYPICAL = 27     # SHT31 + HX711, the most common due set in the ramps


def sun_times(d):
    """Sunrise and sunset in local hours (NOAA)."""
    n = d.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g)
                    - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(math.radians(LAT)) * math.cos(decl))
                                - math.tan(math.radians(LAT)) * math.tan(decl)))
    noon = 720 - 4 * LON - eqt + 60 * TZ
    return (noon - 4 * ha) / 60, (noon + 4 * ha) / 60


def phase_minutes(sr, ss):
    """Minutes per phase following sun_cycle_scheduling.md (V1 mapping)."""
    sr, ss = sr * 60, ss * 60
    p = {"pre": 60, "morning": 120, "day": max(0, (ss - 120) - (sr + 120)), "evening": 120, "post": 60}
    if ss - sr < 240:      # short day: no active-day phase, ramps dominate
        p["day"] = 0
        p["morning"] = p["evening"] = (ss - sr) / 2
    p["night"] = 1440 - sum(p.values())
    return p


def airtime_ms(app_bytes, sf, bw=125e3, cr=1, preamble=8):
    pl = app_bytes + LORAWAN_OVERHEAD
    tsym = (2 ** sf) / bw
    de = 1 if sf >= 11 else 0
    n = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16) / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return ((preamble + 4.25) + n) * tsym * 1000


lines = []
log = lambda s="": (print(s), lines.append(s))
log("# Hive Node V1 schedule budget at Djelfa (34.67 N, 3.26 E, UTC+1)\n")
for label, d in (("Summer solstice", date(2026, 6, 21)), ("Winter solstice", date(2026, 12, 21))):
    sr, ss = sun_times(d)
    pm = phase_minutes(sr, ss)
    reads = [sum(pm[p] / CAD[p][i] for p in pm) for i in range(5)]
    ups = sum(pm[p] / CAD[p][5] for p in pm)
    log(f"## {label}: sunrise {int(sr)}:{int(sr % 1 * 60):02d}, sunset {int(ss)}:{int(ss % 1 * 60):02d}")
    log("| | " + " | ".join(NAMES) + " | uplinks |")
    log("|---|" + "---|" * 6)
    log("| Activity-aware V1 | " + " | ".join(f"{r:.0f}" for r in reads) + f" | {ups:.0f} |")
    log("| Fixed 5 min, upload 15 min | " + " | ".join("288" for _ in NAMES) + " | 96 |")
    log("| Fixed 2 min (ramp rate all day), upload 15 min | " + " | ".join("720" for _ in NAMES) + " | 96 |")
    log(f"Weight readings in the morning + evening ramps: activity-aware {(pm['morning'] + pm['evening']) / 2:.0f}, "
        f"fixed 5 min {(pm['morning'] + pm['evening']) / 5:.0f}\n")

log("## LoRa airtime per uplink (EU868, BW125, CR4/5)")
log("| SF | 27-byte telemetry (ms) | 36-byte telemetry (ms) | 22-byte alert (ms) |")
log("|---|---|---|---|")
for sf in range(7, 13):
    log(f"| {sf} | {airtime_ms(TELEMETRY_TYPICAL, sf):.0f} | {airtime_ms(TELEMETRY_FULL, sf):.0f} | {airtime_ms(22, sf):.0f} |")

log("\n## Daily airtime and duty cycle (36-byte telemetry, summer solstice)")
sr, ss = sun_times(date(2026, 6, 21))
ups = sum(v / CAD[p][5] for p, v in phase_minutes(sr, ss).items())
log("| SF | activity-aware: s/day | duty cycle | fixed 15-min upload: s/day | duty cycle |")
log("|---|---|---|---|---|")
for sf in (7, 9, 10, 12):
    a = airtime_ms(TELEMETRY_FULL, sf) / 1000
    log(f"| {sf} | {ups * a:.1f} | {ups * a / 864:.3f} % | {96 * a:.1f} | {96 * a / 864:.3f} % |")

# Fleet collisions at one gateway (pure-ALOHA overlap, 15-min upload slot of the ramps, 8 EU868 channels).
# Synchronised fleet: every node sends at the same slot boundary -> all frames overlap.
# Spread fleet (FNV-1a offset over 900 s + per-frame jitter): send times ~uniform over the slot,
# a frame is lost if another frame on the same channel starts within +-airtime.
log("\n## Probability that a telemetry frame overlaps another (15-min slot, 36-byte frame)")
log("| hives per gateway | SF | synchronised | spread, 1 channel | spread, 8 channels |")
log("|---|---|---|---|---|")
for n in (10, 50, 100):
    for sf in (7, 9, 12):
        a = airtime_ms(TELEMETRY_FULL, sf) / 1000
        p1 = 1 - (1 - 2 * a / 900) ** (n - 1)
        p8 = 1 - (1 - 2 * a / 900 / 8) ** (n - 1)
        log(f"| {n} | {sf} | 100 % | {100 * p1:.1f} % | {100 * p8:.2f} % |")
(OUT / "schedule_budget.md").write_text("\n".join(lines), encoding="utf8")
