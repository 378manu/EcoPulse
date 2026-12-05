"""Test Open-Meteo hourly parameters."""
import requests
import json

resp = requests.get(
    "https://api.open-meteo.com/v1/forecast",
    params={
        "latitude": 40.7128,
        "longitude": -74.0060,
        "hourly": "temperature_2m,relative_humidity_2m,apparent_temperature,wind_speed_10m,wind_direction_10m,precipitation,rain,surface_pressure,uv_index,weathercode",
    },
    timeout=15,
)
print(f"Status: {resp.status_code}")
data = resp.json()
if "hourly" in data:
    print(f"Hourly params: {data['hourly'].get('units', 'unknown')}")
    print(f"Hourly keys: {list(data['hourly'].keys())}")
    times = data['hourly'].get('time', [])[:3]
    print(f"First 3 times: {times}")
    for i, t in enumerate(times[:3]):
        print(f"  {t}: temp={data['hourly'].get('temperature_2m', [None])[i] if i < len(data['hourly'].get('temperature_2m', [])) else 'N/A'}, "
              f"rh={data['hourly'].get('relative_humidity_2m', [None])[i] if i < len(data['hourly'].get('relative_humidity_2m', [])) else 'N/A'}, "
              f"app_temp={data['hourly'].get('apparent_temperature', [None])[i] if i < len(data['hourly'].get('apparent_temperature', [])) else 'N/A'}, "
              f"wind_speed={data['hourly'].get('wind_speed_10m', [None])[i] if i < len(data['hourly'].get('wind_speed_10m', [])) else 'N/A'}, "
              f"wind_dir={data['hourly'].get('wind_direction_10m', [None])[i] if i < len(data['hourly'].get('wind_direction_10m', [])) else 'N/A'}, "
              f"precip={data['hourly'].get('precipitation', [None])[i] if i < len(data['hourly'].get('precipitation', [])) else 'N/A'}, "
              f"rain={data['hourly'].get('rain', [None])[i] if i < len(data['hourly'].get('rain', [])) else 'N/A'}, "
              f"pressure={data['hourly'].get('surface_pressure', [None])[i] if i < len(data['hourly'].get('surface_pressure', [])) else 'N/A'}, "
              f"uv={data['hourly'].get('uv_index', [None])[i] if i < len(data['hourly'].get('uv_index', [])) else 'N/A'}, "
              f"weathercode={data['hourly'].get('weathercode', [None])[i] if i < len(data['hourly'].get('weathercode', [])) else 'N/A'}")
else:
    print("No hourly in response")
    print(json.dumps(data, indent=2)[:500])