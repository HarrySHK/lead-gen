export function buildLeadQueryString(filters = {}) {
  const query = new URLSearchParams();
  if (filters.page) {
    query.set("page", String(filters.page));
  }
  if (filters.pageSize) {
    query.set("page_size", String(filters.pageSize));
  }
  if (filters.search) {
    query.set("search", filters.search);
  }
  if (filters.category) {
    query.set("category", filters.category);
  }
  if (filters.country) {
    query.set("country", filters.country);
  }
  if (filters.state) {
    query.set("state", filters.state);
  }
  if (filters.city) {
    query.set("city", filters.city);
  }
  if (filters.hasEmail === true) {
    query.set("has_email", "true");
  }
  if (filters.hasEmail === false) {
    query.set("has_email", "false");
  }
  if (filters.hasWebsite === true) {
    query.set("has_website", "true");
  }
  if (filters.hasWebsite === false) {
    query.set("has_website", "false");
  }
  if (filters.minRating !== undefined && filters.minRating !== "") {
    query.set("min_rating", String(filters.minRating));
  }
  if (filters.runId) {
    query.set("run_id", filters.runId);
  }
  if (filters.enrichmentStatus) {
    query.set("enrichment_status", filters.enrichmentStatus);
  }
  if (filters.hasOwnerPhone === true) {
    query.set("has_owner_phone", "true");
  }
  if (filters.hasOwnerPhone === false) {
    query.set("has_owner_phone", "false");
  }
  if (filters.hasOwnerName === true) {
    query.set("has_owner_name", "true");
  }
  if (filters.hasOwnerName === false) {
    query.set("has_owner_name", "false");
  }
  if (filters.importBatchId) {
    query.set("import_batch_id", filters.importBatchId);
  }
  if (filters.leadSource) {
    query.set("lead_source", filters.leadSource);
  }
  return query.toString();
}
