export const MIN_SCRAPE_LEADS = 1;
export const MAX_SCRAPE_LEADS = 1000;
export const DEFAULT_SCRAPE_LEADS = 50;
export const SCRAPE_LEAD_PRESETS_QUICK = [50, 100, 150];
export const SCRAPE_LEAD_PRESETS_LARGE = [500, 1000];
export const SCRAPE_LEAD_PRESETS = [...SCRAPE_LEAD_PRESETS_QUICK, ...SCRAPE_LEAD_PRESETS_LARGE];

const SECONDS_PER_LEAD = 12;
const MIN_EMAIL_MINUTES = 10;
const MIN_BASE_MINUTES = 6;

export function clampScrapeLeads(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) {
    return DEFAULT_SCRAPE_LEADS;
  }
  return Math.max(MIN_SCRAPE_LEADS, Math.min(MAX_SCRAPE_LEADS, Math.round(n)));
}

export function estimateScrapeMinutes(maxLeads, { extractEmail = false } = {}) {
  const leads = clampScrapeLeads(maxLeads);
  const perLead = extractEmail ? SECONDS_PER_LEAD : 6;
  const floor = extractEmail ? MIN_EMAIL_MINUTES : MIN_BASE_MINUTES;
  const minutes = Math.ceil((leads * perLead) / 60);
  return Math.max(floor, minutes);
}

export function formatScrapeTimeEstimate(maxLeads, options = {}) {
  const minutes = estimateScrapeMinutes(maxLeads, options);
  if (minutes < 60) {
    return `~${minutes} min`;
  }
  const hours = Math.floor(minutes / 60);
  const rem = minutes % 60;
  if (rem === 0) {
    return `~${hours} hr`;
  }
  return `~${hours} hr ${rem} min`;
}
