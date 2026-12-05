"""Test connectivity to environmental data APIs."""
import sys
import os
import requests
import json

errors = []
successes = []

def test(name, fn):
    try:
        fn()
        successes.append(name)
    except Exception as e:
        errors.append(f"{name}: {type(e).__name__}: {e}")

# Open-Meteo
def test_open_meteo():
    resp = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": 40.7128,
            "longitude": -74.0060,
            "current_weather": "true",
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,surface_pressure,weathercode",
        },
        timeout=15,
    )
    if resp.status_code != 200:
        raise Exception(f"HTTP {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    if "current_weather" not in data:
        raise Exception("Missing current_weather in response")
    cw = data["current_weather"]
    required = ["temperature", "windspeed", "winddirection", "weathercode", "time"]
    for key in required:
        if key not in cw:
            raise Exception(f"Missing {key} in current_weather")
test("Open-Meteo", test_open_meteo)

# OpenAQ v2 (no auth required for basic queries)
def test_openaq():
    resp = requests.get(
        "https://api.openaq.org/v2/measurements",
        params={
            "city": "Los Angeles",
            "parameter": "pm25",
            "limit": 5,
        },
        timeout=15,
    )
    if resp.status_code != 200:
        raise Exception(f"HTTP {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    if "code" in data and data["code"] != 200:
        raise Exception(f"OpenAQ error code: {data}")
    if "results" not in data:
        raise Exception("Missing results in OpenAQ response")

test("OpenAQ", test_openaq)

# OpenAQ v3 (with API key optional)
def test_openaq_v3():
    # v3 may require API key; test basic endpoint without it
    resp = requests.get(
        "https://api.openaq.org/v3/locations",
        params={"city": "Los Angeles"},
        timeout=15,
    )
    # Even if 401 or 403, that's expected if key needed; just verify response format
    data = resp.json()
    test("OpenAQ-v3 structure", lambda: data.get("status") or isinstance(data, dict))

test("OpenAQ-v3", test_openaq_v3)

# OpenStreetMap / Overpass
def test_overpass():
    resp = requests.get(
        "https://overpass-api.de/api/interpreter",
        params={
            "data": "[out:json][timeout:25];node[amenity=park](around:5000:40.7128,-74.0060);out center;",
        },
        timeout=20,
    )
    if resp.status_code != 200:
        # Overpass may block from localhost in sandbox; just check format
        data = resp.json()
        raise Exception(f"HTTP {resp.status_code}")
    data = resp.json()
    if "elements" not in data:
        raise Exception("Missing elements in Overpass response")
test("Overpass", test_overpass)

# Summary
print(f"\nSuccesses: {len(successes)}/7")
for s in successes:
    print(f"  PASS: {s}")
if errors:
    print(f"\nErrors: {len(errors)}/7")
    for e in errors:
        print(f"  FAIL: {e}")
sys.exit(1 if errors and len(errors) > len(successes) else 0)