"""Profile MSPB 2.0 D3-D4 (CSV + Excel only; the D5-D6 pickle is deliberately not loaded)."""
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[1] / "raw" / "mspb2" / "D3_D4"

for name in ("D3", "D4"):
    df = pd.read_csv(R / name / f"{name}_sensor_data.csv",
                     usecols=["published_at", "temperature", "humidity", "beehub_name", "tag_number"])
    df["t"] = pd.to_datetime(df.published_at, utc=True, format="mixed")
    print(f"\n{name}: {len(df):,} rows, apiaries {sorted(df.beehub_name.unique())}, {df.tag_number.nunique()} tags, "
          f"{df.t.min():%Y-%m-%d} -> {df.t.max():%Y-%m-%d}")
    print(df[["temperature", "humidity"]].describe().round(2).T.to_string())
    x = pd.ExcelFile(R / name / f"{name}_phenotypic_data.xlsx")
    for s in x.sheet_names:
        p = x.parse(s, header=None, nrows=4)
        print(f"  phenotype sheet '{s}' ({x.parse(s).shape[0]} rows):")
        for row in p.fillna("").astype(str).values.tolist():
            print("     ", " | ".join(v for v in row if v)[:300])

for w in ("Cote_weather.xlsx", "Dubuc_weather.xlsx"):
    x = pd.ExcelFile(R / w)
    for s in x.sheet_names:
        d = x.parse(s)
        print(f"\n{w} / {s}: {d.shape}, columns: {list(d.columns)[:20]}")
        print(d.head(2).to_string()[:600])
