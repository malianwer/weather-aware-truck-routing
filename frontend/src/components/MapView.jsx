/**
 * Leaflet map: route polylines, checkpoint markers, weather heatmap circles.
 */
import { useEffect, useMemo } from "react";
import {
  CircleMarker,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  Tooltip,
  useMap,
} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Fix default marker icons when bundling with Vite
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";

L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

const ROUTE_COLORS = ["#2563eb", "#7c3aed", "#0891b2"];

function FitBounds({ routes, origin, destination }) {
  const map = useMap();

  useEffect(() => {
    const latLngs = [];
    if (origin) latLngs.push([origin.lat, origin.lon]);
    if (destination) latLngs.push([destination.lat, destination.lon]);
    (routes || []).forEach((r) => {
      r.geometry.forEach((p) => latLngs.push(p));
    });
    if (latLngs.length >= 2) {
      map.fitBounds(latLngs, { padding: [40, 40] });
    }
  }, [map, routes, origin, destination]);

  return null;
}

export default function MapView({ result, selectedId, heatmapPoints }) {
  const center = useMemo(() => {
    if (result?.origin) return [result.origin.lat, result.origin.lon];
    return [39.8, -98.5]; // US center fallback
  }, [result]);

  const selectedRoute = result?.routes?.find((r) => r.id === selectedId);

  return (
    <div className="map-wrap">
      <MapContainer center={center} zoom={5} className="map">
        <TileLayer
          attribution={
            import.meta.env.VITE_MAP_ATTRIBUTION ||
            '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>'
          }
          url={
            import.meta.env.VITE_MAP_TILE_URL ||
            "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          }
        />

        {result && (
          <FitBounds
            routes={result.routes}
            origin={result.origin}
            destination={result.destination}
          />
        )}

        {/* All route lines (selected route drawn thicker) */}
        {result?.routes?.map((route, i) => (
          <Polyline
            key={route.id}
            positions={route.geometry}
            pathOptions={{
              color: ROUTE_COLORS[i % ROUTE_COLORS.length],
              weight: route.id === selectedId ? 7 : 4,
              opacity: route.id === selectedId ? 0.95 : 0.45,
            }}
          />
        ))}

        {/* Origin / destination pins */}
        {result?.origin && (
          <Marker position={[result.origin.lat, result.origin.lon]}>
            <Popup>Origin: {result.origin.name}</Popup>
          </Marker>
        )}
        {result?.destination && (
          <Marker position={[result.destination.lat, result.destination.lon]}>
            <Popup>Destination: {result.destination.name}</Popup>
          </Marker>
        )}

        {/* Checkpoints for the selected route */}
        {selectedRoute?.checkpoints?.map((cp, idx) => (
          <CircleMarker
            key={`cp-${idx}`}
            center={[cp.lat, cp.lon]}
            radius={7}
            pathOptions={{
              color: "#111",
              weight: 1,
              fillColor: cp.color,
              fillOpacity: 0.9,
            }}
          >
            <Popup>
              <div className="popup">
                <strong>
                  Mile {cp.distance_from_start_miles} · {cp.risk}
                </strong>
                <div>ETA: {new Date(cp.eta).toLocaleString()}</div>
                <div>Wind: {cp.weather.wind_mph} mph</div>
                <div>Rain: {cp.weather.rain_in_hr} in/hr</div>
                <div>Snow: {cp.weather.snow_in_hr} in/hr</div>
              </div>
            </Popup>
            <Tooltip direction="top" offset={[0, -6]}>
              {cp.risk}
            </Tooltip>
          </CircleMarker>
        ))}

        {/* Corridor weather heatmap */}
        {(heatmapPoints || []).map((p, idx) => (
          <CircleMarker
            key={`hm-${idx}`}
            center={[p.lat, p.lon]}
            radius={14}
            pathOptions={{
              color: p.color,
              weight: 0,
              fillColor: p.color,
              fillOpacity: 0.35,
            }}
          >
            <Tooltip sticky>
              Heatmap · {p.risk} · wind {p.wind_mph} mph
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>

      <div className="map-legend">
        <span>
          <i style={{ background: "#22c55e" }} /> Low
        </span>
        <span>
          <i style={{ background: "#eab308" }} /> Moderate
        </span>
        <span>
          <i style={{ background: "#f97316" }} /> High
        </span>
        <span>
          <i style={{ background: "#ef4444" }} /> Severe
        </span>
        <span>
          <i style={{ background: "#7f1d1d" }} /> No Travel
        </span>
      </div>
    </div>
  );
}
