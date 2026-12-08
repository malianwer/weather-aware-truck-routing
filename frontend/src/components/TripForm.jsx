/**
 * Form: origin, destination, departure, load weight, sample interval.
 */
export default function TripForm({ values, onChange, onSubmit, loading }) {
  function update(field, value) {
    onChange({ ...values, [field]: value });
  }

  return (
    <form
      className="trip-form"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit();
      }}
    >
      <h2>Trip details</h2>

      <label>
        Origin
        <input
          type="text"
          placeholder="e.g. Chicago, IL"
          value={values.origin}
          onChange={(e) => update("origin", e.target.value)}
          required
        />
      </label>

      <label>
        Destination
        <input
          type="text"
          placeholder="e.g. Detroit, MI"
          value={values.destination}
          onChange={(e) => update("destination", e.target.value)}
          required
        />
      </label>

      <label>
        Departure (local)
        <input
          type="datetime-local"
          value={values.departure}
          onChange={(e) => update("departure", e.target.value)}
          required
        />
      </label>

      <label>
        Load weight (lb)
        <input
          type="number"
          min="0"
          step="100"
          placeholder="e.g. 35000"
          value={values.load_lbs}
          onChange={(e) => update("load_lbs", e.target.value)}
          required
        />
      </label>

      <label>
        Weather sample every
        <select
          value={values.interval_miles}
          onChange={(e) => update("interval_miles", Number(e.target.value))}
        >
          <option value={10}>10 miles</option>
          <option value={25}>25 miles</option>
          <option value={50}>50 miles</option>
        </select>
      </label>

      <button type="submit" disabled={loading}>
        {loading ? "Analyzing routes…" : "Find safest routes"}
      </button>
    </form>
  );
}
