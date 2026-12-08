import axios from "axios";

// All keys/URLs come from Vite env (see frontend/.env*)
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  timeout: Number(import.meta.env.VITE_API_TIMEOUT_MS) || 120000,
});

if (!import.meta.env.VITE_API_URL) {
  // eslint-disable-next-line no-console
  console.error("Missing VITE_API_URL — set it in frontend/.env");
}

export async function analyzeTrip(payload) {
  const { data } = await api.post("/analyze/", payload);
  return data;
}

export async function fetchHeatmap(geometry, hoursAhead) {
  const { data } = await api.post("/heatmap/", {
    geometry,
    hours_ahead: hoursAhead,
  });
  return data;
}

export default api;
