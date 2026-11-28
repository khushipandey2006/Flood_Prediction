import math
import requests

def search_location(place_name):

    if not isinstance(place_name, str) or not place_name.strip():
        return None
    parts = place_name.split(",")
    if len(parts) == 2:
        try:
            lat, lon = map(float, parts)
        except ValueError:
            pass
        else:
            if math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
                return {"name": place_name, "latitude": lat, "longitude": lon}
            return None
    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": place_name,
        "format": "jsonv2",
        "limit": 1,
        "countrycodes": "in",
        "addressdetails": 1
    }

    headers = {
        "User-Agent": "FloodRiskPredictionProject/1.0"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()
        results = response.json()

        if not results:
            print("Location not found.")
            return None

        result = results[0]

        return {
            "name": result["display_name"],
            "latitude": float(result["lat"]),
            "longitude": float(result["lon"])
        }

    except (requests.exceptions.RequestException, ValueError, KeyError, TypeError) as error:
        print("Geocoding error:", error)
        return None


if __name__ == "__main__":

    place = input("Enter a location in Bengaluru: ")

    location = search_location(place)

    if location:
        print("\nLocation found!")
        print("Name:", location["name"])
        print("Latitude:", location["latitude"])
        print("Longitude:", location["longitude"])