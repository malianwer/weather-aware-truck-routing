"""
Unit + API regression tests for weather-aware routing.

Covers assessment risk/load rules, recommendation order, validation,
and checkpoint sampling. Network calls are mocked where needed.
"""

from datetime import datetime, timezone
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from .services.checkpoints import sample_points
from .services.recommend import recommend_route, risk_color
from .services.risk import apply_load_rules, classify_weather_risk, summarize_risks


class RiskRulesTests(SimpleTestCase):
    def test_wind_bands(self):
        self.assertEqual(classify_weather_risk(10, 0, 0), "Low")
        self.assertEqual(classify_weather_risk(25, 0, 0), "Moderate")
        self.assertEqual(classify_weather_risk(34.9, 0, 0), "Moderate")
        self.assertEqual(classify_weather_risk(35, 0, 0), "High")
        self.assertEqual(classify_weather_risk(45, 0, 0), "Severe")
        self.assertEqual(classify_weather_risk(54.9, 0, 0), "Severe")
        self.assertEqual(classify_weather_risk(55, 0, 0), "No Travel")

    def test_rain_inclusive_severe_cap(self):
        # Assessment: Severe 0.50–1.00 inclusive; No Travel >1.00
        self.assertEqual(classify_weather_risk(0, 0.09, 0), "Low")
        self.assertEqual(classify_weather_risk(0, 0.10, 0), "Moderate")
        self.assertEqual(classify_weather_risk(0, 0.50, 0), "Severe")
        self.assertEqual(classify_weather_risk(0, 1.00, 0), "Severe")
        self.assertEqual(classify_weather_risk(0, 1.01, 0), "No Travel")

    def test_snow_inclusive_severe_cap(self):
        self.assertEqual(classify_weather_risk(0, 0, 2.0), "Severe")
        self.assertEqual(classify_weather_risk(0, 0, 3.0), "Severe")
        self.assertEqual(classify_weather_risk(0, 0, 3.01), "No Travel")

    def test_worst_condition_wins(self):
        self.assertEqual(classify_weather_risk(5, 0.75, 0), "Severe")

    def test_load_rules(self):
        self.assertEqual(apply_load_rules("Low", 55, 1000), "No Travel")
        self.assertEqual(apply_load_rules("Severe", 50, 30_000), "Severe")
        self.assertEqual(apply_load_rules("Severe", 50, 30_001), "No Travel")
        self.assertEqual(apply_load_rules("High", 40, 40_000), "High")
        self.assertEqual(apply_load_rules("High", 40, 40_001), "Severe")
        self.assertEqual(apply_load_rules("High", 40, 20_000), "High")


class RecommendTests(SimpleTestCase):
    def _route(self, rid, severe=0, high=0, no_travel=0, avg=0, duration=1000):
        return {
            "id": rid,
            "duration_seconds": duration,
            "duration_hours": duration / 3600,
            "risk_summary": {
                "miles_by_risk": {
                    "Low": 10,
                    "Moderate": 0,
                    "High": high,
                    "Severe": severe,
                    "No Travel": no_travel,
                },
                "average_risk_score": avg,
                "average_risk_label": "Low",
            },
        }

    def test_prefers_fewer_severe_miles(self):
        routes = [
            self._route(1, severe=20, avg=2, duration=1000),
            self._route(2, severe=0, avg=0, duration=2000),
        ]
        self.assertEqual(recommend_route(routes)["recommended_id"], 2)

    def test_prefers_fewer_no_travel_over_severe(self):
        # Same total "bad" miles if combined — No Travel must lose to Severe-only
        routes = [
            self._route(1, no_travel=10, avg=3, duration=1000),
            self._route(2, severe=10, avg=3, duration=2000),
        ]
        result = recommend_route(routes)
        self.assertEqual(result["recommended_id"], 2)
        self.assertEqual(result["ranked_ids"], [2, 1])

    def test_empty_routes(self):
        result = recommend_route([])
        self.assertIsNone(result["recommended_id"])


class CheckpointSampleTests(SimpleTestCase):
    def test_empty_and_single(self):
        self.assertEqual(sample_points([], 25), [])
        pts = sample_points([[41.0, -87.0]], 25)
        self.assertEqual(len(pts), 1)
        self.assertEqual(pts[0]["distance_from_start_miles"], 0.0)

    def test_interval_spacing(self):
        # Straight-ish east line ~100 miles
        geometry = [[41.0, -87.0], [41.0, -85.1]]
        pts = sample_points(geometry, 50)
        distances = [p["distance_from_start_miles"] for p in pts]
        self.assertEqual(distances[0], 0.0)
        self.assertTrue(any(abs(d - 50) < 1 for d in distances))


class SummarizeRiskTests(SimpleTestCase):
    def test_summarize_miles(self):
        cps = [
            {"risk": "Low", "segment_miles": 10},
            {"risk": "Severe", "segment_miles": 5},
        ]
        summary = summarize_risks(cps)
        self.assertEqual(summary["miles_by_risk"]["Low"], 10)
        self.assertEqual(summary["miles_by_risk"]["Severe"], 5)
        self.assertEqual(summary["counts"]["Severe"], 1)

    def test_risk_color_known(self):
        self.assertTrue(risk_color("Low").startswith("#"))


class AnalyzeApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health(self):
        res = self.client.get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_missing_fields(self):
        res = self.client.post("/api/analyze/", {}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("Missing fields", res.json()["error"])

    def test_negative_load_rejected(self):
        res = self.client.post(
            "/api/analyze/",
            {
                "origin": "Chicago, IL",
                "destination": "Detroit, MI",
                "departure": "2026-12-08T18:00:00Z",
                "load_lbs": -1,
            },
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("load_lbs", res.json()["error"])

    def test_bad_heatmap_hour(self):
        res = self.client.post(
            "/api/analyze/",
            {
                "origin": "Chicago, IL",
                "destination": "Detroit, MI",
                "departure": "2026-12-08T18:00:00Z",
                "load_lbs": 1000,
                "heatmap_hour": "nope",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_heatmap_requires_geometry(self):
        res = self.client.post(
            "/api/heatmap/",
            {"geometry": [[1, 2]], "hours_ahead": 1},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_heatmap_bad_hours(self):
        res = self.client.post(
            "/api/heatmap/",
            {"geometry": [[1, 2], [3, 4]], "hours_ahead": "x"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_geocode_requires_q(self):
        res = self.client.get("/api/geocode/")
        self.assertEqual(res.status_code, 400)

    @patch("routing.views.analyze_trip")
    def test_analyze_success_shape(self, mock_analyze):
        mock_analyze.return_value = {
            "origin": {"name": "A", "lat": 1, "lon": 2},
            "destination": {"name": "B", "lat": 3, "lon": 4},
            "departure": "2026-12-08T18:00:00+00:00",
            "load_lbs": 1000,
            "interval_miles": 25,
            "routes": [],
            "recommendation": {"recommended_id": None, "reason": "No routes", "ranked_ids": []},
            "heatmap": {"hours_ahead": 0, "points": []},
        }
        res = self.client.post(
            "/api/analyze/",
            {
                "origin": "Chicago, IL",
                "destination": "Detroit, MI",
                "departure": "2026-12-08T18:00:00Z",
                "load_lbs": 1000,
                "interval_miles": 99,  # coerced to 25
                "heatmap_hour": 100,  # clamped to 48
            },
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        mock_analyze.assert_called_once()
        kwargs = mock_analyze.call_args.kwargs
        self.assertEqual(kwargs["interval_miles"], 25)
        self.assertEqual(kwargs["heatmap_hour"], 48)
