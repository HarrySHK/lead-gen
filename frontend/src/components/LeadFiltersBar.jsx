import GeoFilterSelect from "./GeoFilterSelect.jsx";

export default function LeadFiltersBar({
  filters,
  onChange,
  onExport,
  exporting,
  scopeRunOnly,
  onScopeRunOnlyChange,
  scopeImportOnly,
  onScopeImportOnlyChange,
  importBatchActive,
}) {
  function updateField(field, value) {
    onChange({ ...filters, [field]: value });
  }

  function updateGeo(geo) {
    onChange({ ...filters, ...geo });
  }

  return (
    <div className="filters-bar">      <label className="field field-inline">
        <span>Search</span>
        <input
          type="search"
          value={filters.search}
          onChange={(e) => updateField("search", e.target.value)}
          placeholder="Name, city, category…"
        />
      </label>

      <label className="field field-inline">
        <span>Category</span>
        <input
          type="text"
          value={filters.category}
          onChange={(e) => updateField("category", e.target.value)}
          placeholder="e.g. dental"
        />
      </label>

      <label className="field field-inline">
        <span>Lead source</span>
        <select
          value={filters.leadSource}
          onChange={(e) => updateField("leadSource", e.target.value)}
        >
          <option value="any">All sources</option>
          <option value="maps">Maps scrape</option>
          <option value="sales_nav">Sales Navigator</option>
        </select>
      </label>

      <div className="filters-geo-wrap">
        <GeoFilterSelect
          country={filters.country}
          state={filters.state}
          city={filters.city}
          onChange={updateGeo}
        />
      </div>

      <label className="field field-inline">        <span>Min rating</span>
        <input
          type="number"
          min={0}
          max={5}
          step={0.1}
          value={filters.minRating}
          onChange={(e) => updateField("minRating", e.target.value)}
          placeholder="4.0"
        />
      </label>

      <label className="field field-inline">
        <span>Has email</span>
        <select
          value={filters.hasEmail}
          onChange={(e) => updateField("hasEmail", e.target.value)}
        >
          <option value="any">Any</option>
          <option value="yes">Yes</option>
          <option value="no">No</option>
        </select>
      </label>

      <label className="field field-inline">
        <span>Has website</span>
        <select
          value={filters.hasWebsite}
          onChange={(e) => updateField("hasWebsite", e.target.value)}
        >
          <option value="any">Any</option>
          <option value="yes">Yes</option>
          <option value="no">No</option>
        </select>
      </label>

      <label className="field field-inline">
        <span>Enrichment</span>
        <select
          value={filters.enrichmentStatus}
          onChange={(e) => updateField("enrichmentStatus", e.target.value)}
        >
          <option value="">Any status</option>
          <option value="pending">Pending</option>
          <option value="in_progress">In progress</option>
          <option value="found_owner_phone">Owner phone found</option>
          <option value="found_business_phone_only">Business phone only</option>
          <option value="found_owner_name_only">Owner name only</option>
          <option value="exhausted">Exhausted</option>
        </select>
      </label>

      <label className="field field-inline">
        <span>Owner phone</span>
        <select
          value={filters.hasOwnerPhone}
          onChange={(e) => updateField("hasOwnerPhone", e.target.value)}
        >
          <option value="any">Any</option>
          <option value="yes">Has owner phone</option>
          <option value="no">Missing owner phone</option>
        </select>
      </label>

      <label className="field field-inline">
        <span>Founder / owner name</span>
        <select
          value={filters.hasOwnerName}
          onChange={(e) => updateField("hasOwnerName", e.target.value)}
        >
          <option value="any">Any</option>
          <option value="yes">Has name</option>
          <option value="no">Missing name</option>
        </select>
      </label>

      <label className="checkbox-field">
        <input
          type="checkbox"
          checked={scopeRunOnly}
          onChange={(e) => onScopeRunOnlyChange(e.target.checked)}
        />
        <span>Current run only</span>
      </label>

      {importBatchActive ? (
        <label className="checkbox-field">
          <input
            type="checkbox"
            checked={scopeImportOnly}
            onChange={(e) => onScopeImportOnlyChange(e.target.checked)}
          />
          <span>Current import only</span>
        </label>
      ) : null}

      <button type="button" className="btn-secondary" onClick={onExport} disabled={exporting}>
        {exporting ? "Exporting…" : "Export Excel"}
      </button>
    </div>
  );
}
