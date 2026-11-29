from src.osm_client import osm_post
import time
import math
import requests
import geopandas as gpd

from functools import lru_cache
from shapely.geometry import LineString
from shapely.ops import unary_union


OVERPASS_ENDPOINTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter"
]

DRAINAGE_TYPES = [
    "drain",
    "stream",
    "river",
    "ditch"
]

CACHE_DURATION = 600
EXPANDED_RADII = (3000, 5000)


def validate_coordinates(latitude, longitude):

    if not (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    ):
        raise ValueError("Invalid coordinates")


def get_utm_epsg(latitude, longitude):

    utm_zone = min(
        60,
        int((longitude + 180) / 6) + 1
    )

    if latitude >= 0:
        return 32600 + utm_zone

    return 32700 + utm_zone


def get_projected_point(latitude, longitude):

    epsg_code = get_utm_epsg(
        latitude,
        longitude
    )

    return gpd.GeoSeries(
        gpd.points_from_xy(
            [longitude],
            [latitude]
        ),
        crs="EPSG:4326"
    ).to_crs(
        epsg=epsg_code
    ).iloc[0]


def empty_drainage_frame():

    return gpd.GeoDataFrame(
        columns=[
            "osm_id",
            "waterway",
            "name",
            "covered",
            "tunnel",
            "man_made",
            "usage",
            "tags",
            "distance_m",
            "length_m",
            "geometry"
        ],
        geometry="geometry",
        crs="EPSG:4326"
    )


@lru_cache(maxsize=128)
def _fetch_drainage(
    latitude,
    longitude,
    radius_m,
    cache_bucket,
    drains_only=False
):

    if drains_only:
        waterway_filter = "drain"
    else:
        waterway_filter = "|".join(DRAINAGE_TYPES)

    query = f"""
    [out:json][timeout:15];

    (
      way(around:{radius_m},{latitude},{longitude})
      ["waterway"~"^({waterway_filter})$"];
    );

    out geom;
    """

    headers = {
        "User-Agent": "FloodRiskPredictionProject/1.0"
    }

    for endpoint in OVERPASS_ENDPOINTS:

        try:

            print("\nTrying OSM server:", endpoint)

            response = osm_post(
                endpoint,
                data={"data": query},
                headers=headers,
                timeout=(5, 20)
            )

            response.raise_for_status()

            payload = response.json()

            if payload.get("remark"):
                print("Incomplete OSM response.")
                continue

            elements = payload.get("elements")

            if not isinstance(elements, list):
                print("Invalid OSM response.")
                continue

            return elements

        except requests.exceptions.RequestException as error:

            print("OSM server unavailable:", endpoint)
            print("Reason:", error)

        except (ValueError, KeyError, TypeError) as error:

            print("Invalid OSM response:", error)

    # Exceptions are not stored by lru_cache.
    raise RuntimeError("All OSM servers failed.")


def get_drainage_features(
    latitude,
    longitude,
    radius_m=1000,
    cache_bucket=None,
    drains_only=False
):

    validate_coordinates(latitude, longitude)

    if not math.isfinite(radius_m) or radius_m <= 0:
        raise ValueError("Invalid search radius")

    if cache_bucket is None:

        cache_bucket = int(
            time.time() // CACHE_DURATION
        )

    try:

        elements = _fetch_drainage(
            latitude,
            longitude,
            radius_m,
            cache_bucket,
            drains_only
        )

    except RuntimeError as error:

        print(error)
        return None

    features = []
    seen_ids = set()

    for element in elements:

        geometry = element.get("geometry", [])
        tags = element.get("tags", {})
        osm_id = element.get("id")

        if osm_id is not None and osm_id in seen_ids:
            continue

        if len(geometry) < 2:
            continue

        try:

            coordinates = [
                (item["lon"], item["lat"])
                for item in geometry
            ]

            line = LineString(coordinates)

            if line.is_empty or not line.is_valid:
                continue

            if line.length <= 0:
                continue

            feature = {
                "osm_id": osm_id,
                "waterway": tags.get("waterway"),
                "name": tags.get("name"),
                "covered": tags.get("covered"),
                "tunnel": tags.get("tunnel"),
                "man_made": tags.get("man_made"),
                "usage": tags.get("usage"),
                "tags": tags,
                "geometry": line
            }

            features.append(feature)

            if osm_id is not None:
                seen_ids.add(osm_id)

        except (ValueError, TypeError, KeyError) as error:

            print(
                "Could not process feature:",
                error
            )

    if not features:

        print("No mapped drainage features returned.")

        return empty_drainage_frame()

    drainage = gpd.GeoDataFrame(
        features,
        geometry="geometry",
        crs="EPSG:4326"
    )

    epsg_code = get_utm_epsg(
        latitude,
        longitude
    )

    drainage_m = drainage.to_crs(
        epsg=epsg_code
    )

    point = get_projected_point(
        latitude,
        longitude
    )

    drainage_m["distance_m"] = (
        drainage_m.geometry.distance(point)
    )

    drainage_m["length_m"] = (
        drainage_m.geometry.length
    )

    drainage_m = drainage_m.sort_values(
        "distance_m"
    )

    print(
        "\nDrainage features collected:",
        len(drainage_m)
    )

    print(
        "Nearest drainage distance:",
        round(
            drainage_m["distance_m"].min(),
            2
        ),
        "metres"
    )

    print("\n====== WATERWAY TYPES ======")

    print(
        drainage_m["waterway"].value_counts()
    )

    return drainage_m


