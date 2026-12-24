import { useRef, useState } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import { deleteLead } from "../api/client.js";
import { enrichmentDescription, enrichmentLabel, enrichmentTone } from "../utils/enrichmentStatus.js";
import {
  formatEmailList,
  formatLeadAddress,
  leadSourceLabel,
  websiteHref,
  websiteLabel,
} from "../utils/leadDisplay.js";
import { ownerPhoneSourceLabel } from "../utils/ownerPhoneSource.js";
import ConfirmDialog from "./ConfirmDialog.jsx";

const ROW_HEIGHT = 100;

function EnrichmentBadge({ status }) {
  const tone = enrichmentTone(status);
  const label = enrichmentLabel(status);
  const description = enrichmentDescription(status);
  return (
    <span className={`enrich-badge tone-${tone}`} title={description}>
      {label}
    </span>
  );
}

function EmailCell({ emails }) {
  const list = formatEmailList(emails);
  if (!list?.length) {
    return "—";
  }
  return (
    <div className="email-stack">
      {list.map((email) => (
        <a key={email} className="cell-link" href={`mailto:${email}`}>
          {email}
        </a>
      ))}
    </div>
  );
}

function LeadRow({ lead, onDeleteClick }) {
  const address = formatLeadAddress(lead);
  const siteHref = websiteHref(lead.website);
  const businessEmails = lead.business_emails ?? lead.emails ?? [];

  return (
    <div className="virtual-row" style={{ height: ROW_HEIGHT }}>
      <div className="virtual-cell business-cell">
        <strong>{lead.title}</strong>
        {lead.owner_name ? (
          <div className="cell-sub">
            {lead.owner_name}
            {lead.owner_title ? ` · ${lead.owner_title}` : ""}
          </div>
        ) : null}
      </div>
      <div className="virtual-cell">{lead.category || "—"}</div>
      <div className="virtual-cell">
        {siteHref ? (
          <a className="cell-link" href={siteHref} target="_blank" rel="noreferrer">
            {websiteLabel(lead.website)}
          </a>
        ) : (
          "—"
        )}
      </div>
      <div className="virtual-cell mono-cell">{lead.phone || "—"}</div>
      <div className="virtual-cell">
        <strong>{lead.owner_phone || "—"}</strong>
        {lead.owner_phone_confidence !== null && lead.owner_phone_confidence !== undefined ? (
          <div className="cell-sub">{Math.round(lead.owner_phone_confidence)}% conf.</div>
        ) : null}
        {lead.owner_phone_source ? (
          <div className="cell-sub">{ownerPhoneSourceLabel(lead.owner_phone_source)}</div>
        ) : null}
      </div>
      <div className="virtual-cell">
        <EmailCell emails={businessEmails} />
      </div>
      <div className="virtual-cell">
        {lead.owner_email ? (
          <a className="cell-link" href={`mailto:${lead.owner_email}`}>
            {lead.owner_email}
          </a>
        ) : (
          "—"
        )}
      </div>
      <div className="virtual-cell enrichment-cell">
        <EnrichmentBadge status={lead.enrichment_status} />
      </div>
      <div className="virtual-cell">{lead.rating !== null && lead.rating !== undefined ? `${lead.rating}★` : "—"}</div>
      <div className="virtual-cell location-cell">
        {address ? <span className="location-text">{address}</span> : "—"}
      </div>
      <div className="virtual-cell">
        <span>{leadSourceLabel(lead.lead_source)}</span>
        {lead.source_url ? (
          <div className="cell-sub">
            <a className="cell-link" href={lead.source_url} target="_blank" rel="noreferrer">
              Google Maps
            </a>
          </div>
        ) : null}
      </div>
      <div className="virtual-cell actions-cell">
        <button type="button" className="btn-text-danger btn-compact" onClick={() => onDeleteClick(lead)}>
          Delete
        </button>
      </div>
    </div>
  );
}

export default function VirtualLeadsTable({
  leads,
  total,
  page,
  pageSize,
  loading,
  onPageChange,
  onLeadDeleted,
}) {
  const parentRef = useRef(null);
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");

  const virtualizer = useVirtualizer({
    count: leads.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => ROW_HEIGHT,
    overscan: 6,
  });

  async function confirmDelete() {
    if (!pendingDelete) {
      return;
    }
    setDeleting(true);
    setDeleteError("");
    try {
      await deleteLead(pendingDelete.id);
      setPendingDelete(null);
      if (onLeadDeleted) {
        onLeadDeleted();
      }
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : "Failed to delete lead");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <article className="panel panel-wide leads-panel">
      <div className="panel-head">
        <h2>Leads</h2>
        <p className="muted">{total} businesses</p>
      </div>

      <p className="muted leads-enrichment-legend">
        <strong>Business phone</strong> is the public listing from Google Maps. After each scrape,
        enrichment crawls the website (About/Team) and optional Apollo/Hunter APIs to find{" "}
        <strong>founder/owner names</strong>, direct phones, and emails. Hover an enrichment badge
        for details.
      </p>

      {deleteError ? <p className="form-error">{deleteError}</p> : null}
      {loading ? <p className="muted">Loading leads…</p> : null}

      {!loading && leads.length === 0 ? (
        <p className="muted">No leads match your filters.</p>
      ) : null}

      {leads.length > 0 ? (
        <div ref={parentRef} className="leads-table-viewport">
          <div className="virtual-table virtual-table-enrich">
            <div className="virtual-header virtual-header-sticky">
              <span>Business / Owner</span>
              <span>Category</span>
              <span>Website</span>
              <span>Business phone</span>
              <span>Owner phone</span>
              <span>Business email</span>
              <span>Owner email</span>
              <span>Enrichment</span>
              <span>Rating</span>
              <span>Location</span>
              <span>Lead source</span>
              <span />
            </div>
            <div className="virtual-inner" style={{ height: `${virtualizer.getTotalSize()}px` }}>
              {virtualizer.getVirtualItems().map((item) => (
                <div
                  key={leads[item.index].id}
                  className="virtual-item"
                  style={{ transform: `translateY(${item.start}px)` }}
                >
                  <LeadRow lead={leads[item.index]} onDeleteClick={setPendingDelete} />
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {totalPages > 1 ? (
        <div className="pager">
          <button
            type="button"
            className="btn-secondary"
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
          >
            Previous
          </button>
          <span className="muted">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            className="btn-secondary"
            disabled={page >= totalPages}
            onClick={() => onPageChange(page + 1)}
          >
            Next
          </button>
        </div>
      ) : null}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete lead?"
        message={
          pendingDelete
            ? `Remove "${pendingDelete.title}" from your workspace? This cannot be undone.`
            : ""
        }
        busy={deleting}
        onConfirm={confirmDelete}
        onCancel={() => {
          if (!deleting) {
            setPendingDelete(null);
          }
        }}
      />
    </article>
  );
}
