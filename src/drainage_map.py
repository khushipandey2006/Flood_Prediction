
import geopandas as gpd
import folium
from shapely.geometry import Point

# ==========================================
# 1. WHITEFIELD LOCATION
# ==========================================

lat = 12.9957428
lon = 77.7579489

osm_file = "data/osm/planet_77.685,12.928_77.819,13.030.gpkg"

# ==========================================
# 2. LOAD DRAINAGE FEATURES
# ==========================================

print("Loading OSM drainage data...")

gdf = gpd.read_file(osm_file, layer="lines")

drainage = gdf[
    gdf["waterway"].isin(["drain", "stream", "river", "ditch"])
].copy()

print("Total drainage features:", len(drainage))

# ==========================================
# 3. PROJECT AND CALCULATE DISTANCES
# ==========================================

drainage = drainage.to_crs(epsg=32643)

point = gpd.GeoSeries(
    [Point(lon, lat)],
    crs="EPSG:4326"
).to_crs(epsg=32643).iloc[0]

drainage["distance_m"] = drainage.geometry.distance(point)

# Keep features within 1 km
nearby = drainage[drainage["distance_m"] <= 1000].copy()

nearby = nearby.sort_values("distance_m")

# ==========================================
# 4. CREATE BASE MAP
# ==========================================

m = folium.Map(
    location=[lat, lon],
    zoom_start=15,
    tiles=None
)

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    attr="Tiles © Esri — Sources: Esri, HERE, Garmin, OpenStreetMap contributors",
    name="Esri World Street Map"
).add_to(m)

# ==========================================
# 5. ADD WHITEFIELD MARKER
# ==========================================

folium.Marker(
    location=[lat, lon],
    popup="Whitefield Location",
    tooltip="Whitefield",
    icon=folium.Icon(color="red", icon="info-sign")
).add_to(m)

# ==========================================
# 6. ADD DRAINAGE LINES
# ==========================================

nearby_wgs84 = nearby.to_crs(epsg=4326)

for index, row in nearby_wgs84.iterrows():

    coordinates = [
        (lat_coord, lon_coord)
        for lon_coord, lat_coord in row.geometry.coords
    ]

    distance = row["distance_m"]
    waterway = row["waterway"]
    name = row.get("name", "Unnamed")

    # Highlight nearest feature
    if distance == nearby["distance_m"].min():
        line_color = "red"
        line_weight = 6
    else:
        line_color = "blue"
        line_weight = 3

    folium.PolyLine(
        locations=coordinates,
        color=line_color,
        weight=line_weight,
        tooltip=(
            f"Type: {waterway} | "
            f"Name: {name} | "
            f"Distance: {distance:.2f} m"
        )
    ).add_to(m)

# ==========================================
# 7. ADD 1 KM CIRCLE
# ==========================================

folium.Circle(
    location=[lat, lon],
    radius=1000,
    color="green",
    fill=False,
    tooltip="1 km search radius"
).add_to(m)

# ==========================================
# 8. SAVE MAP
# ==========================================

output_file = "whitefield_drainage_map.html"

m.save(output_file)

print("\nMap created successfully!")
print("Nearby drainage features:", len(nearby))
print("Saved as:", output_file)
print("\nInspection completed!")
