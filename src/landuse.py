from src.osm_client import osm_post
import math
import time
from functools import lru_cache
import requests
from shapely import make_valid
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import polygonize_full, unary_union

OVERPASS_ENDPOINTS = ['https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter']
SEARCH_RADIUS_M = 250
MAX_FALLBACK_M = 50
ROAD_WIDTHS_M = dict(motorway=24,trunk=20,primary=14,secondary=10,tertiary=8,residential=6,unclassified=6,service=4,living_street=4)
OSM_TO_MODEL = {**dict.fromkeys(['residential'],'Residential'), **dict.fromkeys(['commercial','retail'],'Commercial'), 'industrial':'Industrial', **dict.fromkeys(['forest','grass','meadow','village_green','recreation_ground'],'Green'), **dict.fromkeys(['education','institutional'],'Institutional'), **dict.fromkeys(['reservoir','basin'],'Water')}

def get_model_category(tags):
    if tags.get('natural') == 'water' or tags.get('waterway') == 'riverbank': return 'Water'
    if tags.get('amenity') in ('school','college','university','hospital','kindergarten'): return 'Institutional'
    if tags.get('leisure') in ('park','garden') or tags.get('natural') in ('wood','grassland'): return 'Green'
    # Explicit project-specific labels only; do not infer from poverty or building density.
    if tags.get('landuse') in ('mixed','mixed_use'): return 'Mixed'
    if tags.get('landuse') == 'informal_settlement' or tags.get('residential') == 'informal_settlement': return 'Informal'
    return OSM_TO_MODEL.get(tags.get('landuse'))

def get_polygonal_geometry(g):
    if g is None or g.is_empty: return None
    if not g.is_valid: g = make_valid(g)
    if g.geom_type in ('Polygon','MultiPolygon') and g.area > 0: return g
    if g.geom_type == 'GeometryCollection':
        parts = [p for x in g.geoms if (p := get_polygonal_geometry(x)) is not None]
        return unary_union(parts) if parts else None
    return None

def build_relation_polygon(element, to_local_meters):
    lines = {'outer': [], 'inner': []}
    for member in element.get('members', []):
        role = member.get('role','')
        if role not in lines: continue
        if member.get('type') != 'way' or len(member.get('geometry',[])) < 2: return None
        line = LineString([to_local_meters(p['lon'],p['lat']) for p in member['geometry']])
        if not line.length: return None
        lines[role].append(line)
    rings = {}
    for role, segments in lines.items():
        if not segments:
            rings[role] = []
            continue
        polygons, cuts, dangles, invalid = polygonize_full(segments)
        if any(not g.is_empty for g in (cuts,dangles,invalid)): return None
        # Extract all unique ring boundaries, including nested rings.
        unique = {}
        for p in polygons.geoms:
            for ring in [p.exterior, *p.interiors]:
                q = Polygon(ring)
                unique[q.normalize().wkb] = q
        rings[role] = list(unique.values())
    if not rings['outer']: return None
    # Assign each hole to its smallest containing outer shell.
    assigned = [[] for _ in rings['outer']]
    for hole in rings['inner']:
        owners = [i for i,p in enumerate(rings['outer']) if p.covers(hole)]
        if not owners: return None
        i = min(owners,key=lambda i:rings['outer'][i].area)
        assigned[i].append(hole)
    parts = [p.difference(unary_union(assigned[i])) if assigned[i] else p for i,p in enumerate(rings['outer'])]
    return get_polygonal_geometry(unary_union(parts))

def build_query(lat, lon):
    filters = ['["landuse"]','["leisure"~"^(park|garden)$"]','["natural"~"^(wood|grassland|water)$"]','["amenity"~"^(school|college|university|hospital|kindergarten)$"]','["waterway"="riverbank"]','["residential"="informal_settlement"]']
    near = f'(around:{SEARCH_RADIUS_M},{lat},{lon})'
    clauses = [f'{kind}{near}{tag};' for tag in filters for kind in ('way','relation["type"="multipolygon"]')]
    # is_in finds indexed containing areas even when their boundaries are distant.
    clauses += [f'way(pivot.containing){tag};' for tag in filters]
    clauses += [f'relation(pivot.containing)["type"="multipolygon"]{tag};' for tag in filters]
    clauses.append(f'way(around:30,{lat},{lon})["highway"~"^({"|".join(ROAD_WIDTHS_M)})$"];')
    return f'[out:json][timeout:15];is_in({lat},{lon})->.containing;(' + ''.join(clauses) + ');out geom;'

