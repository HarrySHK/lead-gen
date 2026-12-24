const STATUS_LABELS = {
  pending: "Pending",
  in_progress: "In progress",
  found_owner_phone: "Owner phone",
  found_owner_name_only: "Name only",
  found_business_phone_only: "Business phone",
  exhausted: "Exhausted",
};

const STATUS_DESCRIPTIONS = {
  pending: "Waiting to scan the business website and optional Apollo/Hunter data.",
  in_progress: "Looking for owner name, direct phone, and executive email.",
  found_owner_phone:
    "Found a direct or executive phone (from the website or Apollo/Hunter), not only the public Maps listing line.",
  found_business_phone_only:
    "Only the main business phone from Google Maps — no separate owner/direct line was found.",
  found_owner_name_only:
    "Found an owner or executive name on the website, but no reliable direct phone.",
  exhausted: "Enrichment finished without a confident owner phone or name.",
};

export function enrichmentLabel(status) {
  return STATUS_LABELS[status] || status || "Unknown";
}

export function enrichmentDescription(status) {
  return STATUS_DESCRIPTIONS[status] || "Contact data enrichment status for this lead.";
}

export function enrichmentTone(status) {
  if (status === "found_owner_phone") {
    return "ok";
  }
  if (status === "found_business_phone_only" || status === "found_owner_name_only") {
    return "warn";
  }
  if (status === "exhausted" || status === "failed") {
    return "warn";
  }
  return "neutral";
}
