"""
Build weather checkpoints along a route every N miles.

We walk the route geometry, place a sample every `interval_miles`,
estimate arrival time from average speed, then pull weather for that ETA.
"""

from datetime import datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt

from .risk import apply_load_rules, classify_weather_risk
from .weather import fetch_hourly_forecast_batch, weather_at_time


def _haversine_miles(a: list, b: list) -> float:
    """Distance in miles between two [lat, lon] points."""
    lat1, lon1 = map(radians, a)
    lat2, lon2 = map(radians, b)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 3958.8 * 2 * asin(sqrt(h))


def sample_points(geometry: list, interval_miles: float) -> list:
    """
    Return checkpoints along geometry every `interval_miles`.
    Each item: { lat, lon, distance_from_start_miles, segment_miles }
    """
    if not geometry:
        return []

    points = [
        {
            "lat": geometry[0][0],
            "lon": geometry[0][1],
            "distance_from_start_miles": 0.0,
            "segment_miles": 0.0,
        }
    ]
    traveled = 0.0
    next_mark = interval_miles
    prev = geometry[0]

    for coord in geometry[1:]:
        seg = _haversine_miles(prev, coord)
        while traveled + seg >= next_mark:
            need = next_mark - traveled
            ratio = need / seg if seg else 0
            lat = prev[0] + (coord[0] - prev[0]) * ratio
            lon = prev[1] + (coord[1] - prev[1]) * ratio
            points.append(
                {
                    "lat": lat,
                    "lon": lon,
                    "distance_from_start_miles": round(next_mark, 1),
                    "segment_miles": round(interval_miles, 1),
                }
            )
            next_mark += interval_miles

        traveled += seg
        prev = coord

    last = geometry[-1]
    last_dist = round(traveled, 1)
    if not points or abs(points[-1]["distance_from_start_miles"] - last_dist) > 0.5:
        prev_dist = points[-1]["distance_from_start_miles"]
        points.append(
            {
                "lat": last[0],
                "lon": last[1],
                "distance_from_start_miles": last_dist,
                "segment_miles": round(max(0, last_dist - prev_dist), 1),
            }
        )

    return points


def enrich_with_weather(
    points: list,
    departure: datetime,
    total_duration_seconds: float,
    total_distance_miles: float,
    load_lbs: float,
) -> list:
    """For each checkpoint, estimate ETA and attach weather + risk."""
    if departure.tzinfo is None:
        departure = departure.replace(tzinfo=timezone.utc)

    if total_duration_seconds > 0 and total_distance_miles > 0:
        mph = total_distance_miles / (total_duration_seconds / 3600)
    else:
        mph = 55.0

    # One batched weather request for all unique rounded coords
    unique_keys = []
    key_to_index = {}
    for point in points:
        key = (round(point["lat"], 2), round(point["lon"], 2))
        if key not in key_to_index:
            key_to_index[key] = len(unique_keys)
            unique_keys.append(key)

    forecasts = fetch_hourly_forecast_batch(unique_keys)

    checkpoints = []
    for point in points:
        hours_out = point["distance_from_start_miles"] / mph if mph else 0
        eta = departure + timedelta(hours=hours_out)

        key = (round(point["lat"], 2), round(point["lon"], 2))
        hourly = forecasts[key_to_index[key]]
        wx = weather_at_time(hourly, eta)
        base_risk = classify_weather_risk(
            wx["wind_mph"], wx["rain_in_hr"], wx["snow_in_hr"]
        )
        risk = apply_load_rules(base_risk, wx["wind_mph"], load_lbs)

        checkpoints.append(
            {
                **point,
                "eta": eta.isoformat(),
                "weather": wx,
                "risk": risk,
            }
        )

    return checkpoints