@lru_cache(maxsize=128)
def _fetch(lat, lon, bucket):
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            print('Trying OSM server:',endpoint)
            response = osm_post(endpoint,data={'data':build_query(lat,lon)},headers={'User-Agent':'FloodRiskPredictionProject/1.0'},timeout=(5,20))
            response.raise_for_status()
            data = response.json()
            if data.get('remark') or not isinstance(data.get('elements'),list): continue
            return data['elements']
        except (requests.RequestException, ValueError) as exc:
            print('OSM server unavailable:',exc)
    raise RuntimeError('All OSM endpoints failed')

def classify_elements(latitude, longitude, elements):
    def local(x,y): return ((x-longitude)*111320*math.cos(math.radians(latitude)),(y-latitude)*111320)
    point = Point(0,0)
    candidates = []
    valid_relations = 0
    seen = set()
    for e in elements:
        key = (e.get('type'),e.get('id'))
        if key[1] is not None and key in seen: continue
        seen.add(key)
        tags = e.get('tags',{})
        geom = e.get('geometry',[])
        kind = e.get('type')
        highway = tags.get('highway')
        try:
            road = kind == 'way' and highway in ROAD_WIDTHS_M
            if road:
                # Elevated or underground roads do not establish ground-level land use.
                if tags.get('bridge','no') != 'no' or tags.get('tunnel','no') != 'no' or float(tags.get('layer','0')) != 0: continue
                if len(geom)<2: continue
                line = LineString([local(p['lon'],p['lat']) for p in geom])
                if not line.length: continue
                width = ROAD_WIDTHS_M[highway]
                try:
                    w = float(str(tags.get('width','')).removesuffix(' m'))
                    if math.isfinite(w) and w>0: width=w
                except ValueError: pass
                g = line.buffer(width/2,cap_style=2)
                if not g.covers(point): continue
                category = 'Roads'
                center = line.distance(point)
            elif kind == 'relation' and tags.get('type') == 'multipolygon':
                g = build_relation_polygon(e,local)
                if g is None: continue
                valid_relations += 1
                category = get_model_category(tags)
            elif kind == 'way':
                coords = [local(p['lon'],p['lat']) for p in geom]
                if len(coords)<4 or coords[0]!=coords[-1]: continue
                g = get_polygonal_geometry(Polygon(coords))
                category = get_model_category(tags)
            else: continue
            if g is None: continue
            d = g.distance(point)
            if d > SEARCH_RADIUS_M: continue
            candidates.append(dict(tags=tags,category=category,distance=d,contains=g.covers(point),area=g.area,kind=kind,geometry='Road corridor' if road else g.geom_type,center=center if road else math.inf))
        except (ValueError,TypeError,KeyError) as exc:
            print('Skipped invalid feature:',key,exc)
    # Surface road corridor wins over broader land-use areas; otherwise nearest geometry wins.
    candidates.sort(key=lambda c:(not c['contains'],c['category']!='Roads',c['distance'],c['category'] is None,c['center'],c['area']))
    selected = candidates[0] if candidates else None
    category = selected['category'] if selected and selected['distance']<=MAX_FALLBACK_M else None
    if not selected: status='No mapped land-use found nearby'
    elif selected['distance']>MAX_FALLBACK_M: status='Nearest feature exceeds fallback threshold'
    elif category is None: status='Mapped feature found; category unsupported'
    elif category=='Roads': status='Location within mapped road width estimate'
    elif selected['contains']: status='Location inside mapped land-use polygon'
    else: status='Estimated from nearest land-use polygon'
    return dict(source='OpenStreetMap',latitude=latitude,longitude=longitude,status=status,osm_features_found=len(candidates),osm_ways_retrieved=sum(e.get('type')=='way' for e in elements),osm_relations_retrieved=sum(e.get('type')=='relation' for e in elements),valid_multipolygon_relations=valid_relations,matched_osm_type=selected['kind'] if selected else None,matched_geometry_type=selected['geometry'] if selected else None,matched_tags=selected['tags'] if selected else None,model_land_use=category,distance_m=round(selected['distance'],2) if selected else None)

def get_containing_landuse(latitude, longitude):
    if not (-90<=latitude<=90 and -180<=longitude<=180): raise ValueError('Invalid coordinates')
    try: elements = _fetch(latitude,longitude,int(time.time()//600))
    except RuntimeError: return None
    return classify_elements(latitude,longitude,elements)

if __name__=='__main__':
    result=get_containing_landuse(12.9957428,77.7579489)
    print('\n========== LAND-USE RESULT ==========')
    if result is None: print('Could not retrieve land-use data.')
    else:
        for k,v in result.items(): print(f'{k}: {v}')
