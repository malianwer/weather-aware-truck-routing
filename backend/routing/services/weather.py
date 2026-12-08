"""Fetch weather forecasts (Open-Meteo by default). URLs/keys from env."""

from datetime import datetime, timezone

import requests

from .config import (
    HTTP_TIMEOUT_LONG,
    HTTP_TIMEOUT_SHORT,
    OPEN_METEO_API_KEY,
    OPEN_METEO_FORECAST_URL,
)


def _forecast_params(extra: dict) -> dict:
    params = {
        "hourly": "wind_speed_10m,precipitation,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "forecast_days": 3,
        "timezone": "UTC",
        **extra,
    }
    if OPEN_METEO_API_KEY:
        params["apikey"] = OPEN_METEO_API_KEY
    return params


def _parse_hourly(hourly: dict) -> list:
    """Convert one location's hourly block into our simple list."""
    points = []
    for i, time_str in enumerate(hourly["time"]):
        rain = float(hourly["precipitation"][i] or 0)
        snow_cm = float(hourly["snowfall"][i] or 0)
        points.append(
            {
                "time": time_str,
                "wind_mph": float(hourly["wind_speed_10m"][i] or 0),
                "rain_in_hr": rain,
                "snow_in_hr": snow_cm / 2.54,  # cm → inches
            }
        )
    return points


def fetch_hourly_forecast(lat: float, lon: float) -> list:
    """Get ~48–72 hours of hourly weather for one point."""
    response = requests.get(
        OPEN_METEO_FORECAST_URL,
        params=_forecast_params({"latitude": lat, "longitude": lon}),
        timeout=HTTP_TIMEOUT_SHORT,
    )
    response.raise_for_status()
    return _parse_hourly(response.json()["hourly"])


def fetch_hourly_forecast_batch(coords: list) -> list:
    """
    Fetch forecasts for many [lat, lon] points in one HTTP call.
    Returns a list of hourly lists in the same order as coords.
    """
    if not coords:
        return []
    if len(coords) == 1:
        return [fetch_hourly_forecast(coords[0][0], coords[0][1])]

    chunk_size = 20
    all_results = []

    for start in range(0, len(coords), chunk_size):
        chunk = coords[start : start + chunk_size]
        lats = ",".join(str(c[0]) for c in chunk)
        lons = ",".join(str(c[1]) for c in chunk)

        response = requests.get(
            OPEN_METEO_FORECAST_URL,
            params=_forecast_params({"latitude": lats, "longitude": lons}),
            timeout=HTTP_TIMEOUT_LONG,
        )
        response.raise_for_status()
        data = response.json()

        if isinstance(data, list):
            for item in data:
                all_results.append(_parse_hourly(item["hourly"]))
        else:
            all_results.append(_parse_hourly(data["hourly"]))

    return all_results


def weather_at_time(hourly: list, when: datetime) -> dict:
    """Pick the hourly forecast closest to `when` (UTC)."""
    if not hourly:
        return {
            "wind_mph": 0,
            "rain_in_hr": 0,
            "snow_in_hr": 0,
            "forecast_time": None,
        }

    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)

    best = hourly[0]
    best_delta = abs(
        datetime.fromisoformat(best["time"]).replace(tzinfo=timezone.utc) - when
    )

    for point in hourly[1:]:
        point_time = datetime.fromisoformat(point["time"]).replace(tzinfo=timezone.utc)
        delta = abs(point_time - when)
        if delta < best_delta:
            best = point
            best_delta = delta

    return {
        "wind_mph": round(best["wind_mph"], 1),
        "rain_in_hr": round(best["rain_in_hr"], 3),
        "snow_in_hr": round(best["snow_in_hr"], 2),
        "forecast_time": best["time"],
    }
