/**
 * Side panel: recommendation + comparison of the 3 routes.
 */
const RISK_COLORS = {
  Low: "#22c55e",
  Moderate: "#eab308",
  High: "#f97316",
  Severe: "#ef4444",
  "No Travel": "#7f1d1d",
};

export default function RouteSummary({ result, selectedId, onSelect }) {
  if (!result) {
    return (
      <div className="route-summary empty">
        <p>
          Enter a trip and click <strong>Find safest routes</strong>.
        </p>
        <p className="hint">
          We build 3 driving options, sample weather along each, score risk by
          wind / rain / snow + load rules, then recommend the safest.
        </p>
      </div>
    );
  }

  const { recommendation, routes, origin, destination } = result;

  return (
    <div className="route-summary">
      <div className="rec-banner">
        <div className="rec-label">Recommended</div>
        <div className="rec-title">Route {recommendation.recommended_id}</div>
        <p>{recommendation.reason}</p>
      </div>

      <p className="od">
        {origin.name} → {destination.name}
      </p>

      <ul className="route-list">
        {routes.map((route) => {
          const isRec = route.id === recommendation.recommended_id;
          const isSel = route.id === selectedId;
          const miles = route.risk_summary.miles_by_risk;

          return (
            <li
              key={route.id}
              className={`route-card ${isSel ? "selected" : ""} ${isRec ? "recommended" : ""}`}
              onClick={() => onSelect(route.id)}
            >
              <div className="route-card-head">
                <strong>
                  {route.label}
                  {isRec ? " ★" : ""}
                </strong>
                <span>
                  {route.distance_miles} mi · {route.duration_hours} h
                </span>
              </div>

              <div className="risk-bars">
                {["Low", "Moderate", "High", "Severe", "No Travel"].map(
                  (level) =>
                    miles[level] > 0 ? (
                      <span
                        key={level}
                        className="risk-chip"
                        style={{ background: RISK_COLORS[level] }}
                        title={`${level}: ${miles[level]} mi`}
                      >
                        {level}: {miles[level]} mi
                      </span>
                    ) : null,
                )}
              </div>

              <div className="avg-risk">
                Avg risk:{" "}
                <span
                  style={{
                    color: RISK_COLORS[route.risk_summary.average_risk_label],
                  }}
                >
                  {route.risk_summary.average_risk_label}
                </span>
                {" · "}
                {route.checkpoints.length} checkpoints
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
