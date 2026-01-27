import requests
import pandas as pd
import numpy as np
import datetime as dt
import json
from pathlib import Path
import global_vars

# global_vars.init
url = "https://my.meteoblue.com/packages/basic-1h_basic-day"
params = {
    "apikey": global_vars.VARS["api_key"],
    "lat": 50.5516,
    "lon": 9.67518,
    "asl": 265,
    "format": "json"
}

def fetch_data(force_refresh=False):
    """
    Fetch data for the current location in params
    force_refresh: if True, fetch new data even if cached file exists
    """
    current_date = str(dt.date.today())
    
    # Create unique filename based on location
    lat_str = f"{params['lat']:.4f}".replace('.', '_')
    lon_str = f"{params['lon']:.4f}".replace('.', '_')
    filename = f"meteoblue_raw_{current_date}_lat{lat_str}_lon{lon_str}.json"
    path = Path(filename)
    
    if path.is_file() and not force_refresh:
        print(f"Data already fetched for today at this location: {filename}")
        return filename
    else:
        print(f"Fetching weather data for Lat: {params['lat']:.4f}, Lon: {params['lon']:.4f}")
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            with open(filename, "w") as f:
                json.dump(data, f, indent=2)
            
            print(f"âœ“ Data saved to: {filename}")
            return filename
        except Exception as e:
            print(f"âœ— Error fetching data: {e}")
            # Return the most recent file if fetch fails
            return f"meteoblue_raw_{current_date}.json"


def update_location_from_terrain(lat, lon, altitude=None):
    """
    Update the API location parameters based on terrain selection
    
    Args:
        lat (float): Latitude from terrain data
        lon (float): Longitude from terrain data
        altitude (int, optional): Altitude in meters
    
    Returns:
        str: Filename of the data file for this location
    """
    if lat is not None and lon is not None:
        params['lat'] = lat
        params['lon'] = lon
        if altitude is not None:
            params['asl'] = altitude
        
        print(f"\nâœ“ API location updated from terrain:")
        print(f"  Latitude: {lat:.6f}Â°")
        print(f"  Longitude: {lon:.6f}Â°")
        print(f"  Altitude: {params['asl']}m\n")
        
        # Fetch data for new location
        return fetch_data(force_refresh=True)
    return None


def get_current_location():
    """Returns current lat/lon being used by the API"""
    return {
        'lat': params['lat'],
        'lon': params['lon'],
        'asl': params['asl']
    }


def get_location_key():
    """Returns a unique key for the current location"""
    return f"lat{params['lat']:.4f}_lon{params['lon']:.4f}"