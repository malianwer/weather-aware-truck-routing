"""Simple unit tests for risk / load / recommendation logic."""

from django.test import SimpleTestCase

from .services.recommend import recommend_route
from .services.risk import apply_load_rules, classify_weather_risk


class RiskRulesTests(SimpleTestCase):
    def test_wind_bands(self):
        self.assertEqual(classify_weather_risk(10, 0, 0), "Low")
        self.assertEqual(classify_weather_risk(30, 0, 0), "Moderate")
        self.assertEqual(classify_weather_risk(40, 0, 0), "High")
        self.assertEqual(classify_weather_risk(50, 0, 0), "Severe")
        self.assertEqual(classify_weather_risk(60, 0, 0), "No Travel")

    def test_worst_condition_wins(self):
        # Light wind but heavy rain → Severe
        self.assertEqual(classify_weather_risk(5, 0.75, 0), "Severe")

    def test_load_rules(self):
        self.assertEqual(apply_load_rules("Low", 55, 1000), "No Travel")
        self.assertEqual(apply_load_rules("Severe", 50, 31000), "No Travel")
        self.assertEqual(apply_load_rules("High", 40, 41000), "Severe")
        # Under weight threshold — keep original
        self.assertEqual(apply_load_rules("High", 40, 20000), "High")


class RecommendTests(SimpleTestCase):
    def test_prefers_fewer_severe_miles(self):
        routes = [
            {
                "id": 1,
                "duration_seconds": 1000,
                "duration_hours": 0.3,
                "risk_summary": {
                    "miles_by_risk": {
                        "Low": 10,
                        "Moderate": 0,
                        "High": 0,
                        "Severe": 20,
                        "No Travel": 0,
                    },
                    "average_risk_score": 2,
                    "average_risk_label": "High",
                },
            },
            {
                "id": 2,
                "duration_seconds": 2000,
                "duration_hours": 0.6,
                "risk_summary": {
                    "miles_by_risk": {
                        "Low": 30,
                        "Moderate": 0,
                        "High": 0,
                        "Severe": 0,
                        "No Travel": 0,
                    },
                    "average_risk_score": 0,
                    "average_risk_label": "Low",
                },
            },
        ]
        result = recommend_route(routes)
        self.assertEqual(result["recommended_id"], 2)
