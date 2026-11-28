import math

import requests

def get_elevation(latitude, longitude):

    url = "https://api.open-meteo.com/v1/elevation"

    params = {
        "latitude": latitude,
        "longitude": longitude
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()

        data = response.json()

        elevation = data["elevation"][0]

        return float(elevation) if elevation is not None and math.isfinite(float(elevation)) else None

    except (requests.exceptions.RequestException, KeyError, IndexError, ValueError, TypeError) as error:
        print("Elevation error:", error)
        return None


if __name__ == "__main__":

    latitude = 12.9957428
    longitude = 77.7579489

    elevation = get_elevation(latitude, longitude)

    if elevation is not None:
        print("Location: Whitefield, Bengaluru")
        print("Latitude:", latitude)
        print("Longitude:", longitude)
        print("Elevation:", elevation, "meters")
