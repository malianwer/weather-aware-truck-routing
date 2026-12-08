"""
All external URLs / API keys come from environment variables.

Load order: process env → backend/.env (via django-dotenv in settings).
"""

import os


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


# --- Third-party service bases (no secrets required for free public demos) ---
OSRM_BASE_URL = _env(
    "OSRM_BASE_URL",
    "https://router.project-osrm.org",
).rstrip("/")

OPEN_METEO_GEOCODE_URL = _env(
    "OPEN_METEO_GEOCODE_URL",
    "https://geocoding-api.open-meteo.com/v1/search",
)

OPEN_METEO_FORECAST_URL = _env(
    "OPEN_METEO_FORECAST_URL",
    "https://api.open-meteo.com/v1/forecast",
)

# Optional keys if you later switch to paid / authenticated providers
OSRM_API_KEY = _env("OSRM_API_KEY", "")
OPEN_METEO_API_KEY = _env("OPEN_METEO_API_KEY", "")

# Request timeouts (seconds)
HTTP_TIMEOUT_SHORT = float(_env("HTTP_TIMEOUT_SHORT", "20"))
HTTP_TIMEOUT_LONG = float(_env("HTTP_TIMEOUT_LONG", "40"))
