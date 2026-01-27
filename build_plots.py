import plotly.express as px
import polars as pl
import data_merging
import pandas as pd
from datetime import date, time, datetime

# REMOVED: Global data loading (was loading at import time)
# df_daily_data = data_merging.open_collected_data(1)
# df_hourly_data = data_merging.open_collected_data(0)

# Function to get fresh data
def get_data(data_type):
    """
    Get fresh data each time (reloads from disk)
    data_type: 0 for hourly, 1 for daily
    """
    return data_merging.open_collected_data(data_type)


def plot_temp_graph(period: str, content_type: str):
    
    if content_type == "daily":
        # Load fresh daily data
        df_daily_data = get_data(1)
        
        start_str, end_str = period.split("/")
        start = pd.to_datetime(start_str)
        end = pd.to_datetime(end_str)
        mask = (df_daily_data["timeastimestamp"] >= start) & (df_daily_data["timeastimestamp"] <= end)

        df_filtered = df_daily_data[mask]

        fig = px.line(
            df_filtered,
            x="time",
            y=["temperature_mean", "felttemperature_mean"],
            title="Show Temperature in Â°C",
            labels={
                "time": "time",
                "temperature_instant": "temperature_instant",
            },
            height=550,
        )
        
    elif content_type == "hourly":
        # Load fresh hourly data
        df_hourly_data = get_data(0)
        
        d = datetime.strptime(period, "%Y-%m-%d").date()

        start_dt = datetime.combine(d, time(0, 0))
        end_dt   = datetime.combine(d, time(23, 0))
        mask = (df_hourly_data["timeastimestamp"] >= start_dt) & (df_hourly_data["timeastimestamp"] <= end_dt)

        df_filtered = df_hourly_data[mask]

        fig = px.line(
            df_filtered,
            x="time",
            y=["temperature","felttemperature"],
            title="Show Temperature in Â°C",
            labels={
                "time": "time",
                "temperature": "temperature",
            },
            height=550,
        )
        
    return fig


def plot_rain_graph(period: str, content_type: str):
    
    if content_type == "daily":
        # Load fresh daily data
        df_daily_data = get_data(1)
        
        start_str, end_str = period.split("/")
        start = pd.to_datetime(start_str)
        end = pd.to_datetime(end_str)
        mask = (df_daily_data["timeastimestamp"] >= start) & (df_daily_data["timeastimestamp"] <= end)

        df_filtered = df_daily_data[mask]

        df_filtered["snow"] = df_filtered["snowfraction"] * df_filtered["precipitation"] * 7
        df_filtered["rain"] = df_filtered["precipitation"] - df_filtered["snowfraction"] * df_filtered["precipitation"]

        fig = px.bar(
            df_filtered,
            x="time",
            y=["snow","rain"],
            title="Show Rain and Snow in mm",
            labels={
                "time": "time",
                "temperature_instant": "temperature_instant",
            },
            height=550,
        )
        
    elif content_type == "hourly":
        # Load fresh hourly data
        df_hourly_data = get_data(0)
        
        d = datetime.strptime(period, "%Y-%m-%d").date()

        start_dt = datetime.combine(d, time(0, 0))
        end_dt   = datetime.combine(d, time(23, 0))
        mask = (df_hourly_data["timeastimestamp"] >= start_dt) & (df_hourly_data["timeastimestamp"] <= end_dt)

        df_filtered = df_hourly_data[mask]

        df_filtered["snow"] = df_filtered["snowfraction"] * df_filtered["precipitation"] * 7
        df_filtered["rain"] = df_filtered["precipitation"] - df_filtered["snowfraction"] * df_filtered["precipitation"]

        fig = px.bar(
            df_filtered,
            x="time",
            y=["snow","rain"],
            title="Show Rain and Snow in mm",
            labels={
                "time": "time",
                "temperature_instant": "temperature_instant",
            },
            height=550,
        )
        
    return fig