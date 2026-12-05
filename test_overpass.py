"""Test Overpass with User-Agent header."""
import requests

headers = {'User-Agent': 'EcoPulse/1.0'}
resp = requests.get(
    'https://overpass-api.de/api/interpreter',
    params={'data': '[out:json];node[name=Central Park](around:1000:40.78,-73.97);out;'},
    headers=headers, timeout=20
)
print('Status:', resp.status_code)
print('Content-Type:', resp.headers.get('Content-Type'))
try:
    data = resp.json()
    print('JSON keys:', list(data.keys()) if isinstance(data, dict) else 'not dict')
    if isinstance(data, dict) and 'elements' in data:
        print('Elements:', len(data['elements']))
except Exception as e:
    print('JSON error:', e)
    print('Text[:200]:', repr(resp.text[:200]))