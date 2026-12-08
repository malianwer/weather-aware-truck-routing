import axios from "axios";

// Django API base URL (run backend on port 8000)
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api",
  timeout: 120000, // weather sampling can take a while
});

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
