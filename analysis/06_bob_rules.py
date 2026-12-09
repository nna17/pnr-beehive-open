"""Evidence for two protocol rules from the German BeeObserver (BOB) hourly data (Senger et al., 2024).

E1 (requirement R2, sensor position): the five in-hive probes t_i_1..t_i_5 sit in every second frame gap, t_i_3 at
    the centre and t_i_1, t_i_5 at the margins. In the same hives, on the same days and under the same weather, we
    compare the daily damping ratio (daily in-hive range / daily outside range) between positions.
E2 (rule I10, raw values only): swarming events logged by the beekeepers. We compare the largest hourly weight drop
    around each logged swarm in the raw weight and after a device-side exponential filter equivalent to the first
    prototype's (gain K = 0.06 per 15-min reading, i.e. alpha = 1 - 0.94**4 per hour).

Input: raw/bob/hourly/<year>/*.csv (preprocessed hourly files; fetched by remote_zip.py).
Output: ../results/bob_rules.md
"""
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "raw" / "bob" / "hourly"
OUT = BASE / "results"
PROBES = ["t_i_1", "t_i_2", "t_i_3", "t_i_4", "t_i_5"]
lines = []


def log(s=""):
    print(s)
    lines.append(s)


cols = ["time", *PROBES, "t_o", "weight_kg", "key", "swarming.last"]
frames = []
for f in sorted(RAW.glob("*/*.csv")):
    d = pd.read_csv(f, usecols=lambda c: c in cols)
    frames.append(d)
df = pd.concat(frames, ignore_index=True)
df["time"] = pd.to_datetime(df["time"], errors="coerce")
df = df.dropna(subset=["time"]).drop_duplicates(["key", "time"]).sort_values(["key", "time"])
for c in [*PROBES, "t_o"]:
    df.loc[(df[c] < -30) | (df[c] > 60), c] = np.nan
df.loc[(df.weight_kg < -10) | (df.weight_kg > 150), "weight_kg"] = np.nan
log("# Rule evidence from the German BeeObserver hourly data\n")
log(f"Hourly rows: {len(df):,}; sensor kits (colonies): {df.key.nunique()}; "
    f"period {df.time.min():%Y-%m-%d} to {df.time.max():%Y-%m-%d}\n")

# ------------------------------------------------------------------ E1: position and damping
df["day"] = df.time.dt.floor("D")
g = df.groupby(["key", "day"])
agg = {c: ["min", "max", "count", "mean"] for c in [*PROBES, "t_o"]}
d = g.agg(agg)
d.columns = [f"{a}_{b}" for a, b in d.columns]
d = d.reset_index()
ok = (d[[f"{c}_count" for c in [*PROBES, "t_o"]]] >= 20).all(axis=1)
d = d[ok].copy()
d["out_rng"] = d.t_o_max - d.t_o_min
d = d[d.out_rng >= 3]                                  # days with a real outside cycle
for c in PROBES:
    d[f"D_{c}"] = (d[f"{c}_max"] - d[f"{c}_min"]) / d.out_rng
d["month"] = d.day.dt.month
seasons = {"summer (Jun-Aug)": [6, 7, 8], "spring/autumn (Mar-May, Sep-Nov)": [3, 4, 5, 9, 10, 11],
           "winter (Dec-Feb)": [12, 1, 2]}

log("## E1. Damping ratio by probe position (same hives, same days)\n")
log("Median daily damping ratio D = in-hive daily range / outside daily range; centre = t_i_3, margins = t_i_1, t_i_5.\n")
log("| Season | hive-days | hives | t_i_1 (margin) | t_i_2 | t_i_3 (centre) | t_i_4 | t_i_5 (margin) "
    "| margin/centre (paired median) | centre mean T | margin mean T |")
log("|---|---|---|---|---|---|---|---|---|---|---|")
for name, months in seasons.items():
    s = d[d.month.isin(months)]
    med = [s[f"D_{c}"].median() for c in PROBES]
    margin = s[["D_t_i_1", "D_t_i_5"]].mean(axis=1)
    paired = (margin / s["D_t_i_3"].replace(0, np.nan)).median()
    cm = s["t_i_3_mean"].median()
    mm = s[["t_i_1_mean", "t_i_5_mean"]].mean(axis=1).median()
    log(f"| {name} | {len(s):,} | {s.key.nunique()} | " + " | ".join(f"{m:.2f}" for m in med)
        + f" | {paired:.2f} | {cm:.1f} | {mm:.1f} |")

