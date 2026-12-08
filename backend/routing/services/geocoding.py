"""Geocode place names to lat/lon (Open-Meteo by default)."""

import requests

from .config import HTTP_TIMEOUT_SHORT, OPEN_METEO_API_KEY, OPEN_METEO_GEOCODE_URL


def geocode(place_name: str) -> dict:
    """
    Convert a city/address string into coordinates.
    Returns: { "name": str, "lat": float, "lon": float }
    """
    params = {
        "name": place_name,
        "count": 1,
        "language": "en",
        "format": "json",
    }
    if OPEN_METEO_API_KEY:
        params["apikey"] = OPEN_METEO_API_KEY

    response = requests.get(
        OPEN_METEO_GEOCODE_URL,
        params=params,
        timeout=HTTP_TIMEOUT_SHORT,
    )
    response.raise_for_status()
    data = response.json()

    results = data.get("results") or []
    if not results:
        raise ValueError(f"Could not find location: {place_name}")

    hit = results[0]
    label_parts = [hit.get("name")]
    if hit.get("admin1"):
        label_parts.append(hit["admin1"])
    if hit.get("country"):
        label_parts.append(hit["country"])

    return {
        "name": ", ".join(p for p in label_parts if p),
        "lat": float(hit["latitude"]),
        "lon": float(hit["longitude"]),
    }
