"""
Diagnostic script to test if location updates are working
Run this to verify the data flow
"""

import global_vars
import subfile
global_vars.init()
subfile.define("")

import data_fetching as api
import data_merging
from pathlib import Path

print("="*70)
print("TESTING LOCATION UPDATE MECHANISM")
print("="*70)

# Test 1: Initial location
print("\n1. INITIAL LOCATION:")
print(f"   Lat: {api.params['lat']}")
print(f"   Lon: {api.params['lon']}")
print(f"   Location Key: {api.get_location_key()}")

# Test 2: Fetch initial data
print("\n2. FETCHING INITIAL DATA:")
api.fetch_data()
data_merging.init_daily_fetch()

# List files created
print("\n3. FILES CREATED:")
location_key = api.get_location_key()
files_to_check = [
    f"meteoblue_raw_2026-01-26_lat{api.params['lat']:.4f}_lon{api.params['lon']:.4f}.json".replace('.', '_'),
    f"wheather_data_daily_{location_key}.json",
    f"wheather_data_hourly_{location_key}.json",
]

for file in files_to_check:
    exists = "✓" if Path(file).exists() else "✗"
    print(f"   {exists} {file}")

# Test 3: Change location
print("\n4. CHANGING LOCATION:")
new_lat = 50.6234
new_lon = 9.7123
print(f"   New Lat: {new_lat}")
print(f"   New Lon: {new_lon}")

api.update_location_from_terrain(new_lat, new_lon)
data_merging.init_daily_fetch()

# Test 4: Verify new location
print("\n5. NEW LOCATION:")
print(f"   Lat: {api.params['lat']}")
print(f"   Lon: {api.params['lon']}")
print(f"   Location Key: {api.get_location_key()}")

# Test 5: Check new files
print("\n6. NEW FILES CREATED:")
new_location_key = api.get_location_key()
new_files = [
    f"meteoblue_raw_2026-01-26_lat{api.params['lat']:.4f}_lon{api.params['lon']:.4f}.json".replace('.', '_'),
    f"wheather_data_daily_{new_location_key}.json",
    f"wheather_data_hourly_{new_location_key}.json",
]

for file in new_files:
    exists = "✓" if Path(file).exists() else "✗"
    print(f"   {exists} {file}")

# Test 6: Load data
print("\n7. LOADING DATA:")
try:
    df_daily = data_merging.open_collected_data(1)
    print(f"   ✓ Daily data loaded: {len(df_daily)} rows")
    
    df_hourly = data_merging.open_collected_data(0)
    print(f"   ✓ Hourly data loaded: {len(df_hourly)} rows")
    
    dates = data_merging.get_dates_for_daily()
    print(f"   ✓ Available periods: {len(dates)}")
    if dates:
        print(f"   First period: {dates[0]}")
        print(f"   Last period: {dates[-1]}")
    
except Exception as e:
    print(f"   ✗ Error loading data: {e}")

print("\n" + "="*70)
print("DIAGNOSTIC COMPLETE")
print("="*70)
print("\nIf you see ✓ for all files and can load data, the system is working!")
print("If you see ✗, check the error messages above.\n")