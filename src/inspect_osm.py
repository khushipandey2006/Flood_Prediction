
import geopandas as gpd
from shapely.geometry import Point

# ==========================================
# 1. WHITEFIELD LOCATION
# ==========================================

lat = 12.9957428
lon = 77.7579489

osm_file = "data/osm/planet_77.685,12.928_77.819,13.030.gpkg"

# ==========================================
# 2. LOAD OSM LINE DATA
# ==========================================

print("\nLoading OSM data...")

gdf = gpd.read_file(osm_file, layer="lines")

print("Total line features:", len(gdf))

# ==========================================
# 3. FILTER DRAINAGE FEATURES
# ==========================================

drainage = gdf[
    gdf["waterway"].isin(["drain", "stream", "river", "ditch"])
].copy()

print("Total mapped drainage features:", len(drainage))

# ==========================================
# 4. PROJECT TO UTM FOR DISTANCES
# ==========================================

drainage = drainage.to_crs(epsg=32643)

point = gpd.GeoSeries(
    [Point(lon, lat)],
    crs="EPSG:4326"
).to_crs(epsg=32643).iloc[0]

# ==========================================
# 5. CALCULATE DISTANCE
# ==========================================

drainage["distance_m"] = drainage.geometry.distance(point)

drainage = drainage.sort_values("distance_m")

# ==========================================
# 6. DISPLAY NEAREST 10 FEATURES
# ==========================================

print("\n====== NEAREST DRAINAGE FEATURES ======")

columns = [
    col for col in [
        "waterway",
        "name",
        "covered",
        "tunnel",
        "man_made",
        "layer",
        "distance_m"
    ]
    if col in drainage.columns
]

print("\nNearest 10 drainage features with tags:")

if not drainage.empty:
    print(
        drainage[columns]
        .head(10)
        .to_string(index=False)
    )
else:
    print("No drainage features found.")

# ==========================================
# 7. DISPLAY COMPLETE ATTRIBUTES OF NEAREST 6
# ==========================================

print("\n====== COMPLETE ATTRIBUTES OF NEAREST 6 FEATURES ======")

for index, row in drainage.head(6).iterrows():

    print(f"\nFeature {index}:")

    for column in drainage.columns:

        if column != "geometry":
            print(f"{column}: {row[column]}")

# ==========================================
# 8. COUNT FEATURES WITHIN DIFFERENT RADII
# ==========================================

print("\n====== DRAINAGE FEATURES BY DISTANCE ======")

for radius in [100, 500, 1000]:

    count = (drainage["distance_m"] <= radius).sum()

    print(f"Features within {radius} m: {count}")

# ==========================================
# 9. COMPLETION
# ==========================================

print("\nInspection completed!")
