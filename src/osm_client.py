
import hashlib
import json
import os
import time
import threading
from pathlib import Path

import requests

CACHE_DIR = Path.home() / ".cache" / "flood_ml" / "osm"
CACHE_TTL = 86400
COOLDOWN = 120

_failed_until = {}
_lock = threading.Lock()


def osm_post(endpoint, **kwargs):

    # Keep mocked regression tests independent of caching.
    if os.environ.get("FLOOD_OSM_TEST") == "1":
        return requests.post(endpoint, **kwargs)

    query = kwargs.get("data", {}).get("data", "")

    key = hashlib.sha256(
        query.encode("utf-8")
    ).hexdigest()

    cache_file = CACHE_DIR / f"{key}.json"

    # Reuse successful responses across server endpoints.
    try:
        if (
            cache_file.exists()
            and time.time() - cache_file.stat().st_mtime
            < CACHE_TTL
        ):
            content = cache_file.read_text()

            response = requests.Response()
            response.status_code = 200
            response._content = content.encode("utf-8")
            response.encoding = "utf-8"
            response.url = endpoint

            print("OSM persistent cache hit")
            return response

    except OSError:
        pass

    # Skip recently failed servers.
    with _lock:
        blocked = (
            _failed_until.get(endpoint, 0)
            > time.monotonic()
        )

    if blocked:
        raise requests.ConnectionError(
            "Server temporarily skipped during cooldown"
        )

    try:
        response = requests.post(endpoint, **kwargs)
        response.raise_for_status()

        payload = response.json()

        if (
            not isinstance(payload, dict)
            or not isinstance(payload.get("elements"), list)
            or payload.get("remark")
        ):
            raise ValueError(
                "Incomplete or invalid Overpass response"
            )

    except (requests.RequestException, ValueError):
        with _lock:
            _failed_until[endpoint] = (
                time.monotonic() + COOLDOWN
            )
        raise

    with _lock:
        _failed_until.pop(endpoint, None)

    # Cache successful responses containing mapped data.
    if payload["elements"]:
        try:
            CACHE_DIR.mkdir(
                parents=True, exist_ok=True
            )

            with _lock:
                temporary = cache_file.with_suffix(".tmp")
                temporary.write_text(json.dumps(payload))
                temporary.replace(cache_file)

        except OSError as error:
            print(f"OSM cache write failed: {error}")

    return response
