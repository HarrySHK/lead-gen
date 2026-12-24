import { useCallback, useEffect, useRef, useState } from "react";
import { fetchSalesNavImport, fetchSalesNavImports, uploadSalesNavCsv } from "../api/client.js";

const POLL_MS = 3000;
const TERMINAL = new Set(["completed", "failed"]);

export default function SalesNavImportPanel({ onImportActive }) {
  const [batches, setBatches] = useState([]);
  const [activeBatch, setActiveBatch] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const fileRef = useRef(null);

  const loadBatches = useCallback(async () => {
    try {
      const data = await fetchSalesNavImports();
      setBatches(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load imports");
    }
  }, []);

  useEffect(() => {
    loadBatches();
  }, [loadBatches]);

  useEffect(() => {
    if (!activeBatch?.id || TERMINAL.has(activeBatch.status)) {
      return undefined;
    }

    const timer = setInterval(async () => {
      try {
        const fresh = await fetchSalesNavImport(activeBatch.id);
        setActiveBatch(fresh);
        if (TERMINAL.has(fresh.status)) {
          await loadBatches();
          if (onImportActive) {
            onImportActive(fresh);
          }
        }
      } catch {
        // keep polling until terminal or user leaves
      }
    }, POLL_MS);

    return () => clearInterval(timer);
  }, [activeBatch?.id, activeBatch?.status, loadBatches, onImportActive]);

  async function handleUpload(event) {
    event.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) {
      setError("Choose a CSV file first");
      return;
    }

    setUploading(true);
    setError("");
    try {
      const response = await uploadSalesNavCsv(file);
      setActiveBatch(response.batch);
      if (onImportActive) {
        onImportActive(response.batch);
      }
      fileRef.current.value = "";
      await loadBatches();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  function renderStats(stats) {
    if (!stats) {
      return null;
    }
    const parts = [
      stats.total !== undefined ? `${stats.total} rows` : null,
      stats.created !== undefined ? `${stats.created} new` : null,
      stats.processed !== undefined ? `${stats.processed} processed` : null,
      stats.domain_resolved !== undefined ? `${stats.domain_resolved} websites` : null,
      stats.failed ? `${stats.failed} failed` : null,
    ].filter(Boolean);
    return parts.join(" · ");
  }

  return (
    <article className="panel panel-wide">
      <div className="panel-head">
        <h2>Sales Navigator import</h2>
        <button type="button" className="btn-secondary btn-compact" onClick={loadBatches}>
          Refresh
        </button>
      </div>
      <p className="muted">
        Upload a Sales Navigator CSV (Full Name, Title, Company, Location, LinkedIn Profile). Rows
        are processed in parallel (up to worker concurrency). We resolve websites via CSV, Apollo,
        and domain guesses first; Maps is only used as a fallback. Then the usual enrichment runs
        (website crawl, email patterns, Apollo/Hunter).
      </p>

      <form className="import-upload-form" onSubmit={handleUpload}>
        <label className="field">
          <span>CSV file</span>
          <input ref={fileRef} type="file" accept=".csv,text/csv" disabled={uploading} />
        </label>
        <button type="submit" className="btn-primary" disabled={uploading}>
          {uploading ? "Uploading…" : "Upload & enrich"}
        </button>
      </form>

      {error ? <p className="form-error">{error}</p> : null}

      {activeBatch ? (
        <div className="import-active-status">
          <strong>{activeBatch.filename}</strong>
          <span className="muted">
            {activeBatch.status} — {renderStats(activeBatch.stats)}
          </span>
          {activeBatch.error_message ? (
            <p className="form-error">{activeBatch.error_message}</p>
          ) : null}
        </div>
      ) : null}

      {batches.length > 0 ? (
        <ul className="profile-list import-batch-list">
          {batches.map((batch) => (
            <li key={batch.id} className="profile-list-item">
              <div className="profile-list-main">
                <strong>{batch.filename}</strong>
                <span className="muted">{batch.status}</span>
                <span className="muted">{renderStats(batch.stats)}</span>
              </div>
              <div className="profile-list-actions">
                <button
                  type="button"
                  className="btn-secondary btn-compact"
                  onClick={() => {
                    setActiveBatch(batch);
                    if (onImportActive) {
                      onImportActive(batch);
                    }
                  }}
                >
                  View in leads
                </button>
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </article>
  );
}
