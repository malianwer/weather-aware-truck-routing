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

### Environment variables

Copy examples, then edit:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

| Where | Key examples |
|-------|----------------|
| `backend/.env` | `SECRET_KEY`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `OSRM_BASE_URL`, `OSRM_API_KEY`, `OPEN_METEO_*` |
| `frontend/.env` | `VITE_API_URL`, `VITE_MAP_TILE_URL`, `VITE_MAP_ATTRIBUTION` |

Never commit real `.env` files — only `.env.example` is in git.

## Deploy (free stack)

| Piece | Host | Tier |
|-------|------|------|
| React frontend | [Vercel](https://vercel.com) | Hobby (free) |
| Django API | [Render](https://render.com) | Free web service |
| PostgreSQL | [Neon](https://neon.tech) | Free |

### Backend (Render + Neon)

1. Create a free Postgres DB on [Neon](https://console.neon.tech) → copy the connection string (`DATABASE_URL`).
2. On [Render](https://dashboard.render.com): **New → Blueprint** → connect this GitHub repo (uses `render.yaml`), **or** New Web Service with:
   - Root directory: `backend`
   - Build: `chmod +x build.sh && ./build.sh`
   - Start: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
3. Set env vars on Render:
   - `DATABASE_URL` = Neon URL  
   - `DEBUG=False`  
   - `SECRET_KEY` = random string  
   - `ALLOWED_HOSTS=.onrender.com`  
   - `CORS_ALLOWED_ORIGINS=https://YOUR-APP.vercel.app`

### Frontend (Vercel)

```bash
cd frontend
npx vercel login
npx vercel --prod
```

Set env var in Vercel project settings:

`VITE_API_URL=https://YOUR-SERVICE.onrender.com/api`

Then redeploy so Vite bakes the URL into the build.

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
