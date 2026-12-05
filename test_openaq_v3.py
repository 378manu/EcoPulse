"""Deeper test of OpenAQ v3 API."""
import requests
import json

# Test OpenAQ v3 endpoints
print("=== OpenAQ v3 /v3/locations ===")
resp = requests.get("https://api.openaq.org/v3/locations", params={"city": "Los Angeles", "limit": 5}, timeout=15)
print(f"Status: {resp.status_code}")
print(f"Headers: {dict(resp.headers)}")
try:
    data = resp.json()
    print(f"Keys: {data.keys() if isinstance(data, dict) else 'not dict'}")
    if "results" in data:
        print(f"Results count: {len(data['results'])}")
        for r in data['results'][:2]:
            print(f"  Location: {r.get('name')}, {r.get('coordinates')}, id={r.get('id')}")
except Exception as e:
    print(f"Error: {e}")

print("\n=== OpenAQ v3 /v3/measurements ===")
resp = requests.get("https://api.openaq.org/v3/measurements", params={"city": "Los Angeles", "parameter": "pm25", "limit": 5}, timeout=15)
print(f"Status: {resp.status_code}")
try:
    data = resp.json()
    print(f"Keys: {data.keys() if isinstance(data, dict) else 'not dict'}")
    if "results" in data:
        print(f"Results count: {len(data['results'])}")
        for r in data['results'][:2]:
            print(f"  {r.get('parameter')}: {r.get('value')} {r.get('unit')} at {r.get('datetime')}")
except Exception as e:
    print(f"Error: {e}")

print("\n=== OpenAQ v3 /v3/parameters ===")
resp = requests.get("https://api.openaq.org/v3/parameters", timeout=15)
print(f"Status: {resp.status_code}")
try:
    data = resp.json()
    print(f"Keys: {data.keys() if isinstance(data, dict) else 'not dict'}")
    if "results" in data:
        for r in data['results']:
            print(f"  {r.get('name')} ({r.get('id')}) - unit: {r.get('units')}, display: {r.get('display')}")
except Exception as e:
    print(f"Error: {e}")

# Test Overpass with a simpler query
print("\n=== Overpass simple ===")
resp = requests.get(
    "https://overpass-api.de/api/interpreter",
    params={"data": "[out:json];node[name=Central Park](around:1000:40.78,-73.97);out;", "method": "get"},
    timeout=20
)
print(f"Status: {resp.status_code}")
print(f"Content-Type: {resp.headers.get('Content-Type')}")
print(f"First 200 chars: {resp.text[:200]}")
try:
    data = resp.json()
    print(f"JSON keys: {data.keys() if isinstance(data, dict) else 'not dict'}")
except Exception as e:
    print(f"JSON parse error: {e}")