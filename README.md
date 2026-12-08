# Weather-Aware Truck Routing

Full-stack assessment app (React + Django) that helps a truck driver pick the **safest route** based on weather, load weight, and travel time.

## What it does

1. Geocodes origin & destination
2. Fetches **3 driving route alternatives** (OSRM)
3. Samples weather every **10 / 25 / 50 miles** at the truck’s estimated arrival time (Open-Meteo)
4. Scores each checkpoint with the assessment **wind / rain / snow** bands + **load rules**
5. Recommends the best route (fewest Severe → fewest High → lowest avg risk → shortest time)
6. Shows routes, checkpoints, ETAs, and a **0–48h weather heatmap** on a map

## Folder structure

```
full-stack-assement/
├── backend/                 # Django + DRF API
│   ├── config/              # project settings & urls
│   ├── routing/
│   │   ├── services/        # geocode, routes, weather, risk, recommend
│   │   ├── views.py         # API endpoints
│   │   └── urls.py
│   ├── manage.py
│   └── requirements.txt
├── frontend/                # React (Vite) UI
│   └── src/
│       ├── api/             # HTTP client
│       ├── components/      # Form, map, summary, slider
│       └── App.jsx
└── README.md
```

## APIs used (free, no keys required)

| Purpose   | Provider                                      |
|-----------|-----------------------------------------------|
| Geocoding | Open-Meteo Geocoding API                      |
| Routing   | OSRM public demo (`router.project-osrm.org`)  |
| Weather   | Open-Meteo Forecast API                       |
| Map tiles | OpenStreetMap via Leaflet                     |

## Run locally

### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

API: `http://127.0.0.1:8000/api/`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

UI: `http://127.0.0.1:5173`

Optional: set `VITE_API_URL` in `frontend/.env` if the API is not on port 8000.

## Main API

`POST /api/analyze/`

```json
{
  "origin": "Chicago, IL",
  "destination": "Detroit, MI",
  "departure": "2026-05-01T08:00:00Z",
  "load_lbs": 35000,
  "interval_miles": 25,
  "heatmap_hour": 0
}
```

`POST /api/heatmap/` — refresh corridor heatmap for the 0–48h slider without re-routing.

## Risk rules (from assessment)

| Condition | Low | Moderate | High | Severe | No Travel |
|-----------|-----|----------|------|--------|-----------|
| Wind      | <25 | 25–34 | 35–44 | 45–54 | ≥55 mph |
| Rain      | <0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00 in/hr |
| Snow      | <0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0 in/hr |

Load upgrades:

- ≥55 mph → **No Travel** (any load)
- 45–54 mph + >30,000 lb → **No Travel**
- 35–44 mph + >40,000 lb → **Severe**
