const SOURCE_LABELS = {
  website_direct: "Website",
  website_tel: "Website (tel)",
  maps_business_fallback: "Maps listing",
  external_apollo: "Apollo",
  external_hunter: "Hunter.io",
};

export function ownerPhoneSourceLabel(source) {
  if (!source) {
    return "";
  }
  return SOURCE_LABELS[source] || source;
}
