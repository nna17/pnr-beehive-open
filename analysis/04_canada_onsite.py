"""Canada with ON-SITE weather stations (MSPB 2.0, D3 = 2021 season) and the effect of using a reanalysis instead.

Apiary hubs in 2021 (from the hub GPS columns and the events calendar): nectar-bh126 and nectar-bh178 = Cote
(46.742, -71.475), nectar-bh149 = Dubuc (46.707, -71.576). Stations: 27 May - 4 Nov 2021, 10 min.
Output: ../results/canada_onsite.md
"""
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
R = BASE / "raw" / "mspb2" / "D3_D4"
OUT = BASE / "results"
lines = []


def log(s=""):
    print(s)
    lines.append(s)


def station(file, tcol):
    d = pd.read_excel(R / file).iloc[2:]
    d = d.rename(columns={d.columns[0]: "t", tcol: "t_out", "RH (%)": "rh_out"})
    d["t"] = pd.to_datetime(d["t"], errors="coerce")
    for c in ("t_out", "rh_out"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=["t"]).set_index("t")[["t_out", "rh_out"]]
    return d.resample("1h").mean()


# Cote has one temperature column (TMP); Dubuc has TMPA and TMP, use TMP for consistency.
cote = station("Cote_weather.xlsx", "Temperature (*C)")
st = {"nectar-bh126": cote, "nectar-bh178": cote,
      "nectar-bh149": station("Dubuc_weather.xlsx", "Temperature (*C).1")}

s = pd.read_csv(R / "D3" / "D3_sensor_data.csv", usecols=["published_at", "temperature", "humidity", "beehub_name", "tag_number"])
s["t"] = pd.to_datetime(s.published_at, utc=True, format="mixed").dt.tz_convert("America/Toronto").dt.tz_localize(None)
s = s[s.beehub_name.isin(st)]
s = s[(s.temperature > -40) & (s.temperature < 60) & (s.humidity > 0) & (s.humidity <= 100)]
h = (s.set_index("t").groupby(["beehub_name", "tag_number"])[["temperature", "humidity"]]
     .resample("1h").mean().dropna().reset_index()
     .rename(columns={"temperature": "t_in", "humidity": "rh_in", "beehub_name": "apiary", "tag_number": "unit"}))

# Station clock check: the hour of the median daily maximum should be mid-afternoon in local time.
for ap, w in st.items():
    log(f"{ap} station: {w.index.min():%Y-%m-%d} -> {w.index.max():%Y-%m-%d}, hour of max outside T (median): "
        f"{int(w.groupby(w.index.date).t_out.idxmax().dropna().map(lambda x: x.hour).median())} h")

# Reanalysis at the same coordinates for the same period, to quantify its effect.
f = BASE / "raw" / "weather" / "quebec_2021.json"
if not f.exists():
    url = ("https://archive-api.open-meteo.com/v1/archive?latitude=46.725&longitude=-71.52&start_date=2021-05-27"
           "&end_date=2021-11-04&hourly=temperature_2m,relative_humidity_2m&timezone=America%2FToronto")
    f.write_bytes(urllib.request.urlopen(url, timeout=120).read())
j = json.loads(f.read_text())["hourly"]
om = pd.DataFrame({"t": pd.to_datetime(j["time"]), "t_om": j["temperature_2m"], "rh_om": j["relative_humidity_2m"]}).set_index("t")

parts = []
for ap, w in st.items():
    x = h[h.apiary == ap].merge(w, left_on="t", right_index=True).merge(om, left_on="t", right_index=True)
    parts.append(x)
x = pd.concat(parts)
x = x[x.t.dt.month.isin([6, 7, 8, 9])]  # summer with brood, as in the 2020 analysis

log("\n## Reanalysis vs on-site station (hourly, Jun-Sep 2021)")
w = x.drop_duplicates(["apiary", "t"])
for a, b, lab in (("t_out", "t_om", "temperature"), ("rh_out", "rh_om", "humidity")):
    ok = w.dropna(subset=[a, b])
    log(f"- {lab}: r = {np.corrcoef(ok[a], ok[b])[0, 1]:.2f}, MAE = {(ok[a] - ok[b]).abs().mean():.1f}")


def daily(df, tout, rhout):
    g = df.assign(day=df.t.dt.floor("D")).groupby(["apiary", "unit", "day"])
    d = g.agg(tin_mean=("t_in", "mean"), tin_rng=("t_in", lambda v: v.max() - v.min()),
              tout_rng=(tout, lambda v: v.max() - v.min()), rhin_rng=("rh_in", lambda v: v.max() - v.min()),
              rhout_rng=(rhout, lambda v: v.max() - v.min()), n=("t_in", "size")).reset_index()
    d = d[(d.n >= 20) & (d.tin_mean > 30)]  # days with active brood regulation at the sensor
    return d


log("\n## Canada summer 2021 (Jun-Sep), units with brood-level temperature (daily mean > 30 C)")
log("| Outside reference | unit-days | in-hive daily range | outside daily range | damping T | RH ratio | slope |")
log("|---|---|---|---|---|---|---|")
for lab, tc, rc in (("on-site station", "t_out", "rh_out"), ("reanalysis", "t_om", "rh_om")):
    d = daily(x, tc, rc)
    dT = (d.tin_rng / d.tout_rng.replace(0, np.nan)).median()
    dR = (d.rhin_rng / d.rhout_rng.replace(0, np.nan)).median()
    hot = x.merge(d[["apiary", "unit", "day"]], left_on=["apiary", "unit", x.t.dt.floor("D")],
                  right_on=["apiary", "unit", "day"])
    ok = hot.dropna(subset=["t_in", tc])
    slope = np.polyfit(ok[tc], ok.t_in, 1)[0]
    log(f"| {lab} | {len(d):,} | {d.tin_rng.median():.1f} C | {d.tout_rng.median():.1f} C | {dT:.2f} | {dR:.2f} | {slope:.2f} |")

log(f"\nSensor units: {x.unit.nunique()} tags in {x.apiary.nunique()} apiaries")
(OUT / "canada_onsite.md").write_text("\n".join(lines), encoding="utf8")
