export const EMPTY_UI_FILTERS = {
  search: "",
  category: "",
  country: "",
  state: "",
  city: "",
  leadSource: "any",
  minRating: "",
  hasEmail: "any",
  hasWebsite: "any",
  enrichmentStatus: "",
  hasOwnerPhone: "any",
  hasOwnerName: "any",
};

export function uiFiltersToApi(
  filters,
  { runId, scopeRunOnly, importBatchId, scopeImportOnly } = {},
) {
  const api = {
    page: filters.page,
    pageSize: filters.pageSize,
    search: filters.search || undefined,
    category: filters.category || undefined,
    country: filters.country?.trim() || undefined,
    state: filters.state?.trim() || undefined,
    city: filters.city?.trim() || undefined,
    minRating: filters.minRating === "" ? undefined : Number(filters.minRating),
  };

  if (filters.leadSource && filters.leadSource !== "any") {
    api.leadSource = filters.leadSource;
  }

  if (filters.hasEmail === "yes") {
    api.hasEmail = true;
  } else if (filters.hasEmail === "no") {
    api.hasEmail = false;
  }

  if (filters.hasWebsite === "yes") {
    api.hasWebsite = true;
  } else if (filters.hasWebsite === "no") {
    api.hasWebsite = false;
  }

  if (scopeRunOnly && runId) {
    api.runId = runId;
  }

  if (scopeImportOnly && importBatchId) {
    api.importBatchId = importBatchId;
    if (!api.leadSource) {
      api.leadSource = "sales_nav";
    }
  }

  if (filters.enrichmentStatus) {
    api.enrichmentStatus = filters.enrichmentStatus;
  }

  if (filters.hasOwnerPhone === "yes") {
    api.hasOwnerPhone = true;
  } else if (filters.hasOwnerPhone === "no") {
    api.hasOwnerPhone = false;
  }

  if (filters.hasOwnerName === "yes") {
    api.hasOwnerName = true;
  } else if (filters.hasOwnerName === "no") {
    api.hasOwnerName = false;
  }

  return api;
}
