import { useEffect, useState } from "react";
import { createProfile, fetchCategories, startProfileRun } from "../api/client.js";
import GeoSelect from "./GeoSelect.jsx";
import ScrapeLeadLimitField from "./ScrapeLeadLimitField.jsx";
import { DEFAULT_SCRAPE_LEADS, clampScrapeLeads } from "../utils/scrapeLimits.js";

const defaultFilters = {
  lang: "en",
  max_leads: DEFAULT_SCRAPE_LEADS,
  category_scrape_mode: "combined",
  extract_email: true,
};

const emptyGeo = {
  countryCode: "",
  countryName: "",
  stateCode: "",
  stateName: "",
  city: "",
};

export default function SearchPanel({ onRunStarted, disabled = false }) {
  const [categories, setCategories] = useState([]);
  const [selected, setSelected] = useState([]);
  const [name, setName] = useState("");
  const [geo, setGeo] = useState(emptyGeo);
  const [locationScope, setLocationScope] = useState("city");
  const [categoryMode, setCategoryMode] = useState("combined");
  const [extractEmail, setExtractEmail] = useState(true);
  const [maxLeads, setMaxLeads] = useState(DEFAULT_SCRAPE_LEADS);
  const [scheduleEnabled, setScheduleEnabled] = useState(false);
  const [scheduleKind, setScheduleKind] = useState("daily");
  const [scheduleTimeUtc, setScheduleTimeUtc] = useState("06:00");
  const [scheduleWeekday, setScheduleWeekday] = useState(0);
  const [scheduleIntervalDays, setScheduleIntervalDays] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");

  useEffect(() => {
    let cancelled = false;
    fetchCategories()
      .then((data) => {
        if (!cancelled) {
          setCategories(data);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load categories");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function handleLocationScopeChange(scope) {
    setLocationScope(scope);
    if (scope === "country") {
      setGeo((current) => ({ ...current, stateCode: "", stateName: "", city: "" }));
    } else if (scope === "state") {
      setGeo((current) => ({ ...current, city: "" }));
    }
  }

  function toggleCategory(id) {
    setSelected((current) => {
      if (current.includes(id)) {
        return current.filter((item) => item !== id);
      }
      return [...current, id];
    });
  }

  function selectAllCategories() {
    setSelected(categories.map((item) => item.id));
  }

  function clearCategories() {
    setSelected([]);
  }

  function validateGeo() {
    if (!geo.countryName) {
      throw new Error("Select a country");
    }
    if (locationScope === "state" && !geo.stateName) {
      throw new Error("Select a state or region for statewide search");
    }
    if (locationScope === "city") {
      if (!geo.stateName) {
        throw new Error("Select state and city for city search");
      }
      if (!geo.city) {
        throw new Error("Select a city");
      }
    }
  }

  function locationLabel() {
    if (locationScope === "city") {
      return geo.city;
    }
    if (locationScope === "state") {
      return geo.stateName;
    }
    return geo.countryName;
  }

  async function startSingleProfileRun(categoryLabels) {
    const profileName =
      name.trim() ||
      `${categoryLabels[0]} — ${locationLabel()}${geo.stateName && locationScope === "city" ? `, ${geo.stateName}` : ""}`;

    const schedulePayload = scheduleEnabled
      ? {
          enabled: true,
          kind: scheduleKind,
          time_utc: scheduleTimeUtc,
          weekday: scheduleKind === "weekly" ? scheduleWeekday : null,
          interval_days: scheduleKind === "interval_days" ? scheduleIntervalDays : null,
        }
      : undefined;

    const profile = await createProfile({
      name:
        categoryLabels.length === 1
          ? profileName
          : `${profileName} (${categoryLabels.length} categories)`,
      categories: categoryLabels,
      country: geo.countryName || null,
      state: locationScope === "country" ? null : geo.stateName || null,
      city: locationScope === "city" ? geo.city : null,
      filters: {
        ...defaultFilters,
        max_leads: clampScrapeLeads(maxLeads),
        category_scrape_mode: categoryMode,
        extract_email: extractEmail,
      },
      schedule: schedulePayload,
    });

    return startProfileRun(profile.id);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);

    try {
      const categoryLabels = categories
        .filter((item) => selected.includes(item.id))
        .map((item) => item.query_suffix || item.label);

      if (categoryLabels.length === 0) {
        throw new Error("Select at least one category");
      }
      validateGeo();

      if (categoryMode === "per_category" && categoryLabels.length > 1) {
        let firstRun = null;
        for (const label of categoryLabels) {
          const runResponse = await startSingleProfileRun([label]);
          if (!firstRun) {
            firstRun = runResponse.run;
          }
        }
        setInfo(
          `Queued ${categoryLabels.length} scrapes (one per category, up to ${clampScrapeLeads(maxLeads)} leads each). Duplicates are merged automatically.`,
        );
        onRunStarted(firstRun);
        return;
      }

      const runResponse = await startSingleProfileRun(categoryLabels);
      onRunStarted(runResponse.run);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start scrape");
    } finally {
      setLoading(false);
    }
  }

  return (
    <article className="panel">
      <h2>New search</h2>
      <form className="search-form" onSubmit={handleSubmit}>
        <label className="field">
          <span>Profile name (optional)</span>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Dental leads — Austin"
          />
        </label>

        <fieldset className="field">
          <legend>Categories</legend>
          <div className="chip-actions-row">
            <button type="button" className="btn-secondary btn-compact" onClick={selectAllCategories}>
              Select all
            </button>
            <button type="button" className="btn-secondary btn-compact" onClick={clearCategories}>
              Clear
            </button>
          </div>
          <div className="chip-grid">
            {categories.map((item) => {
              const active = selected.includes(item.id);
              return (
                <button
                  key={item.id}
                  type="button"
                  className={active ? "chip chip-active" : "chip"}
                  onClick={() => toggleCategory(item.id)}
                >
                  {item.label}
                </button>
              );
            })}
          </div>
        </fieldset>

        <fieldset className="field">
          <legend>Category scrape mode</legend>
          <label className="radio-field">
            <input
              type="radio"
              name="categoryMode"
              checked={categoryMode === "combined"}
              onChange={() => setCategoryMode("combined")}
            />
            <span>
              One Maps job — all selected categories (lead target shared across categories)
            </span>
          </label>
          <label className="radio-field">
            <input
              type="radio"
              name="categoryMode"
              checked={categoryMode === "per_category"}
              onChange={() => setCategoryMode("per_category")}
            />
            <span>One job per category — full lead target for each category</span>
          </label>
        </fieldset>

        <fieldset className="field">
          <legend>Search area</legend>
          <div className="radio-row">
            <label className="radio-field">
              <input
                type="radio"
                name="locationScope"
                checked={locationScope === "country"}
                onChange={() => handleLocationScopeChange("country")}
              />
              <span>Country only</span>
            </label>
            <label className="radio-field">
              <input
                type="radio"
                name="locationScope"
                checked={locationScope === "state"}
                onChange={() => handleLocationScopeChange("state")}
              />
              <span>Country + state</span>
            </label>
            <label className="radio-field">
              <input
                type="radio"
                name="locationScope"
                checked={locationScope === "city"}
                onChange={() => handleLocationScopeChange("city")}
              />
              <span>City (country + state + city)</span>
            </label>
          </div>
        </fieldset>

        <GeoSelect
          countryCode={geo.countryCode}
          stateCode={geo.stateCode}
          city={geo.city}
          onChange={setGeo}
          disabled={disabled}
          requireCity={locationScope === "city"}
          requireState={locationScope !== "country"}
          showState={locationScope !== "country"}
          showCity={locationScope === "city"}
        />

        <ScrapeLeadLimitField
          value={maxLeads}
          onChange={setMaxLeads}
          extractEmail={extractEmail}
          categoryMode={categoryMode}
          categoryCount={selected.length || 1}
        />

        <label className="checkbox-field">
          <input
            type="checkbox"
            checked={extractEmail}
            onChange={(e) => setExtractEmail(e.target.checked)}
          />
          <span>Extract emails from websites (slower)</span>
        </label>

        <fieldset className="field schedule-fieldset">
          <legend>Recurring schedule (optional)</legend>
          <label className="checkbox-field">
            <input
              type="checkbox"
              checked={scheduleEnabled}
              onChange={(e) => setScheduleEnabled(e.target.checked)}
            />
            <span>Schedule automatic reruns (UTC)</span>
          </label>
          {scheduleEnabled ? (
            <div className="field-row">
              <label className="field">
                <span>Frequency</span>
                <select value={scheduleKind} onChange={(e) => setScheduleKind(e.target.value)}>
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="interval_days">Every N days</option>
                </select>
              </label>
              <label className="field">
                <span>Time (UTC)</span>
                <input
                  type="time"
                  value={scheduleTimeUtc}
                  onChange={(e) => setScheduleTimeUtc(e.target.value)}
                />
              </label>
              {scheduleKind === "weekly" ? (
                <label className="field">
                  <span>Weekday</span>
                  <select
                    value={scheduleWeekday}
                    onChange={(e) => setScheduleWeekday(Number(e.target.value))}
                  >
                    <option value={0}>Monday</option>
                    <option value={1}>Tuesday</option>
                    <option value={2}>Wednesday</option>
                    <option value={3}>Thursday</option>
                    <option value={4}>Friday</option>
                    <option value={5}>Saturday</option>
                    <option value={6}>Sunday</option>
                  </select>
                </label>
              ) : null}
              {scheduleKind === "interval_days" ? (
                <label className="field">
                  <span>Every (days)</span>
                  <input
                    type="number"
                    min={1}
                    max={90}
                    value={scheduleIntervalDays}
                    onChange={(e) => setScheduleIntervalDays(Number(e.target.value))}
                  />
                </label>
              ) : null}
            </div>
          ) : null}
        </fieldset>

        {info ? <p className="muted">{info}</p> : null}
        {error ? <p className="form-error">{error}</p> : null}

        <button type="submit" className="btn-primary" disabled={loading || disabled}>
          {loading ? "Starting…" : "Start scrape"}
        </button>
      </form>
    </article>
  );
}
