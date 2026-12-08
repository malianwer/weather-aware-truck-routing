/**
 * 0–48 hour forecast slider for the corridor weather heatmap.
 */
export default function HeatmapSlider({ hours, onChange, loading }) {
  return (
    <div className="heatmap-slider">
      <div className="slider-head">
        <span>Weather heatmap forecast</span>
        <strong>
          +{hours}h {loading ? "…" : ""}
        </strong>
      </div>
      <input
        type="range"
        min={0}
        max={48}
        step={1}
        value={hours}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      <div className="slider-scale">
        <span>Now</span>
        <span>+24h</span>
        <span>+48h</span>
      </div>
    </div>
  );
}
