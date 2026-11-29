import math
import time
from concurrent.futures import ThreadPoolExecutor
import json

from src.rainfall import get_historical_rainfall
from src.storm_drain_type import STORM_TYPES
from src.geocoding import search_location
from src.elevation import get_elevation
from src.landuse import get_containing_landuse
from src.drainage import analyze_drainage
from src.soil import get_soil_group
from src.storm_drain_type import get_storm_drain_type


LAND_USE_TYPES = (
    "Residential",
    "Roads",
    "Commercial",
    "Green",
    "Industrial",
    "Mixed",
    "Institutional",
    "Water",
    "Informal"
)

RETURN_PERIODS = (2, 5, 10, 25, 50, 100)


def get_location_features(
    place_name,
    rainfall_intensity_mm_hr=None,
    return_period_years=10,
    *,
    storm_drain_type_override=None,
    land_use_override=None
):
    """
    Collect location-based environmental features
    for any supported location.
    """

    # Validate rainfall
    if rainfall_intensity_mm_hr is not None:
        rainfall_intensity_mm_hr = float(
            rainfall_intensity_mm_hr
        )

        if (
            not math.isfinite(rainfall_intensity_mm_hr)
            or rainfall_intensity_mm_hr <= 0
        ):
            raise ValueError(
                "Rainfall intensity must be positive."
            )

    # Validate return period
    if return_period_years not in RETURN_PERIODS:
        raise ValueError(
            f"Return period must be one of {RETURN_PERIODS}"
        )

    # Validate manual storm drain type
    if (
        storm_drain_type_override is not None
        and storm_drain_type_override not in STORM_TYPES
    ):
        raise ValueError("Unsupported storm drain type")

    # Validate manual land use
    if (
        land_use_override is not None
        and land_use_override not in LAND_USE_TYPES
    ):
        raise ValueError("Unsupported land use type")

    # 1. Get coordinates
    location = search_location(place_name)

    if not location:
        raise ValueError(
            f"Could not find location: {place_name}"
        )

    latitude = location["latitude"]
    longitude = location["longitude"]

    print(f"\nLocation found: {location['name']}")
    print(f"Coordinates: {latitude}, {longitude}")

    # Collect independent features concurrently.
    started = time.perf_counter()

    def safe_collect(name, function, *args):
        try:
            result = function(*args)
            print(f"{name}: completed")
            return result
        except Exception as error:
            print(f"{name}: failed - {error}")
            return None

    # Keep Overpass-dependent requests sequential
    # to reduce pressure on public API servers.
    def collect_osm():
        landuse = None

        if land_use_override is None:
            landuse = safe_collect(
                "Land use",
                get_containing_landuse,
                latitude, longitude
            )

        drainage = safe_collect(
            "Drainage",
            analyze_drainage,
            latitude, longitude
        )

        storm = storm_drain_type_override

        if storm is None:
            storm = safe_collect(
                "Storm drain type",
                get_storm_drain_type,
                latitude, longitude
            )

        return landuse, drainage, storm

    with ThreadPoolExecutor(max_workers=4) as executor:

        elevation_future = executor.submit(
            safe_collect, "Elevation",
            get_elevation, latitude, longitude
        )

        soil_future = executor.submit(
            safe_collect, "Soil group",
            get_soil_group, latitude, longitude
        )

        osm_future = executor.submit(collect_osm)

        rainfall_future = None

        if rainfall_intensity_mm_hr is None:
            rainfall_future = executor.submit(
                safe_collect, "Historical rainfall",
                get_historical_rainfall,
                latitude, longitude
            )

        elevation = elevation_future.result()
        soil_group = soil_future.result()

        if rainfall_future is not None:
            rainfall_intensity_mm_hr = (
                rainfall_future.result()
            )

        landuse_result, drainage_result, storm_type = (
            osm_future.result()
        )

    elapsed = time.perf_counter() - started

    print(f"Environmental collection time: {elapsed:.2f} seconds")

    # 8. Prepare all ten features
    features = {
        "historical_rainfall_intensity_mm_hr": (
            float(rainfall_intensity_mm_hr)
            if rainfall_intensity_mm_hr is not None
            else None
        ),

        "return_period_years": int(return_period_years),

        "latitude": latitude,

        "longitude": longitude,

        "elevation_m": elevation,

        "land_use": land_use_override or (
            landuse_result.get("model_land_use")
            if landuse_result else None
        ),

        "soil_group": soil_group,

        "drainage_density_km_per_km2": (
            drainage_result.get(
                "drainage_density_km_per_km2"
            )
            if drainage_result else None
        ),

        "storm_drain_type": storm_type,

        "storm_drain_proximity_m": (
            drainage_result.get(
                "storm_drain_proximity_m"
            )
            if drainage_result else None
        )
    }

    return features