# share of between-hive spread that position alone can produce (summer)
s = d[d.month.isin([6, 7, 8])]
per_hive = s.groupby("key")[["D_t_i_3", "D_t_i_1", "D_t_i_5"]].median().dropna()
per_hive["margin"] = per_hive[["D_t_i_1", "D_t_i_5"]].mean(axis=1)
iqr_centre = per_hive.D_t_i_3.quantile(0.75) - per_hive.D_t_i_3.quantile(0.25)
pos_gap = (per_hive.margin - per_hive.D_t_i_3).median()
frac_higher = (per_hive.margin > per_hive.D_t_i_3).mean()
log(f"\nSummer, per hive ({len(per_hive)} hives): margin damping exceeds centre damping in {100 * frac_higher:.0f} % of "
    f"hives; median within-hive gap margin - centre = {pos_gap:.3f}; between-hive inter-quartile range at the "
    f"centre = {iqr_centre:.3f} (gap / IQR = {pos_gap / iqr_centre:.2f}).\n")

# ------------------------------------------------------------------ E2: device-side smoothing vs swarming
alpha = 1 - 0.94 ** 4
log("## E2. Weight drop at logged swarming events: raw vs device-side smoothing\n")
log(f"Exponential filter per hour alpha = {alpha:.3f} (prototype gain 0.06 per 15-min reading).\n")
# Swarms logged as departed ("Schwarm abgegangen" = yes) in the beekeepers' inspection records. The beekeeper logs a
# swarm after observing it, so the weight drop is searched in the 7 days before the log (and 1 day after).
ins = pd.read_csv(BASE / "raw" / "bob" / "inspections" / "inspections.csv")
sw = ins[ins.translation.astype(str).str.contains("Schwarm abgegangen") & (ins["value"].astype(str) == "1")]
ev = sw[["key", "created_at"]].copy()
ev["t"] = pd.to_datetime(ev["created_at"], errors="coerce")
ev = ev.dropna(subset=["t"]).drop_duplicates(["key", "t"])
rows = []
for _, e in ev.iterrows():
    w = df[(df.key == e.key) & (df.time >= e.t - pd.Timedelta("7D")) & (df.time <= e.t + pd.Timedelta("1D"))]
    w = w.set_index("time").weight_kg.dropna()
    if len(w) < 48:
        continue
    raw_drop = w.diff().min()
    sm = w.ewm(alpha=alpha, adjust=False).mean()
    sm_drop = sm.diff().min()
    if raw_drop < -0.5:                                # a visible swarm step in the raw record
        rows.append((e.key, e.t, raw_drop, sm_drop))
r = pd.DataFrame(rows, columns=["key", "t", "raw", "smoothed"])
if len(r):
    r["kept"] = r.smoothed / r.raw
    log(f"Logged swarms with a raw hourly drop above 0.5 kg in the 7 days before to 1 day after the log: "
        f"{len(r)} (of {len(ev)} logged), in {r.key.nunique()} colonies.\n")
    log(f"- median largest hourly drop, raw: {r.raw.median():.2f} kg (range {r.raw.max():.2f} to {r.raw.min():.2f})")
    log(f"- median largest hourly drop, smoothed on the device: {r.smoothed.median():.2f} kg")
    log(f"- median share of the drop kept after smoothing: {100 * r.kept.median():.0f} % "
        f"(inter-quartile {100 * r.kept.quantile(0.25):.0f}-{100 * r.kept.quantile(0.75):.0f} %)")
    thr = 0.5
    log(f"- events whose smoothed hourly drop still exceeds {thr} kg: {(r.smoothed < -thr).sum()} of {len(r)}")
else:
    log("No logged swarming events with a visible raw drop.")

(OUT / "bob_rules.md").write_text("\n".join(lines), encoding="utf8")
