"""Cross-climate pattern analysis of open beehive datasets (MSPB Canada, UFC Brazil).

Questions:
  P1  Thermal homeostasis: how much of the outside daily swing reaches the hive?
  P2  Regulation curve: in-hive temperature as a function of outside temperature.
  P3  Humidity regulation: same for relative humidity.
  P4  Weight diurnal cycle (UFC only, the only open set with weight here).
  P5  Hives of the same apiary move together (basis for neighbour comparison).
  P6  Sensor faults found in the raw data.
  P7  Can a free weather archive (Open-Meteo) replace an on-site outside sensor?
Outputs: ../results/*.png and ../results/summary.md
"""
import json
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW, OUT = BASE / "raw", BASE / "results"
OUT.mkdir(exist_ok=True)
CACHE = BASE / "raw" / "weather"
CACHE.mkdir(exist_ok=True)
lines = []


def log(s=""):
    print(s)
    lines.append(s)


def openmeteo(name, lat, lon, start, end, tz):
    f = CACHE / f"{name}.json"
    if not f.exists():
        url = ("https://archive-api.open-meteo.com/v1/archive?"
               f"latitude={lat}&longitude={lon}&start_date={start}&end_date={end}"
               f"&hourly=temperature_2m,relative_humidity_2m&timezone={tz.replace('/', '%2F')}")
        f.write_bytes(urllib.request.urlopen(url, timeout=120).read())
    j = json.loads(f.read_text())["hourly"]
    w = pd.DataFrame({"t": pd.to_datetime(j["time"]), "t_out": j["temperature_2m"], "rh_out": j["relative_humidity_2m"]})
    return w.set_index("t")


# ---------------------------------------------------------------- load
def load_mspb():
    parts = []
    for name in ("D1", "D2"):
        df = pd.read_csv(RAW / "mspb" / f"{name}_sensor_data.csv",
                         usecols=["published_at", "temperature", "humidity", "beehub_name", "tag_number"])
        parts.append(df)
    df = pd.concat(parts)
    df["t"] = pd.to_datetime(df["published_at"], utc=True, format="mixed").dt.tz_convert("America/Toronto").dt.tz_localize(None)
    df = df.rename(columns={"temperature": "t_in", "humidity": "rh_in", "beehub_name": "apiary", "tag_number": "hive"})
    return df[["t", "apiary", "hive", "t_in", "rh_in"]]


def load_ufc():
    parts = []
    for f, hive in (("dadosColmeia1Apis.csv", "UFC-1"), ("dadosColmeia2Apis.csv", "UFC-2")):
        d = pd.read_csv(RAW / "ufc_brazil" / f)
        d["t"] = pd.to_datetime(d["time"], format="mixed")
        d["hive"], d["apiary"] = hive, "UFC"
        parts.append(d.rename(columns={"temperature": "t_in", "humidity": "rh_in", "ext_temperature": "t_out_site",
                                       "ext_humidity": "rh_out_site"}))
    return pd.concat(parts)[["t", "apiary", "hive", "t_in", "rh_in", "weight", "t_out_site", "rh_out_site"]]


mspb, ufc = load_mspb(), load_ufc()

# ---------------------------------------------------------------- P6 faults (before cleaning)
log("# Cross-climate patterns in open beehive datasets\n")
log("## P6 Sensor faults in the raw data")
f_m = ((mspb.t_in < -40) | (mspb.t_in > 60) | (mspb.rh_in > 100) | (mspb.rh_in <= 0))
f_u_out = (ufc.t_out_site == 0) & (ufc.rh_out_site == 0)
log(f"- MSPB: {f_m.sum():,} of {len(mspb):,} readings physically implausible "
    f"(e.g. {int((mspb.t_in <= -50).sum()):,} at -50 C, {int((mspb.rh_in > 100).sum()):,} with RH > 100 %), "
    f"in {mspb.loc[f_m, 'hive'].nunique()} hives.")
log(f"- UFC: {f_u_out.sum():,} of {len(ufc):,} rows with outside temp and RH both exactly 0 (fault stored as zero).")
mspb = mspb[~f_m]
ufc.loc[f_u_out, ["t_out_site", "rh_out_site"]] = np.nan

# ---------------------------------------------------------------- hourly series + weather
def hourly(df, cols):
    return (df.set_index("t").groupby(["apiary", "hive"])[cols].resample("1h").mean().dropna(how="all").reset_index())


