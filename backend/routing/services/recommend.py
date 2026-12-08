"""
Pick the best route using assessment preference order:
  1. Fewest Severe miles
  2. Fewest High miles
  3. Lowest average risk
  4. Shortest travel time
"""

from .risk import RISK_SCORE


def recommend_route(analyzed_routes: list) -> dict:
    """
    Sort routes by safety preference, mark the winner.
    Returns { recommended_id, reason, ranked }
    """
    if not analyzed_routes:
        return {"recommended_id": None, "reason": "No routes", "ranked": []}

    def sort_key(route):
        summary = route["risk_summary"]
        miles = summary["miles_by_risk"]
        # Prefer fewer No Travel miles before Severe (assessment safety order)
        return (
            miles.get("No Travel", 0),
            miles.get("Severe", 0),
            miles.get("High", 0),
            summary["average_risk_score"],
            route["duration_seconds"],
        )

    ranked = sorted(analyzed_routes, key=sort_key)
    best = ranked[0]

    # Build a short human reason
    best_miles = best["risk_summary"]["miles_by_risk"]
    reason_parts = [
        f"fewest severe/no-travel miles ({best_miles.get('Severe', 0) + best_miles.get('No Travel', 0)})",
        f"avg risk {best['risk_summary']['average_risk_label']}",
        f"{best['duration_hours']}h travel",
    ]
    reason = "Recommended for " + ", ".join(reason_parts)

    return {
        "recommended_id": best["id"],
        "reason": reason,
        "ranked_ids": [r["id"] for r in ranked],
    }


def risk_color(risk: str) -> str:
    """Simple colors for the map UI."""
    return {
        "Low": "#22c55e",
        "Moderate": "#eab308",
        "High": "#f97316",
        "Severe": "#ef4444",
        "No Travel": "#7f1d1d",
    }.get(risk, "#94a3b8")
