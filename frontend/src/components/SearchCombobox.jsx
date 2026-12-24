import { useEffect, useId, useRef, useState } from "react";

function filterOptions(options, query, max = 200) {
  const needle = query.trim().toLowerCase();
  if (!needle) {
    return options.slice(0, max);
  }
  return options
    .filter((item) => item.label.toLowerCase().includes(needle))
    .slice(0, max);
}

export default function SearchCombobox({
  label,
  required = false,
  disabled = false,
  placeholder = "Search…",
  options,
  value,
  onChange,
  loading = false,
  emptyMessage = "No matches",
  listLimit = 200,
}) {
  const listId = useId();
  const wrapRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");

  const selected = options.find((item) => item.value === value);
  const displayLabel = selected ? selected.label : "";

  useEffect(() => {
    if (!open) {
      setQuery(displayLabel);
    }
  }, [displayLabel, open]);

  useEffect(() => {
    function onDocClick(event) {
      if (wrapRef.current && !wrapRef.current.contains(event.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const filtered = filterOptions(options, open ? query : displayLabel, listLimit);

  function handleInputChange(event) {
    const next = event.target.value;
    setQuery(next);
    setOpen(true);
    if (!next.trim()) {
      onChange("");
    }
  }

  function handleSelect(option) {
    onChange(option.value);
    setQuery(option.label);
    setOpen(false);
  }

  function handleFocus() {
    if (!disabled) {
      setQuery(displayLabel);
      setOpen(true);
    }
  }

  const showList = open && !disabled;

  return (
    <label className="field combobox-field">
      <span>{label}</span>
      <div className="combobox" ref={wrapRef}>
        <input
          type="text"
          role="combobox"
          aria-expanded={showList}
          aria-controls={listId}
          aria-autocomplete="list"
          required={required}
          disabled={disabled || loading}
          placeholder={loading ? "Loading…" : placeholder}
          value={open ? query : displayLabel}
          onChange={handleInputChange}
          onFocus={handleFocus}
          autoComplete="off"
        />
        {showList ? (
          <ul id={listId} className="combobox-list" role="listbox">
            {filtered.length === 0 ? (
              <li className="combobox-empty">{emptyMessage}</li>
            ) : (
              filtered.map((option) => (
                <li key={option.value}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={option.value === value}
                    className={option.value === value ? "combobox-option active" : "combobox-option"}
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => handleSelect(option)}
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
