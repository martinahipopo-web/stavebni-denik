"""Stáhne reálná denní data o počasí pro Prahu z Open-Meteo (licence CC BY 4.0).
Výstup: data/raw/pocasi_praha_2025.json · Spuštění: python scripts/stahni_pocasi.py
"""
import json, urllib.parse, urllib.request
from pathlib import Path
VYSTUP = Path(__file__).resolve().parent.parent / "data" / "raw" / "pocasi_praha_2025.json"
p = {"latitude": 50.08, "longitude": 14.42, "start_date": "2025-03-01", "end_date": "2025-08-31",
     "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
     "timezone": "Europe/Prague"}
url = "https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode(p)
with urllib.request.urlopen(url, timeout=30) as r:
    data = json.load(r)
VYSTUP.parent.mkdir(parents=True, exist_ok=True)
VYSTUP.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Uloženo {len(data['daily']['time'])} dní do {VYSTUP}")
