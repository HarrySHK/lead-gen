import {
  DEFAULT_SCRAPE_LEADS,
  MAX_SCRAPE_LEADS,
  MIN_SCRAPE_LEADS,
  SCRAPE_LEAD_PRESETS_LARGE,
  SCRAPE_LEAD_PRESETS_QUICK,
  clampScrapeLeads,
  formatScrapeTimeEstimate,
} from "../utils/scrapeLimits.js";

export default function ScrapeLeadLimitField({
  value,
  onChange,
  extractEmail,
  categoryMode,
  categoryCount,
}) {
  const leads = clampScrapeLeads(value);
  const timeLabel = formatScrapeTimeEstimate(leads, { extractEmail });
  const perCategoryNote =
    categoryMode === "per_category" && categoryCount > 1
      ? ` Each of the ${categoryCount} category runs targets up to ${leads} leads (deduped in your workspace).`
      : categoryCount > 1
        ? ` Target is split across ${categoryCount} categories in one Maps job.`
        : "";

  function handleInputChange(event) {
    const raw = event.target.value;
    if (raw === "") {
      onChange("");
      return;
    }
    onChange(clampScrapeLeads(raw));
  }

  return (
    <fieldset className="field scrape-leads-field">
      <legend>How many leads to scrape</legend>
      <p className="field-hint">Quick runs</p>
      <div className="scrape-leads-presets">
        {SCRAPE_LEAD_PRESETS_QUICK.map((preset) => (
          <button
            key={preset}
            type="button"
            className={leads === preset ? "chip chip-active" : "chip"}
            onClick={() => onChange(preset)}
          >
            {preset}
          </button>
        ))}
      </div>
      <p className="field-hint">Large regional runs</p>
      <div className="scrape-leads-presets">
        {SCRAPE_LEAD_PRESETS_LARGE.map((preset) => (
          <button
            key={preset}
            type="button"
            className={leads === preset ? "chip chip-active" : "chip"}
            onClick={() => onChange(preset)}
          >
            {preset}
          </button>
        ))}
      </div>
      <label className="field">
        <span>Custom count ({MIN_SCRAPE_LEADS}–{MAX_SCRAPE_LEADS})</span>
        <input
          type="number"
          min={MIN_SCRAPE_LEADS}
          max={MAX_SCRAPE_LEADS}
          value={value === "" ? "" : leads}
          onChange={handleInputChange}
          onBlur={() => {
            if (value === "" || value === undefined) {
              onChange(DEFAULT_SCRAPE_LEADS);
            }
          }}
        />
      </label>
      <p className="field-hint">
        Saves up to <strong>{leads}</strong> unique businesses per run (ingest stops at this cap; duplicate
        Google listings are merged). Estimated Maps time: <strong>{timeLabel}</strong>
        {extractEmail ? " (longer with email extraction)." : "."}
        {perCategoryNote}
      </p>
    </fieldset>
  );
}
