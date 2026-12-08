"""
Weather risk rules from the assessment.

Wind / Rain / Snow bands → Low, Moderate, High, Severe, No Travel
Load rules can upgrade wind risk based on truck weight.
"""

RISK_ORDER = ["Low", "Moderate", "High", "Severe", "No Travel"]
RISK_SCORE = {name: i for i, name in enumerate(RISK_ORDER)}


def _band(value: float, edges: list[float], labels: list[str]) -> str:
    """Map a number into labeled bands using upper edges."""
    for edge, label in zip(edges, labels):
        if value < edge:
            return label
    return labels[-1]


def classify_weather_risk(wind_mph: float, rain_in_hr: float, snow_in_hr: float) -> str:
    """
    Classify checkpoint weather. Returns the worst risk across wind/rain/snow.
    """
    wind = _band(
        wind_mph,
        [25, 35, 45, 55],
        ["Low", "Moderate", "High", "Severe", "No Travel"],
    )
    rain = _band(
        rain_in_hr,
        [0.10, 0.25, 0.50, 1.00],
        ["Low", "Moderate", "High", "Severe", "No Travel"],
    )
    snow = _band(
        snow_in_hr,
        [0.5, 1.0, 2.0, 3.0],
        ["Low", "Moderate", "High", "Severe", "No Travel"],
    )

    return max([wind, rain, snow], key=lambda r: RISK_SCORE[r])


def apply_load_rules(risk: str, wind_mph: float, load_lbs: float) -> str:
    """
    Assessment load rules:
      - ≥55 mph → No Travel for any load
      - 45–54 mph + >30,000 lb → No Travel
      - 35–44 mph + >40,000 lb → Severe
    """
    if wind_mph >= 55:
        return "No Travel"

    if 45 <= wind_mph < 55 and load_lbs > 30_000:
        return "No Travel"

    if 35 <= wind_mph < 45 and load_lbs > 40_000:
        # Upgrade at least to Severe (keep worse if already worse)
        if RISK_SCORE[risk] < RISK_SCORE["Severe"]:
            return "Severe"

    return risk


def summarize_risks(checkpoints: list) -> dict:
    """Count miles and checkpoints per risk level; compute average risk score."""
    miles_by_risk = {name: 0.0 for name in RISK_ORDER}
    counts = {name: 0 for name in RISK_ORDER}
    total_score = 0.0

    for cp in checkpoints:
        risk = cp["risk"]
        miles = cp.get("segment_miles", 0) or 0
        miles_by_risk[risk] = miles_by_risk.get(risk, 0) + miles
        counts[risk] = counts.get(risk, 0) + 1
        total_score += RISK_SCORE[risk]

    avg = total_score / len(checkpoints) if checkpoints else 0
    return {
        "miles_by_risk": {k: round(v, 1) for k, v in miles_by_risk.items()},
        "counts": counts,
        "average_risk_score": round(avg, 2),
        "average_risk_label": RISK_ORDER[min(int(round(avg)), len(RISK_ORDER) - 1)],
    }
