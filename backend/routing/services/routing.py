"""Fetch driving routes (OSRM by default). Base URL / key from env."""

import requests

from .config import HTTP_TIMEOUT_LONG, OSRM_API_KEY, OSRM_BASE_URL


def _osrm_route(coord_string: str, alternatives: int = 1) -> list:
    """Low-level OSRM call. coord_string: lon,lat;lon,lat[;lon,lat...]"""
    url = f"{OSRM_BASE_URL}/route/v1/driving/{coord_string}"
    alt_param = max(0, alternatives - 1) if alternatives > 1 else "false"

    params = {
        "overview": "full",
        "geometries": "geojson",
        "alternatives": alt_param,
        "steps": "false",
    }
    if OSRM_API_KEY:
        params["access_token"] = OSRM_API_KEY

    response = requests.get(url, params=params, timeout=HTTP_TIMEOUT_LONG)
    response.raise_for_status()
    data = response.json()

    if data.get("code") != "Ok" or not data.get("routes"):
        return []

    routes = []
    for route in data["routes"]:
        geometry = [[lat, lon] for lon, lat in route["geometry"]["coordinates"]]
        distance_miles = route["distance"] / 1609.34
        duration_seconds = route["duration"]
        routes.append(
            {
                "distance_miles": round(distance_miles, 1),
                "duration_seconds": round(duration_seconds),
                "duration_hours": round(duration_seconds / 3600, 2),
                "geometry": geometry,
            }
        )
    return routes


def _midpoint_offset(origin: dict, destination: dict, offset_deg: float) -> tuple:
    """A point roughly halfway, nudged perpendicular to the trip line."""
    mid_lat = (origin["lat"] + destination["lat"]) / 2
    mid_lon = (origin["lon"] + destination["lon"]) / 2
    d_lat = destination["lat"] - origin["lat"]
    d_lon = destination["lon"] - origin["lon"]
    return mid_lat + (-d_lon) * offset_deg, mid_lon + d_lat * offset_deg


def get_routes(origin: dict, destination: dict, alternatives: int = 3) -> list:
    """
    Return up to 3 driving routes.
    Uses OSRM alternatives first; if fewer than 3, adds detours via midpoints.
    """
    direct = f"{origin['lon']},{origin['lat']};{destination['lon']},{destination['lat']}"
    found = _osrm_route(direct, alternatives=alternatives)

    offsets = [0.08, -0.08, 0.15, -0.15]
    for offset in offsets:
        if len(found) >= alternatives:
            break
        via_lat, via_lon = _midpoint_offset(origin, destination, offset)
        via = (
            f"{origin['lon']},{origin['lat']};"
            f"{via_lon},{via_lat};"
            f"{destination['lon']},{destination['lat']}"
        )
        extra = _osrm_route(via, alternatives=1)
        if not extra:
            continue
        candidate = extra[0]
        duplicate = any(
            abs(candidate["distance_miles"] - r["distance_miles"])
            < max(2, r["distance_miles"] * 0.02)
            for r in found
        )
        if not duplicate:
            found.append(candidate)

    if not found:
        raise ValueError("No driving routes found between these locations")

    routes = []
    for index, route in enumerate(found[:alternatives]):
        routes.append(
            {
                "id": index + 1,
                "label": f"Route {index + 1}",
                **route,
            }
        )
    return routes