def read_number(prompt, default, parser, valid):
    """
    Read and validate numerical input.
    """

    while True:
        raw = input(prompt).strip()

        if not raw:
            return default

        try:
            value = parser(raw)

            if valid(value):
                return value

        except (ValueError, OverflowError):
            pass

        print(
            "Invalid input. "
            "Please enter a supported numerical value."
        )


def read_category(title, options):
    """
    Allow manual selection when automatic data
    is unavailable.
    """

    print(f"\n{title}")
    print("Select only if known.")

    for index, option in enumerate(options, start=1):
        print(f"{index}. {option}")

    while True:
        choice = input(
            "Choice (blank = unknown): "
        ).strip()

        if not choice:
            return None

        try:
            index = int(choice)

            if 1 <= index <= len(options):
                return options[index - 1]

        except ValueError:
            pass

        print("Invalid choice. Please try again.")


def main():

    # User can enter any location
    place = input(
        "Location or latitude,longitude: "
    ).strip()

    if not place:
        print("Location cannot be empty.")
        return

    # Optional manual rainfall
    rainfall = read_number(
        "Rainfall mm/hr (blank = historical maximum): ",
        None,
        float,
        lambda x: math.isfinite(x) and x > 0
    )

    # Return period scenario
    period = read_number(
        "Return period scenario (2/5/10/25/50/100): ",
        10,
        int,
        lambda x: x in RETURN_PERIODS
    )

    try:

        result = get_location_features(
            place,
            rainfall,
            period
        )

        # Manual land use fallback
        if result["land_use"] is None:
            result["land_use"] = read_category(
                "Land use unavailable.",
                LAND_USE_TYPES
            )

        # Manual storm drain fallback
        if result["storm_drain_type"] is None:
            result["storm_drain_type"] = read_category(
                "Storm drain type unavailable.",
                (
                    "CurbInlet",
                    "Manhole",
                    "GratedInlet",
                    "OpenChannel"
                )
            )

        # Manual rainfall fallback
        if result["historical_rainfall_intensity_mm_hr"] is None:

            print("\nHistorical rainfall unavailable.")

            result["historical_rainfall_intensity_mm_hr"] = (
                read_number(
                    "Enter known rainfall mm/hr (blank = unknown): ",
                    None,
                    float,
                    lambda x: math.isfinite(x) and x > 0
                )
            )

        # Display final features
        print("\n====== COLLECTED LOCATION FEATURES ======")

        print(
            json.dumps(
                result,
                indent=2,
                allow_nan=False
            )
        )

        # Identify missing features
        missing = [
            key
            for key, value in result.items()
            if value is None
        ]

        print("\nMissing features:", missing)

        print(
            f"Features available: "
            f"{len(result) - len(missing)}/{len(result)}"
        )

        if missing:
            print(
                "Warning: Some features are unavailable. "
                "Do not assume or fabricate their values."
            )

        else:
            print("All required features are available.")

    except Exception as error:
        print(f"\nLocation feature collection failed: {error}")


if __name__ == "__main__":
    main()