def analyze_drainage(
    latitude,
    longitude,
    radius_m=1000
):

    validate_coordinates(latitude, longitude)

    if not math.isfinite(radius_m) or radius_m <= 0:
        raise ValueError("Invalid search radius")

    cache_bucket = int(
        time.time() // CACHE_DURATION
    )

    point = get_projected_point(
        latitude,
        longitude
    )

    buffer = point.buffer(radius_m)

    buffer_area_km2 = (
        buffer.area / 1_000_000
    )

    total_length_km = None
    drainage_density = None
    nearest_drainage = None
    storm_drain_proximity = None

    feature_count = 0
    mapped_drain_count = 0

    proximity_search_radius = radius_m

    density_status = "unavailable"
    proximity_status = "unavailable"

    # STEP 1:
    # Collect drainage within the original buffer.

    drainage = get_drainage_features(
        latitude,
        longitude,
        radius_m,
        cache_bucket
    )

    # STEP 2:
    # Calculate density only inside the original buffer.

    if drainage is None:

        density_status = "api_failure"

    elif drainage.empty:

        density_status = "no_mapped_features"

        total_length_km = 0.0

    else:

        nearby = drainage[
            drainage.geometry.intersects(buffer)
        ].copy()

        feature_count = len(nearby)

        if nearby.empty:

            density_status = "no_mapped_features"

            total_length_km = 0.0

        else:

            clipped = nearby.geometry.intersection(
                buffer
            )

            # Union prevents duplicate overlapping
            # drainage lines from being counted twice.

            total_length_km = (
                unary_union(list(clipped)).length
                / 1000
            )

            drainage_density = (
                total_length_km / buffer_area_km2
            )

            density_status = "available"

            nearest_drainage = float(
                nearby["distance_m"].min()
            )

            artificial_drains = nearby[
                nearby["waterway"] == "drain"
            ]

            mapped_drain_count = len(
                artificial_drains
            )

            if not artificial_drains.empty:

                storm_drain_proximity = float(
                    artificial_drains[
                        "distance_m"
                    ].min()
                )

                proximity_status = "available"

    # STEP 3:
    # Expand only the storm drain proximity search.
    # The original drainage density buffer is unchanged.

    if storm_drain_proximity is None:

        for expanded_radius in EXPANDED_RADII:

            if expanded_radius <= radius_m:
                continue

            proximity_search_radius = expanded_radius

            print(
                f"\nExpanding drain search to "
                f"{expanded_radius} metres..."
            )

            expanded = get_drainage_features(
                latitude,
                longitude,
                expanded_radius,
                cache_bucket,
                drains_only=True
            )

            if expanded is None:

                proximity_status = "api_failure"
                continue

            if expanded.empty:

                proximity_status = "no_mapped_drains"
                continue

            drains = expanded[
                (expanded["waterway"] == "drain")
                & (
                    expanded["distance_m"]
                    <= expanded_radius
                )
            ]

            if drains.empty:

                proximity_status = "no_mapped_drains"
                continue

            storm_drain_proximity = float(
                drains["distance_m"].min()
            )

            proximity_status = "available"

            print(
                "Nearest mapped drain:",
                round(storm_drain_proximity, 2),
                "metres"
            )

            break

    # STEP 4:
    # Return measurements without inventing missing values.

    return {

        "latitude": latitude,

        "longitude": longitude,

        "radius_m": radius_m,

        "feature_count": feature_count,

        "total_length_km": (
            round(total_length_km, 4)
            if total_length_km is not None
            else None
        ),

        "buffer_area_km2": round(
            buffer_area_km2,
            4
        ),

        "drainage_density_km_per_km2": (
            round(drainage_density, 4)
            if drainage_density is not None
            else None
        ),

        "nearest_drainage_m": (
            round(nearest_drainage, 2)
            if nearest_drainage is not None
            else None
        ),

        "mapped_drain_count": mapped_drain_count,

        "storm_drain_proximity_m": (
            round(storm_drain_proximity, 2)
            if storm_drain_proximity is not None
            else None
        ),

        "proximity_search_radius_m": (
            proximity_search_radius
        ),

        "density_status": density_status,

        "proximity_status": proximity_status
    }


if __name__ == "__main__":

    try:

        latitude = float(
            input("Enter latitude: ")
        )

        longitude = float(
            input("Enter longitude: ")
        )

        result = analyze_drainage(
            latitude=latitude,
            longitude=longitude,
            radius_m=1000
        )

        print("\n====== DRAINAGE ANALYSIS ======")

        if result is None:

            print("Could not collect drainage data.")

        else:

            for key, value in result.items():

                print(f"{key}: {value}")

    except Exception as error:

        print("Drainage analysis failed:", error)