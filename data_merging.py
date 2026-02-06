import requests
import pandas as pd
import numpy as np
import datetime as dt
import json
import data_fetching
from pathlib import Path


def get_current_json_filename():
    #Get the JSON filename for the current location
    current_date = str(dt.date.today())
    lat_str = f"{data_fetching.params['lat']:.4f}".replace('.', '_')
    lon_str = f"{data_fetching.params['lon']:.4f}".replace('.', '_')
    filename = f"meteoblue_raw_{current_date}_lat{lat_str}_lon{lon_str}.json"
    
    if not Path(filename).exists():
        old_filename = f"meteoblue_raw_{current_date}.json"
        if Path(old_filename).exists():
            return old_filename
    
    return filename


def open_collected_data(daily):
    string = "daily" if daily == 1 else "hourly"
    
    json_file = f'wheather_data_{string}_' + data_fetching.get_location_key() + '.json'
    
    if not Path(json_file).exists():
        json_file = f'wheather_data_{string}.json'
    
    try:
        with open(json_file) as wheather_data:
            wheather_data_json_str = wheather_data.read()
        records = [json.loads(line) for line in wheather_data_json_str.splitlines() if line.strip()]
        
        df = pd.DataFrame(records)
        df["timeastimestamp"] = pd.to_datetime(df["time"])
        
        return df
    except FileNotFoundError:
        print(f"Warning: {json_file} not found. Creating empty dataframe.")
        return pd.DataFrame(columns=["time", "timeastimestamp"])


def add_weather_batch_daily(date_of_api_call):
    wheather_dataframe_daily = open_collected_data(1)
    
    json_data = get_json(date_of_api_call)
    
    wheather_dataframe_new = pd.DataFrame.from_dict(json_data["data_day"])
    
    wheather_dataframe_daily = pd.concat([wheather_dataframe_daily, wheather_dataframe_new], ignore_index=True)
    
    wheather_dataframe_daily = wheather_dataframe_daily.drop_duplicates(subset="time", keep="last")
    
    return wheather_dataframe_daily


def add_weather_batch_hourly(date_of_api_call):
    wheather_dataframe_hourly = open_collected_data(0)
    
    json_data = get_json(date_of_api_call)
    
    wheather_dataframe_new = pd.DataFrame.from_dict(json_data["data_1h"])
    
    wheather_dataframe_hourly = pd.concat([wheather_dataframe_hourly, wheather_dataframe_new], ignore_index=True)
    
    wheather_dataframe_hourly = wheather_dataframe_hourly.drop_duplicates(subset="time", keep="last")
    
    return wheather_dataframe_hourly


def get_json(date_of_api_call=None):
    #Get JSON data for current location
    if date_of_api_call is None:
        date_of_api_call = str(dt.date.today())
    
    filename = get_current_json_filename()
    
    try:
        with open(filename) as file:
            new_json_from_api = file.read()
            new_json_from_api = json.loads(new_json_from_api)
            return new_json_from_api
    except FileNotFoundError:
        old_filename = f'meteoblue_raw_{date_of_api_call}.json'
        try:
            with open(old_filename) as file:
                new_json_from_api = file.read()
                new_json_from_api = json.loads(new_json_from_api)
                return new_json_from_api
        except FileNotFoundError:
            print(f"Error: Could not find {filename} or {old_filename}")
            raise


def init_daily_fetch():
    #Initialize and refresh weather data for current location
    data_fetching.fetch_data()
    
    current_date = str(dt.date.today())
    location_key = data_fetching.get_location_key()
    
    updated_wheather_data_daily = add_weather_batch_daily(current_date)
    daily_output_file = f'wheather_data_daily_{location_key}.json'
    updated_wheather_data_daily.to_json(daily_output_file, orient='records', lines=True)
    
    updated_wheather_data_daily.to_json('wheather_data_daily.json', orient='records', lines=True)
    
    updated_wheather_data_hourly = add_weather_batch_hourly(current_date)
    hourly_output_file = f'wheather_data_hourly_{location_key}.json'
    updated_wheather_data_hourly.to_json(hourly_output_file, orient='records', lines=True)
    
    updated_wheather_data_hourly.to_json('wheather_data_hourly.json', orient='records', lines=True)
    
    print(f"Weather data processed for location: {location_key}")


def get_dates_for_hourly():
    df_hourly = open_collected_data(0)
    if df_hourly.empty:
        return []
    
    df_hourly["time"] = pd.to_datetime(df_hourly["time"])
    dates = df_hourly["time"].dt.date.unique()
    dates = sorted(dates)
    return [str(d) for d in dates]


def get_dates_for_daily():
    df_daily = open_collected_data(1)
    if df_daily.empty:
        return []
    
    df_daily["time"] = pd.to_datetime(df_daily["time"])
    
    weeks = df_daily["time"].dt.to_period("W").unique()
    
    weeks = sorted(weeks)
    print(weeks)
    return [str(w) for w in weeks]