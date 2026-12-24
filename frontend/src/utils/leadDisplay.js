export function leadSourceLabel(leadSource) {
  if (leadSource === "sales_nav") {
    return "Sales Navigator";
  }
  if (leadSource === "maps") {
    return "Maps scrape";
  }
  if (leadSource) {
    return leadSource;
  }
  return "Maps scrape";
}

export function websiteHref(url) {
  const trimmed = (url || "").trim();
  if (!trimmed) {
    return null;
  }
  if (/^https?:\/\//i.test(trimmed)) {
    return trimmed;
  }
  return `https://${trimmed}`;
}

export function websiteLabel(url) {
  const href = websiteHref(url);
  if (!href) {
    return "";
  }
  try {
    const host = new URL(href).hostname.replace(/^www\./i, "");
    return host || href;
  } catch {
    return trimmedDisplay(url);
  }
}

function trimmedDisplay(url) {
  const text = (url || "").trim();
  if (text.length <= 32) {
    return text;
  }
  return `${text.slice(0, 29)}…`;
}

export function formatLeadAddress(lead) {
  const street = (lead.address || "").trim();
  if (street) {
    const locality = [lead.city, lead.state, lead.postal_code].filter(Boolean).join(", ");
    const tail = [locality, lead.country].filter(Boolean).join(", ");
    if (tail && !street.toLowerCase().includes((lead.city || "").toLowerCase())) {
      return tail ? `${street} — ${tail}` : street;
    }
    return street;
  }
  const parts = [lead.city, lead.state, lead.postal_code, lead.country].filter(Boolean);
  return parts.join(", ");
}

export function formatEmailList(emails) {
  if (!emails?.length) {
    return null;
  }
  return emails;
}
