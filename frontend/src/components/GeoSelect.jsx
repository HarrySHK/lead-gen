import { useEffect, useId, useMemo, useRef, useState } from "react";
import { fetchCities, fetchCountries, fetchGeoStatus, fetchStates } from "../api/client.js";
import useDebouncedValue from "../hooks/useDebouncedValue.js";
import { resolveCountryName, resolveStateName } from "../utils/geo.js";
import SearchCombobox from "./SearchCombobox.jsx";

export default function GeoSelect({
  countryCode,
  stateCode,
  city,
  onChange,
  disabled = false,
  required = true,
  requireCity = true,
  requireState = true,
  showState = true,
  showCity = true,
}) {
  const [countries, setCountries] = useState([]);
  const [states, setStates] = useState([]);
  const [cities, setCities] = useState([]);
  const [countriesLoading, setCountriesLoading] = useState(true);
  const [citiesLoading, setCitiesLoading] = useState(false);
  const [geoStatus, setGeoStatus] = useState(null);
  const [citySearch, setCitySearch] = useState("");
  const debouncedCitySearch = useDebouncedValue(citySearch, 250);

  useEffect(() => {
    let cancelled = false;
    fetchGeoStatus()
      .then((data) => {
        if (!cancelled) {
          setGeoStatus(data);
        }
      })
      .catch(() => {});
    fetchCountries()
      .then((data) => {
        if (!cancelled) {
          setCountries(data);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setCountriesLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!countryCode) {
      setStates([]);
      return undefined;
    }

    let cancelled = false;
    fetchStates(countryCode)
      .then((data) => {
        if (!cancelled) {
          setStates(data);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setStates([]);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [countryCode]);

  useEffect(() => {
    if (!countryCode || !stateCode) {
      setCities([]);
      return undefined;
    }

    let cancelled = false;
    setCitiesLoading(true);
    const q = debouncedCitySearch.trim();
    fetchCities(countryCode, stateCode, {
      q: q.length >= 1 ? q : undefined,
      limit: 120,
    })
      .then((data) => {
        if (!cancelled) {
          setCities(data);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setCities([]);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setCitiesLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [countryCode, stateCode, debouncedCitySearch]);

  useEffect(() => {
    setCitySearch(city || "");
  }, [city]);

  const countryOptions = useMemo(
    () => countries.map((item) => ({ value: item.code, label: item.name })),
    [countries],
  );

  const stateOptions = useMemo(
    () => states.map((item) => ({ value: item.code, label: item.name })),
    [states],
  );

  const cityOptions = useMemo(
    () => cities.map((name) => ({ value: name, label: name })),
    [cities],
  );

  function handleCountryChange(code) {
    onChange({
      countryCode: code,
      countryName: resolveCountryName(countries, code),
      stateCode: "",
      stateName: "",
      city: "",
    });
    setCitySearch("");
  }

  function handleStateChange(code) {
    onChange({
      countryCode,
      countryName: resolveCountryName(countries, countryCode),
      stateCode: code,
      stateName: resolveStateName(states, code),
      city: "",
    });
    setCitySearch("");
  }

  function handleCityChange(name) {
    onChange({
      countryCode,
      countryName: resolveCountryName(countries, countryCode),
      stateCode,
      stateName: resolveStateName(states, stateCode),
      city: name,
    });
    setCitySearch(name);
  }

  return (
    <div className="geo-select-wrap">
      {geoStatus && !geoStatus.cities_index && geoStatus.message ? (
        <p className="geo-status-banner muted">{geoStatus.message}</p>
      ) : null}
      <div className="field-row geo-select-row">
      <SearchCombobox
        label={required ? "Country *" : "Country"}
        required={required}
        disabled={disabled || countriesLoading}
        loading={countriesLoading}
        placeholder="Search country"
        options={countryOptions}
        value={countryCode}
        onChange={handleCountryChange}
        emptyMessage="No countries found"
      />
      {showState ? (
        <SearchCombobox
          label={requireState && required ? "State / region *" : "State / region"}
          required={requireState && required}
          disabled={disabled || !countryCode || stateOptions.length === 0}
          placeholder="Search state or region"
          options={stateOptions}
          value={stateCode}
          onChange={handleStateChange}
          emptyMessage="No states found"
          listLimit={250}
        />
      ) : null}
      {showCity ? (
        <CityCombobox
          label={requireCity && required ? "City *" : "City (optional)"}
          required={requireCity && required}
          disabled={disabled || (requireState && !stateCode)}
          loading={citiesLoading}
          options={cityOptions}
          value={city}
          searchText={citySearch}
          onSearchChange={setCitySearch}
          onChange={handleCityChange}
        />
      ) : null}
      </div>
    </div>
  );
}

function CityCombobox({
  label,
  required,
  disabled,
  loading,
  options,
  value,
  searchText,
  onSearchChange,
  onChange,
}) {
  const listId = useId();
  const wrapRef = useRef(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    function onDocClick(event) {
      if (wrapRef.current && !wrapRef.current.contains(event.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const filtered = options.filter((item) =>
    item.label.toLowerCase().includes(searchText.trim().toLowerCase()),
  );

  return (
    <label className="field combobox-field">
      <span>{label}</span>
      <div className="combobox" ref={wrapRef}>
        <input
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          required={required}
          disabled={disabled}
          placeholder={loading ? "Loading cities…" : "Search city"}
          aria-busy={loading}
          value={open ? searchText : value}
          onChange={(event) => {
            onSearchChange(event.target.value);
            setOpen(true);
          }}
          onFocus={() => {
            if (!disabled) {
              onSearchChange(value || "");
              setOpen(true);
            }
          }}
          onBlur={() => {
            const exact = options.find(
              (item) => item.label.toLowerCase() === searchText.trim().toLowerCase(),
            );
            if (exact) {
              onChange(exact.value);
              onSearchChange(exact.label);
            } else if (searchText.trim()) {
              onChange(searchText.trim());
            }
            setOpen(false);
          }}
          autoComplete="off"
        />
        {open && !disabled ? (
          <ul id={listId} className="combobox-list" role="listbox">
            {filtered.length === 0 ? (
              <li className="combobox-empty">No cities found — keep typing to search</li>
            ) : (
              filtered.map((option) => (
                <li key={option.value}>
                  <button
                    type="button"
                    role="option"
                    className={option.value === value ? "combobox-option active" : "combobox-option"}
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => {
                      onChange(option.value);
                      onSearchChange(option.label);
                      setOpen(false);
                    }}
                  >
                    {option.label}
                  </button>
                </li>
              ))
            )}
          </ul>
        ) : null}
      </div>
    </label>
  );
}
