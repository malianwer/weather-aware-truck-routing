"""Geocode place names to lat/lon using Open-Meteo (free, no API key)."""

import requests


def geocode(place_name: str) -> dict:
    """
    Convert a city/address string into coordinates.
    Returns: { "name": str, "lat": float, "lon": float }
    """
    response = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": place_name, "count": 1, "language": "en", "format": "json"},
        timeout=20,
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
