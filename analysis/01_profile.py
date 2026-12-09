"""Quick profile of the open datasets: hives, time span, sampling interval, value ranges."""
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "raw"

for name in ("D1", "D2"):
    df = pd.read_csv(RAW / "mspb" / f"{name}_sensor_data.csv",
                     usecols=["published_at", "temperature", "humidity", "beehub_name", "tag_number"])
    df["t"] = pd.to_datetime(df["published_at"], utc=True, format="mixed")
    g = df.groupby("beehub_name")
    print(f"\nMSPB {name}: {len(df):,} rows, {df['beehub_name'].nunique()} hubs, "
          f"{df['tag_number'].nunique()} tags, {df.t.min():%Y-%m-%d} -> {df.t.max():%Y-%m-%d}")
    print("  median interval (min):", g["t"].apply(lambda s: s.sort_values().diff().median().total_seconds() / 60).median())
    print("  rows per hub: min %d median %d max %d" % (g.size().min(), g.size().median(), g.size().max()))
    print(df[["temperature", "humidity"]].describe().round(2).T.to_string())

for f in ("dadosColmeia1Apis.csv", "dadosColmeia2Apis.csv"):
    df = pd.read_csv(RAW / "ufc_brazil" / f)
    df["t"] = pd.to_datetime(df["time"], format="mixed")
    print(f"\nUFC {f}: {len(df):,} rows, sensors {sorted(df.id_sensor.unique())}, "
          f"{df.t.min():%Y-%m-%d} -> {df.t.max():%Y-%m-%d}, "
          f"median interval {df.t.sort_values().diff().median()}")
    print(df[["temperature", "humidity", "weight", "ext_temperature", "ext_humidity"]].describe().round(2).T.to_string())
