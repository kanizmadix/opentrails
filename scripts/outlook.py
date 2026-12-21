"""Render the static travel outlook with one free, multi-location request."""

import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

PAGE = Path(__file__).resolve().parents[1] / "host/index.html"
START = "<!-- outlook:start -->"
END = "<!-- outlook:end -->"
CITIES = [
    ("Paris", 48.86, 2.35, "Europe/Paris"),
    ("Tokyo", 35.68, 139.69, "Asia/Tokyo"),
    ("Lisbon", 38.72, -9.14, "Europe/Lisbon"),
]
LOW = "temperature_2m_min"
HIGH = "temperature_2m_max"
RAIN = "precipitation_probability_max"


def fetch():
    params = urlencode({
        "latitude": ",".join(str(city[1]) for city in CITIES),
        "longitude": ",".join(str(city[2]) for city in CITIES),
        "daily": f"{LOW},{HIGH},{RAIN}",
        "timezone": "auto",
        "forecast_days": 3,
    })
    result = subprocess.run(
        ["curl", "--fail", "--silent", "--show-error", "--max-time", "25",
         "--retry", "3", "--retry-max-time", "110", "--retry-connrefused",
         f"https://api.open-meteo.com/v1/forecast?{params}"],
        check=True, stdout=subprocess.PIPE, timeout=145,
    )
    return json.loads(result.stdout)


def render_city(city, forecast, now):
    name, lat, lon, zone = city
    if not (abs(forecast["latitude"] - lat) < .25 and abs(forecast["longitude"] - lon) < .25):
        raise ValueError(f"Unexpected location for {name}")
    units = forecast["daily_units"]
    if units[LOW] != "°C" or units[HIGH] != "°C" or units[RAIN] != "%":
        raise ValueError(f"Unexpected units for {name}")
    today = now.astimezone(ZoneInfo(zone)).date()
    days = [today + timedelta(days=i) for i in range(3)]
    daily = forecast["daily"]
    if daily["time"] != [day.isoformat() for day in days]:
        raise ValueError(f"Stale or incomplete dates for {name}")
    rows = []
    for day, low, high, rain in zip(days, daily[LOW], daily[HIGH], daily[RAIN], strict=True):
        if any(type(n) not in (float, int) for n in (low, high, rain)):
            raise ValueError(f"Missing measurement for {name}")
        if not (-90 <= low <= high <= 65 and 0 <= rain <= 100):
            raise ValueError(f"Invalid measurement for {name}")
        rows.append(
            f'          <li><time datetime="{day}">{day:%d %b}</time>'
            f'<span>{round(low)}° to {round(high)}°</span><strong>{rain:.0f}%</strong></li>'
        )
    return "\n".join([
        f'        <li class="card"><h3>{name}</h3><ul>',
        *rows,
        '        </ul></li>',
    ])


def refresh(page, now, provider=fetch):
    html = page.read_text(encoding="utf-8")
    if html.count(START) != 1 or html.count(END) != 1 or html.index(START) > html.index(END):
        raise ValueError("Expected one outlook section")
    before, rest = html.split(START)
    previous, after = rest.split(END)
    # Only a validated forecast can mark a day complete. Retries skip the API.
    stamp = f'<!-- forecast for {now.date()} UTC -->'
    if stamp in previous:
        print("Today's forecast is already published in the repository.")
        return
    forecasts = provider()
    cards = [render_city(city, item, now) for city, item in zip(CITIES, forecasts, strict=True)]
    block = "\n".join([stamp, *cards])
    page.write_text(f"{before}{START}\n{block}\n      {END}{after}", encoding="utf-8")
    print(f"Validated {len(cards)} destinations for {now.date()} UTC.")


if __name__ == "__main__":
    refresh(PAGE, datetime.now(UTC))
