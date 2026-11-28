
import pandas as pd
import numpy as np

# Load dataset
df = pd.read_csv("data/data.csv")

# Filter Bengaluru records
blr = df[
    df["city_name"].str.strip().str.lower() == "bengaluru, india"
].copy()

# Whitefield coordinates
whitefield_lat = 12.9957428
whitefield_lon = 77.7579489


# Calculate distance using Haversine formula
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km

    lat1 = np.radians(lat1)
    lon1 = np.radians(lon1)
    lat2 = np.radians(lat2)
    lon2 = np.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2)
        * np.sin(dlon / 2) ** 2
    )

    return 2 * R * np.arcsin(np.sqrt(a))


# Calculate distance from Whitefield
blr["distance_from_whitefield_km"] = haversine(
    whitefield_lat,
    whitefield_lon,
    blr["latitude"].values,
    blr["longitude"].values
)

# Get 10 nearest Bengaluru records
nearest = blr.sort_values(
    "distance_from_whitefield_km"
).head(10)


print("\n====== 10 NEAREST BENGALURU SEGMENTS TO WHITEFIELD ======")

print(
    nearest[
        [
            "segment_id",
            "catchment_id",
            "latitude",
            "longitude",
            "distance_from_whitefield_km",
            "drainage_density_km_per_km2",
            "storm_drain_proximity_m",
            "storm_drain_type"
        ]
    ].to_string(index=False)
)


print("\n====== DATA SOURCE INSPECTION ======")

for column in [
    "dem_source",
    "rainfall_source",
    "land_use",
    "soil_group",
    "storm_drain_type"
]:
    print(f"\n{column}:")
    print(df[column].value_counts(dropna=False).head(20))


print("\n====== NEAREST RECORDS: SOURCE DETAILS ======")

print(
    nearest[
        [
            "segment_id",
            "catchment_id",
            "dem_source",
            "rainfall_source",
            "drainage_density_km_per_km2"
        ]
    ].to_string(index=False)
)


print("\n====== DRAINAGE DENSITY AND LOCATION ANALYSIS ======")

print("\nBengaluru coordinate range:")
print("Latitude:", blr["latitude"].min(), "to", blr["latitude"].max())
print("Longitude:", blr["longitude"].min(), "to", blr["longitude"].max())

print("\nBengaluru drainage density statistics:")
print(blr["drainage_density_km_per_km2"].describe())

print("\nRepeated drainage density values:")
print(
    blr["drainage_density_km_per_km2"]
    .value_counts()
    .head(15)
)

print("\nDrainage density vs catchment:")
print(
    blr.groupby("catchment_id")[
        "drainage_density_km_per_km2"
    ].agg(["count", "mean", "std"])
    .sort_values("count", ascending=False)
    .head(15)
)

print("\nCorrelation with coordinates:")
print(
    blr[
        [
            "latitude",
            "longitude",
            "drainage_density_km_per_km2"
        ]
    ].corr()
)


print("\n====== DATASET GENERATION INVESTIGATION ======")

print("\nSegment ID examples:")
print(df["segment_id"].head(20).to_list())

print("\nUnique values per column:")
print(df.nunique(dropna=False).sort_values().to_string())

print("\nDrainage density by city:")
print(
    df.groupby("city_name")[
        "drainage_density_km_per_km2"
    ].agg(["count", "min", "max", "mean", "std"])
    .sort_values("count", ascending=False)
    .to_string()
)

print("\nDuplicate coordinates:")
print(
    "Duplicate coordinate rows:",
    df.duplicated(subset=["latitude", "longitude"]).sum()
)

print("\nMost repeated drainage density values:")
print(
    df["drainage_density_km_per_km2"]
    .value_counts()
    .head(20)
    .to_string()
)

print("\nNearest segments - all available fields:")
print(nearest.head(5).to_string(index=False))


print("\n====== ELEVATION AND LABEL INVESTIGATION ======")

# Use the existing Bengaluru DataFrame
bengaluru_df = blr.copy()

print("\nBengaluru elevation statistics:")
print(bengaluru_df["elevation_m"].describe())

print("\nAll dataset elevation statistics:")
print(df["elevation_m"].describe())

print("\nNearest 10 Bengaluru records - elevation:")
print(
    nearest[
        [
            "segment_id",
            "latitude",
            "longitude",
            "elevation_m",
            "dem_source"
        ]
    ].to_string(index=False)
)

print("\nRisk label examples:")
print(df["risk_labels"].value_counts().head(20))

print("\nRisk label data type:")
print(df["risk_labels"].dtype)

print("\n====== INVESTIGATION COMPLETED ======")
