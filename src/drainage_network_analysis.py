
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
import math

# ==========================================
# 1. WHITEFIELD LOCATION
# ==========================================

lat = 12.9957428
lon = 77.7579489

osm_file = "data/osm/planet_77.685,12.928_77.819,13.030.gpkg"

# ==========================================
# 2. LOAD DRAINAGE FEATURES
# ==========================================

print("\nLoading OSM drainage data...")

gdf = gpd.read_file(osm_file, layer="lines")

drainage = gdf[
    gdf["waterway"].isin(["drain", "stream", "river", "ditch"])
].copy()

print("Total mapped drainage features:", len(drainage))

# ==========================================
# 3. PROJECT TO UTM
# ==========================================

drainage = drainage.to_crs(epsg=32643)

point = gpd.GeoSeries(
    [Point(lon, lat)],
    crs="EPSG:4326"
).to_crs(epsg=32643).iloc[0]

# ==========================================
# 4. CREATE 1 KM BUFFER
# ==========================================

buffer = point.buffer(1000)

buffer_area_km2 = buffer.area / 1_000_000

# ==========================================
# 5. FIND DRAINAGE FEATURES
#    INTERSECTING THE BUFFER
# ==========================================

nearby = drainage[
    drainage.geometry.intersects(buffer)
].copy()

print("\n====== DRAINAGE NETWORK ANALYSIS ======")

print("Features intersecting 1 km buffer:", len(nearby))

# ==========================================
# 6. CLIP FEATURES TO BUFFER
# ==========================================

nearby["clipped_geometry"] = nearby.geometry.intersection(buffer)

# Calculate only the length inside the buffer
nearby["length_m"] = nearby["clipped_geometry"].length

total_length_m = nearby["length_m"].sum()
total_length_km = total_length_m / 1000

print("\nTotal drainage length inside 1 km buffer:")
print(f"{total_length_m:.2f} meters")
print(f"{total_length_km:.4f} km")

# ==========================================
# 7. LENGTH BY WATERWAY TYPE
# ==========================================

print("\n====== LENGTH BY WATERWAY TYPE ======")

type_summary = nearby.groupby("waterway").agg(
    feature_count=("waterway", "count"),
    total_length_m=("length_m", "sum")
)

type_summary["total_length_km"] = (
    type_summary["total_length_m"] / 1000
)

print(type_summary.to_string())

# ==========================================
# 8. EXPLORATORY LOCAL DRAINAGE DENSITY
# ==========================================

local_density = total_length_km / buffer_area_km2

print("\n====== EXPLORATORY LOCAL DRAINAGE DENSITY ======")

print(f"Buffer area: {buffer_area_km2:.4f} km²")
print(f"Total drainage length: {total_length_km:.4f} km")
print(f"Local density: {local_density:.4f} km/km²")

# ==========================================
# 9. CHECK DUPLICATE GEOMETRIES
# ==========================================

duplicate_count = nearby.geometry.duplicated().sum()

print("\n====== DUPLICATE GEOMETRY CHECK ======")
print("Duplicate geometries:", duplicate_count)

print("\nAnalysis completed!")
