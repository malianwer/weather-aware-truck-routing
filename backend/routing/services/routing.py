"""Fetch driving routes from the public OSRM demo server (no API key)."""

import requests


def _osrm_route(coord_string: str, alternatives: int = 1) -> list:
    """Low-level OSRM call. coord_string: lon,lat;lon,lat[;lon,lat...]"""
    url = f"https://router.project-osrm.org/route/v1/driving/{coord_string}"
    alt_param = max(0, alternatives - 1) if alternatives > 1 else "false"

    response = requests.get(
        url,
        params={
            "overview": "full",
            "geometries": "geojson",
            "alternatives": alt_param,
            "steps": "false",
        },
        timeout=30,
    )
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
    # Simple perpendicular nudge (swap delta components)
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

    # Fill remaining slots with slight detours so we usually get 3 options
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
        # Skip near-duplicates (same distance within ~2%)
        candidate = extra[0]
        duplicate = any(
            abs(candidate["distance_miles"] - r["distance_miles"]) < max(2, r["distance_miles"] * 0.02)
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
