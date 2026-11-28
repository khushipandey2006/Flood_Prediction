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
