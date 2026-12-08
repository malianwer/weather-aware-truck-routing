"""
API endpoints for the weather-aware routing app.
Keep handlers thin — business logic lives in services/.
"""

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .services.analyzer import analyze_trip, corridor_heatmap
from .services.geocoding import geocode


@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


@api_view(["POST"])
def analyze(request):
    """
    Body JSON:
      origin, destination, departure (ISO), load_lbs,
      interval_miles (10|25|50), heatmap_hour (0-48)
    """
    data = request.data
    required = ["origin", "destination", "departure", "load_lbs"]
    missing = [f for f in required if f not in data or data[f] in (None, "")]
    if missing:
        return Response(
            {"error": f"Missing fields: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        load_lbs = float(data["load_lbs"])
        interval = float(data.get("interval_miles", 25))
        if interval not in (10, 25, 50):
            interval = 25
        heatmap_hour = int(data.get("heatmap_hour", 0))

        result = analyze_trip(
            origin_text=str(data["origin"]).strip(),
            destination_text=str(data["destination"]).strip(),
            departure_iso=str(data["departure"]),
            load_lbs=load_lbs,
            interval_miles=interval,
            heatmap_hour=heatmap_hour,
        )
        return Response(result)
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:
        return Response(
            {"error": f"Analysis failed: {exc}"},
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["POST"])
def heatmap(request):
    """
    Recompute corridor heatmap for the forecast slider without re-routing.
    Body: geometry ([[lat,lon],...]), hours_ahead (0-48)
    """
    geometry = request.data.get("geometry") or []
    hours = int(request.data.get("hours_ahead", 0))
    hours = max(0, min(48, hours))

    if len(geometry) < 2:
        return Response(
            {"error": "geometry with at least 2 points is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        points = corridor_heatmap(geometry, hours)
        return Response({"hours_ahead": hours, "points": points})
    except Exception as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["GET"])
def geocode_place(request):
    """Optional helper: ?q=Chicago"""
    q = request.query_params.get("q", "").strip()
    if not q:
        return Response({"error": "q is required"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        return Response(geocode(q))
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_404_NOT_FOUND)
