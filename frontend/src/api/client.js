import { buildLeadQueryString } from "./leadQuery.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (body.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // keep default detail
    }
    throw new Error(`Request failed: ${response.status} ${detail}`);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

export function fetchHealth() {
  return request("/api/v1/health");
}

export function fetchMeta() {
  return request("/api/v1/meta");
}

export function fetchEnrichmentProviders() {
  return request("/api/v1/meta/enrichment-providers");
}

export function fetchCategories() {
  return request("/api/v1/categories");
}

export function fetchCountries() {
  return request("/api/v1/geo/countries");
}

export function fetchStates(countryCode) {
  return request(`/api/v1/geo/states?country=${encodeURIComponent(countryCode)}`);
}

export function fetchGeoStatus() {
  return request("/api/v1/geo/status");
}

export function fetchCities(countryCode, stateCode, options = {}) {
  const query = new URLSearchParams({
    country: countryCode,
    state: stateCode,
  });
  if (options.q) {
    query.set("q", options.q);
  }
  if (options.limit) {
    query.set("limit", String(options.limit));
  }
  return request(`/api/v1/geo/cities?${query.toString()}`);
}

export function createProfile(payload) {
  return request("/api/v1/profiles", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function startProfileRun(profileId) {
  return request(`/api/v1/profiles/${profileId}/run`, {
    method: "POST",
  });
}

export function fetchProfiles() {
  return request("/api/v1/profiles");
}

export function deleteProfile(profileId) {
  return request(`/api/v1/profiles/${profileId}`, {
    method: "DELETE",
  });
}

export function deleteLead(leadId) {
  return request(`/api/v1/leads/${leadId}`, {
    method: "DELETE",
  });
}

export function updateProfileSchedule(profileId, schedule) {
  return request(`/api/v1/profiles/${profileId}/schedule`, {
    method: "PUT",
    body: JSON.stringify(schedule),
  });
}

export function fetchRun(runId) {
  return request(`/api/v1/runs/${runId}`);
}

export function fetchActiveRun() {
  return request("/api/v1/runs/active");
}

export async function uploadSalesNavCsv(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${API_BASE}/api/v1/imports/sales-nav`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (body.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // keep default detail
    }
    throw new Error(`Upload failed: ${response.status} ${detail}`);
  }
  return response.json();
}

export function fetchSalesNavImports() {
  return request("/api/v1/imports/sales-nav");
}

export function fetchSalesNavImport(batchId) {
  return request(`/api/v1/imports/sales-nav/${batchId}`);
}

export function fetchLeads(filters = {}) {
  const suffix = buildLeadQueryString(filters);
  const path = suffix ? `/api/v1/leads?${suffix}` : "/api/v1/leads";
  return request(path);
}

export async function downloadLeadsExport(filters = {}) {
  const suffix = buildLeadQueryString(filters);
  const path = suffix
    ? `/api/v1/leads/export.xlsx?${suffix}`
    : "/api/v1/leads/export.xlsx";
  const response = await fetch(`${API_BASE}${path}`);

  if (!response.ok) {
    throw new Error(`Export failed: ${response.status} ${response.statusText}`);
  }

  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") || "";
  const match = disposition.match(/filename="(.+)"/);
  const filename = match ? match[1] : "leads_export.xlsx";

  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function subscribeRunEvents(runId, onEvent, onError) {
  let closed = false;
  let source = null;
  let reconnectTimer = null;
  let reportedDisconnect = false;

  function connect() {
    if (closed) {
      return;
    }
    source = new EventSource(`${API_BASE}/api/v1/runs/${runId}/events`);

    source.onmessage = (event) => {
      reportedDisconnect = false;
      try {
        onEvent(JSON.parse(event.data));
      } catch (err) {
        onError(err instanceof Error ? err : new Error("Invalid run event payload"));
      }
    };

    source.onerror = () => {
      source.close();
      source = null;
      if (closed) {
        return;
      }
      if (!reportedDisconnect) {
        reportedDisconnect = true;
        onError(new Error("Run event stream disconnected; reconnecting…"));
      }
      reconnectTimer = window.setTimeout(connect, 2000);
    };
  }

  connect();

  return () => {
    closed = true;
    if (reconnectTimer !== null) {
      window.clearTimeout(reconnectTimer);
    }
    if (source) {
      source.close();
    }
  };
}