mh = hourly(mspb, ["t_in", "rh_in"])
uh = hourly(ufc, ["t_in", "rh_in", "weight", "t_out_site", "rh_out_site"])
wq = openmeteo("quebec", 46.725, -71.52, "2020-04-16", "2021-04-15", "America/Toronto")
wf = openmeteo("fortaleza", -3.744, -38.577, "2024-12-14", "2025-03-03", "America/Fortaleza")
mh = mh.merge(wq, left_on="t", right_index=True, how="left")
uh = uh.merge(wf, left_on="t", right_index=True, how="left")
mh["season"] = np.where(mh.t.dt.month.isin([5, 6, 7, 8, 9]), "Canada summer (May-Sep)",
                        np.where(mh.t.dt.month.isin([12, 1, 2, 3]), "Canada winter (Dec-Mar)", "Canada transition"))
uh["season"] = "Brazil tropical (Dec-Mar)"

# ---------------------------------------------------------------- P7 remote weather vs site sensor
log("\n## P7 Free weather archive vs on-site outside sensor (UFC)")
ok = uh.dropna(subset=["t_out_site", "t_out"])
for a, b, lab in (("t_out_site", "t_out", "temperature"), ("rh_out_site", "rh_out", "humidity")):
    r = np.corrcoef(ok[a], ok[b])[0, 1]
    bias = (ok[a] - ok[b]).mean()
    mae = (ok[a] - ok[b]).abs().mean()
    log(f"- Outside {lab}: r = {r:.2f}, mean bias (site - archive) = {bias:+.1f}, MAE = {mae:.1f}")

# Brazil has an on-site outside sensor: use it as the outside reference from here on (archive kept for P7 only).
uh["t_out"], uh["rh_out"] = uh["t_out_site"], uh["rh_out_site"]
# MSPB (2020-21) has no outside sensor: its outside reference is the reanalysis archive (see 04_canada_onsite.py
# for the 2021 comparison with on-site weather stations).
mh["season"] = mh["season"].str.replace(")", ", reanalysis outside)", regex=False)
uh["season"] = "Brazil tropical (Dec-Mar, on-site outside)"

# ---------------------------------------------------------------- daily metrics
def daily(h):
    d = h.assign(day=h.t.dt.floor("D")).groupby(["apiary", "hive", "season", "day"]).agg(
        tin_mean=("t_in", "mean"), tin_rng=("t_in", lambda s: s.max() - s.min()),
        tout_mean=("t_out", "mean"), tout_rng=("t_out", lambda s: s.max() - s.min()),
        rhin_rng=("rh_in", lambda s: s.max() - s.min()), rhout_rng=("rh_out", lambda s: s.max() - s.min()),
        n=("t_in", "size")).reset_index()
    return d[d.n >= 20]


dd = pd.concat([daily(mh), daily(uh)])
dd["damp_T"] = dd.tin_rng / dd.tout_rng.replace(0, np.nan)
dd["damp_RH"] = dd.rhin_rng / dd.rhout_rng.replace(0, np.nan)

log("\n## P1 Thermal homeostasis (daily range inside / daily range outside)")
log("| Climate / season | hive-days | in-hive mean T | in-hive daily range | outside daily range | damping ratio (median) |")
log("|---|---|---|---|---|---|")
for s, g in dd.groupby("season"):
    log(f"| {s} | {len(g):,} | {g.tin_mean.median():.1f} C | {g.tin_rng.median():.1f} C | {g.tout_rng.median():.1f} C | "
        f"{g.damp_T.median():.2f} |")

log("\n## P3 Humidity regulation (daily RH range inside / outside)")
for s, g in dd.groupby("season"):
    log(f"- {s}: in-hive RH range {g.rhin_rng.median():.1f} %, outside {g.rhout_rng.median():.1f} %, "
        f"ratio {g.damp_RH.median():.2f}")

# ---------------------------------------------------------------- P2 regulation curve
allh = pd.concat([mh[["season", "t_in", "t_out", "rh_in", "rh_out"]], uh[["season", "t_in", "t_out", "rh_in", "rh_out"]]])
allh = allh[~allh.season.str.startswith("Canada transition")].dropna(subset=["t_in", "t_out"])
bins = np.arange(-35, 41, 2.5)
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
log("\n## P2 Regulation curve: slope of in-hive vs outside temperature (hourly)")
for s, g in allh.groupby("season"):
    c = g.groupby(pd.cut(g.t_out, bins), observed=True).t_in.agg(["median", "size"])
    c = c[c["size"] > 50]
    x = [iv.mid for iv in c.index]
    ax[0].plot(x, c["median"], marker="o", ms=3, label=s)
    slope = np.polyfit(g.t_out, g.t_in, 1)[0]
    log(f"- {s}: slope = {slope:.2f} (0 = fully regulated, 1 = follows outside)")
