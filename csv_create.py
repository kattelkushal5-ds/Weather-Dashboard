import json
import pandas as pd
from pathlib import Path

# CONFIG
RAW_FILE = "meteoblue_raw.json"
OUT_DIR = Path("data")
OUT_DIR.mkdir(exist_ok=True)

# LOAD RAW DATA
with open(RAW_FILE, "r") as f:
    data = json.load(f)

# 1 DAILY CLEAN CSV

df_daily = pd.DataFrame(data["data_day"])
df_daily["date"] = pd.to_datetime(df_daily["time"]).dt.date

daily_cols = {
    "date": "date",
    "temperature_min": "temp_min",
    "temperature_max": "temp_max",
    "temperature_mean": "temp_mean",
    "precipitation": "precipitation",
    "windspeed_mean": "windspeed_mean",
    "windspeed_max": "windspeed_max",
    "relativehumidity_mean": "humidity_mean",
    "sealevelpressure_mean": "pressure_mean",
    "uvindex": "uv_index",
    "pictocode": "weather_code",
    "predictability": "predictability",
    "predictability_class": "predictability_class",
}

df_daily_clean = (
    df_daily[list(daily_cols.keys())]
    .rename(columns=daily_cols)
    .sort_values("date")
)

df_daily_clean.to_csv(OUT_DIR / "weather_daily_clean.csv", index=False)

# 2 HOURLY CLEAN CSV
df_hourly = pd.DataFrame(data["data_1h"])
df_hourly["time"] = pd.to_datetime(df_hourly["time"])

hourly_cols = {
    "time": "time",
    "temperature": "temperature",
    "felttemperature": "felt_temperature",
    "precipitation": "precipitation",
    "precipitation_probability": "precip_probability",
    "windspeed": "windspeed",
    "winddirection": "wind_direction",
    "relativehumidity": "humidity",
    "sealevelpressure": "pressure",
    "uvindex": "uv_index",
    "isdaylight": "is_daylight",
    "pictocode": "weather_code",
    "snowfraction": "snow_fraction",
}

df_hourly_clean = (
    df_hourly[list(hourly_cols.keys())]
    .rename(columns=hourly_cols)
    .sort_values("time")
)

df_hourly_clean.to_csv(OUT_DIR / "weather_hourly_clean.csv", index=False)

# ============================================================
# 3 METADATA CSV
# ============================================================

df_meta = pd.DataFrame([data["metadata"]])

meta_cols = {
    "modelrun_updatetime_utc": "modelrun_updatetime_utc",
    "modelrun_utc": "modelrun_utc",
    "name": "location_name",
    "latitude": "latitude",
    "longitude": "longitude",
    "height": "altitude_m",
    "timezone_abbrevation": "timezone",
    "utc_timeoffset": "utc_offset_hours",
    "generation_time_ms": "generation_time_ms",
}

df_meta_clean = df_meta[list(meta_cols.keys())].rename(columns=meta_cols)

df_meta_clean.to_csv(OUT_DIR / "weather_metadata.csv", index=False)

# DONE
print("âœ… Clean CSV files created:")
print(" - data/weather_daily_clean.csv")
print(" - data/weather_hourly_clean.csv")
print(" - data/weather_metadata.csv")