"""Maximum hourly precipitation in a fixed historical window; not an IDF estimate."""
import math
import requests

def get_historical_rainfall(latitude, longitude, start_date='2020-01-01', end_date='2024-12-31'):
    try:
        r=requests.get('https://archive-api.open-meteo.com/v1/archive',params={'latitude':latitude,'longitude':longitude,'start_date':start_date,'end_date':end_date,'hourly':'precipitation','timezone':'GMT','models':'era5'},timeout=45)
        r.raise_for_status(); data=r.json()
        if data['hourly_units']['precipitation'] != 'mm': return None
        values=data['hourly']['precipitation']; valid=[float(x) for x in values if x is not None and math.isfinite(float(x)) and float(x)>=0]
        if not values or len(valid)/len(values)<0.95 or not valid: return None
        return max(valid) or None
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        print('Rainfall lookup failed:',exc); return None


def get_monthly_rainfall_trend(latitude, longitude, year):
    """Monthly maximum hourly precipitation from ERA5."""

    if year not in range(2020, 2025):
        raise ValueError("Year must be between 2020 and 2024.")

    response = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "start_date": f"{year}-01-01",
            "end_date": f"{year}-12-31",
            "hourly": "precipitation",
            "timezone": "GMT",
            "models": "era5",
        },
        timeout=(5, 45),
    )

    response.raise_for_status()
    data = response.json()

    if data["hourly_units"]["precipitation"] != "mm":
        raise ValueError("Unexpected precipitation unit.")

    times = data["hourly"]["time"]
    values = data["hourly"]["precipitation"]

    if len(times) != len(values):
        raise ValueError("Incomplete rainfall response.")

    months = {month: [] for month in range(1, 13)}
    counts = {month: 0 for month in range(1, 13)}

    for timestamp, value in zip(times, values):
        month = int(timestamp[5:7])
        counts[month] += 1

        if value is not None:
            value = float(value)
            if math.isfinite(value) and value >= 0:
                months[month].append(value)

    result = []

    for month in range(1, 13):
        valid = months[month]

        rainfall = (
            round(max(valid), 2)
            if counts[month] and valid
            and len(valid) / counts[month] >= 0.95
            else None
        )

        result.append({
            "month": month,
            "rainfall": rainfall,
        })

    return result
