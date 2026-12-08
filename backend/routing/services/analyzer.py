"""
Main pipeline:
  geocode → routes → checkpoints + weather → risk → recommend → heatmap
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

from .checkpoints import enrich_with_weather, sample_points
from .geocoding import geocode
from .recommend import recommend_route, risk_color
from .risk import classify_weather_risk, summarize_risks
from .routing import get_routes
from .weather import fetch_hourly_forecast_batch, weather_at_time


def analyze_one_route(
    route: dict, departure: datetime, load_lbs: float, interval_miles: float
) -> dict:
    """Build checkpoints and risk summary for a single route."""
    points = sample_points(route["geometry"], interval_miles)
    checkpoints = enrich_with_weather(
        points,
        departure=departure,
        total_duration_seconds=route["duration_seconds"],
        total_distance_miles=route["distance_miles"],
        load_lbs=load_lbs,
    )

    for cp in checkpoints:
        cp["color"] = risk_color(cp["risk"])

    return {
        **route,
        "checkpoints": checkpoints,
        "risk_summary": summarize_risks(checkpoints),
    }


def corridor_heatmap(geometry: list, hours_ahead: int) -> list:
    """Sample weather along corridor for the forecast slider (0–48h)."""
    if not geometry:
        return []

    step = max(1, len(geometry) // 15)
    samples = geometry[::step]
    if geometry[-1] not in samples:
        samples.append(geometry[-1])

    # Deduplicate nearby samples
    unique = []
    seen = set()
    for lat, lon in samples:
        key = (round(lat, 2), round(lon, 2))
        if key in seen:
            continue
        seen.add(key)
        unique.append((lat, lon))

    target = datetime.now(timezone.utc).replace(
        minute=0, second=0, microsecond=0
    ) + timedelta(hours=max(0, min(48, int(hours_ahead))))

    forecasts = fetch_hourly_forecast_batch(unique)
    heatmap = []
    for (lat, lon), hourly in zip(unique, forecasts):
        wx = weather_at_time(hourly, target)
        risk = classify_weather_risk(wx["wind_mph"], wx["rain_in_hr"], wx["snow_in_hr"])
        heatmap.append(
            {
                "lat": lat,
                "lon": lon,
                **wx,
                "risk": risk,
                "color": risk_color(risk),
            }
        )
    return heatmap


def analyze_trip(
    origin_text: str,
    destination_text: str,
    departure_iso: str,
    load_lbs: float,
    interval_miles: float = 25,
    heatmap_hour: int = 0,
) -> dict:
    """Full analysis used by the API."""
    origin = geocode(origin_text)
    destination = geocode(destination_text)

    departure = datetime.fromisoformat(departure_iso.replace("Z", "+00:00"))
    if departure.tzinfo is None:
        departure = departure.replace(tzinfo=timezone.utc)

    routes = get_routes(origin, destination, alternatives=3)

    analyzed = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {
            pool.submit(
                analyze_one_route, route, departure, load_lbs, interval_miles
            ): route
            for route in routes
        }
        for future in as_completed(futures):
            try:
                analyzed.append(future.result())
            except Exception:
                # Skip a failed alternative rather than failing the whole trip
                continue

    if not analyzed:
        raise ValueError("Could not analyze weather for any route — try again shortly")

    analyzed.sort(key=lambda r: r["id"])
    recommendation = recommend_route(analyzed)

    best = next(
        (r for r in analyzed if r["id"] == recommendation["recommended_id"]),
        analyzed[0],
    )
    heatmap = corridor_heatmap(best["geometry"], heatmap_hour)

    return {
        "origin": origin,
        "destination": destination,
        "departure": departure.isoformat(),
        "load_lbs": load_lbs,
        "interval_miles": interval_miles,
        "routes": analyzed,
        "recommendation": recommendation,
        "heatmap": {
            "hours_ahead": heatmap_hour,
            "points": heatmap,
        },
    }