ax[0].axhspan(34, 36, color="orange", alpha=.15, label="brood optimum 34-36 C")
ax[0].plot([-30, 40], [-30, 40], "k:", lw=.8, label="no regulation (in = out)")
ax[0].set(xlabel="Outside temperature (C)", ylabel="In-hive temperature, median (C)", ylim=(-10, 40),
          title="P2 Thermal regulation curve")
ax[0].legend(fontsize=8)
for s, g in allh.dropna(subset=["rh_in", "rh_out"]).groupby("season"):
    c = g.groupby(pd.cut(g.rh_out, np.arange(10, 101, 5)), observed=True).rh_in.agg(["median", "size"])
    c = c[c["size"] > 50]
    ax[1].plot([iv.mid for iv in c.index], c["median"], marker="o", ms=3, label=s)
ax[1].plot([10, 100], [10, 100], "k:", lw=.8)
ax[1].set(xlabel="Outside RH (%)", ylabel="In-hive RH, median (%)", title="P3 Humidity regulation curve")
ax[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "fig_regulation_curves.png", dpi=150)

# ---------------------------------------------------------------- P1 diurnal profiles
fig, axs = plt.subplots(1, 3, figsize=(14, 3.8), sharey=False)
for ax_, s in zip(axs, ["Canada summer (May-Sep, reanalysis outside)", "Canada winter (Dec-Mar, reanalysis outside)", "Brazil tropical (Dec-Mar, on-site outside)"]):
    h = pd.concat([mh, uh])
    h = h[h.season == s]
    p = h.groupby(h.t.dt.hour)[["t_in", "t_out"]].median()
    q = h.groupby(h.t.dt.hour).t_in.quantile([.25, .75]).unstack()
    ax_.plot(p.index, p.t_in, label="in-hive (median)")
    ax_.fill_between(q.index, q[.25], q[.75], alpha=.25, label="in-hive IQR across hives")
    ax_.plot(p.index, p.t_out, "--", label="outside")
    ax_.set(title=s, xlabel="Local hour", ylabel="Temperature (C)")
axs[0].legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "fig_diurnal_temperature.png", dpi=150)

# ---------------------------------------------------------------- P4 weight diurnal cycle
log("\n## P4 Weight diurnal cycle (UFC, 2 hives)")
w = uh.dropna(subset=["weight"]).copy()
w["day"] = w.t.dt.floor("D")
w["dw"] = w.weight - w.groupby(["hive", "day"]).weight.transform("first")
prof = w.groupby(["hive", w.t.dt.hour]).dw.median().unstack(0)
fig, ax = plt.subplots(figsize=(6.5, 3.8))
for c in prof:
    ax.plot(prof.index, prof[c] * 1000, marker="o", ms=3, label=c)
ax.axhline(0, color="k", lw=.6)
ax.set(xlabel="Local hour", ylabel="Weight change since midnight (g)", title="P4 Daily weight cycle")
ax.legend()
fig.tight_layout()
fig.savefig(OUT / "fig_weight_diurnal.png", dpi=150)
for c in prof:
    s = prof[c] * 1000
    log(f"- {c}: lowest at {int(s.idxmin())} h ({s.min():+.0f} g vs midnight), highest at {int(s.idxmax())} h "
        f"({s.max():+.0f} g); end of day {s.iloc[-1]:+.0f} g")
dw = w.groupby(["hive", "day"]).weight.agg(lambda s: s.iloc[-1] - s.iloc[0])
log(f"- Daily net change: median {dw.median()*1000:+.0f} g, days with |change| > 1 kg: {(dw.abs() > 1).sum()} of {len(dw)}")

# ---------------------------------------------------------------- P5 neighbour coherence
log("\n## P5 Hives of the same apiary move together (MSPB, daily mean in-hive temperature)")
dm = dd[dd.apiary.str.startswith("nectar")]
for ap, g in dm.groupby("apiary"):
    piv = g.pivot_table(index="day", columns="hive", values="tin_mean")
    piv = piv.loc[:, piv.notna().sum() > 60]
    med = piv.median(axis=1)
    r = piv.apply(lambda col: col.corr(med))
    dev = piv.sub(med, axis=0).abs()
    log(f"- {ap}: {piv.shape[1]} sensor units (tags); correlation of each unit with the apiary median: "
        f"median r = {r.median():.2f} (IQR {r.quantile(.25):.2f}-{r.quantile(.75):.2f}); "
        f"unit-days deviating > 3 C from the apiary median: {(dev > 3).sum().sum():,} of {dev.notna().sum().sum():,}")

(OUT / "summary.md").write_text("\n".join(lines), encoding="utf8")
print("\nwritten:", OUT)
