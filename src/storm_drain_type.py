from src.osm_client import osm_post
import math
import requests
from src.drainage import OVERPASS_ENDPOINTS

STORM_TYPES = ('CurbInlet', 'Manhole', 'GratedInlet', 'OpenChannel')

def classify_tags(tags):
    # Generic manholes and generic waterways are not evidence of stormwater use.
    storm = tags.get('manhole') == 'stormwater' or tags.get('usage') == 'stormwater' or tags.get('utility') == 'stormwater'
    if not storm:
        return None
    if tags.get('man_made') == 'manhole':
        return 'Manhole'
    if tags.get('waterway') in ('drain', 'ditch') and tags.get('covered') == 'no' and tags.get('tunnel', 'no') == 'no':
        return 'OpenChannel'
    return None

def get_storm_drain_type(latitude, longitude, radius_m=1000):
    query = f'''[out:json][timeout:10];(node(around:{radius_m},{latitude},{longitude})["manhole"="stormwater"];node(around:{radius_m},{latitude},{longitude})["utility"="stormwater"];node(around:{radius_m},{latitude},{longitude})["usage"="stormwater"];way(around:{radius_m},{latitude},{longitude})["usage"="stormwater"]["waterway"];);out center;'''
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            print("Trying storm drain server:", endpoint)
            r = osm_post(endpoint, data={'data':query}, headers={'User-Agent':'FloodRiskPredictionProject/1.0'}, timeout=(5,15))
            r.raise_for_status(); data=r.json()
            if data.get('remark'):
                print("Incomplete storm drain response:", data["remark"])
                continue
            candidates=[]
            for e in data['elements']:
                category=classify_tags(e.get('tags',{})); point=e.get('center',e)
                if category and 'lat' in point and 'lon' in point:
                    distance=math.hypot(point['lat']-latitude,(point['lon']-longitude)*math.cos(math.radians(latitude)))*111320
                    if distance <= radius_m: candidates.append((distance,category))
            return min(candidates)[1] if candidates else None
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            print('Storm drain lookup failed:',exc)
    return None
