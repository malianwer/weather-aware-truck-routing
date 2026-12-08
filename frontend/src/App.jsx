import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { analyzeTrip, fetchHeatmap } from "./api/client";
import TripForm from "./components/TripForm";
import RouteSummary from "./components/RouteSummary";
import MapView from "./components/MapView";
import HeatmapSlider from "./components/HeatmapSlider";
import "./App.css";

function defaultDepartureLocal() {
  const d = new Date();
  d.setMinutes(0, 0, 0);
  d.setHours(d.getHours() + 1);
  // datetime-local wants YYYY-MM-DDTHH:MM
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function App() {
  const [form, setForm] = useState({
    origin: "Chicago, IL",
    destination: "Detroit, MI",
    departure: defaultDepartureLocal(),
    load_lbs: "35000",
    interval_miles: 25,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [hours, setHours] = useState(0);
  const [heatmap, setHeatmap] = useState([]);
  const [heatmapLoading, setHeatmapLoading] = useState(false);

  const selectedRoute = useMemo(
    () => result?.routes?.find((r) => r.id === selectedId),
    [result, selectedId],
  );

  const runAnalyze = useCallback(async () => {
    setLoading(true);
    setError("");

    const local = new Date(form.departure);
    if (Number.isNaN(local.getTime())) {
      setError("Please enter a valid departure date/time.");
      setLoading(false);
      return;
    }

    const loadLbs = Number(form.load_lbs);
    if (!Number.isFinite(loadLbs) || loadLbs < 0) {
      setError("Load weight must be a number zero or greater.");
      setLoading(false);
      return;
    }

    try {
      const payload = {
        origin: form.origin,
        destination: form.destination,
        departure: local.toISOString(),
        load_lbs: loadLbs,
        interval_miles: Number(form.interval_miles),
        heatmap_hour: hours,
      };

      const data = await analyzeTrip(payload);
      setResult(data);
      setSelectedId(data.recommendation.recommended_id);
      setHeatmap(data.heatmap?.points || []);
    } catch (err) {
      const msg =
        err.response?.data?.error ||
        err.message ||
        "Something went wrong analyzing the trip.";
      setError(msg);
      setResult(null);
      setSelectedId(null);
      setHeatmap([]);
    } finally {
      setLoading(false);
    }
  }, [form, hours]);

  // Debounce heatmap API while the user drags the 0–48h slider
  const debounceRef = useRef(null);
  const onHoursChange = useCallback(
    (nextHours) => {
      setHours(nextHours);
      if (!selectedRoute?.geometry?.length) return;

      clearTimeout(debounceRef.current);
      debounceRef.current = setTimeout(async () => {
        setHeatmapLoading(true);
        try {
          const data = await fetchHeatmap(selectedRoute.geometry, nextHours);
          setHeatmap(data.points || []);
          setError("");
        } catch (err) {
          // Keep previous heatmap; surface a non-blocking message
          setError(
            err.response?.data?.error ||
              "Heatmap refresh failed — showing the last successful forecast.",
          );
        } finally {
          setHeatmapLoading(false);
        }
      }, 400);
    },
    [selectedRoute],
  );

  useEffect(() => () => clearTimeout(debounceRef.current), []);

  // When user picks another route, refresh heatmap for that corridor
  const onSelectRoute = useCallback(
    async (id) => {
      setSelectedId(id);
      const route = result?.routes?.find((r) => r.id === id);
      if (!route?.geometry?.length) return;
      setHeatmapLoading(true);
      try {
        const data = await fetchHeatmap(route.geometry, hours);
        setHeatmap(data.points || []);
      } catch {
        /* ignore */
      } finally {
        setHeatmapLoading(false);
      }
    },
    [result, hours],
  );

  return (
    <div className="app">
      <header className="app-header">
        <div>
          <p className="eyebrow">Spotter · Full Stack Assessment</p>
          <h1>Weather-Aware Truck Routing</h1>
        </div>
        <p className="tagline">
          Safest route from weather risk, load weight, and travel time.
        </p>
      </header>

      <div className="layout">
        <aside className="sidebar">
          <TripForm
            values={form}
            onChange={setForm}
            onSubmit={runAnalyze}
            loading={loading}
          />

          {error && <div className="error">{error}</div>}

          <RouteSummary
            result={result}
            selectedId={selectedId}
            onSelect={onSelectRoute}
          />
        </aside>

        <main className="main">
          {result && (
            <HeatmapSlider
              hours={hours}
              onChange={onHoursChange}
              loading={heatmapLoading}
            />
          )}
          <MapView
            result={result}
            selectedId={selectedId}
            heatmapPoints={heatmap}
          />
        </main>
      </div>
    </div>
  );
}
