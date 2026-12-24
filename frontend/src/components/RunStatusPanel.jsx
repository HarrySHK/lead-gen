const PHASE_LABELS = {
  starting: "Starting scrape",
  polling: "Searching Google Maps",
  streaming: "Loading results as they arrive",
  maps_done: "Maps search finished",
  ingesting: "Saving businesses to your list",
  completed: "Scrape finished",
};

function progressFromRun(run) {
  if (!run) {
    return 0;
  }
  const rows = Number(run.stats?.rows) || 0;
  const rowBoost = Math.min(25, Math.log10(rows + 1) * 12);

  if (run.status === "completed") {
    return 100;
  }
  if (run.status === "failed" || run.status === "cancelled") {
    return Math.min(92, 35 + rowBoost);
  }
  if (run.status === "queued") {
    return 8;
  }
  if (run.status !== "running") {
    return 12;
  }

  const phase = run.stats?.phase || "";

  if (phase === "ingesting") {
    return Math.min(95, 72 + rowBoost);
  }
  if (phase === "streaming") {
    return Math.min(90, 50 + rowBoost);
  }
  if (phase === "maps_done") {
    return 68;
  }

  const gosom = (run.stats?.gosom_status || "").toLowerCase();
  if (gosom === "working" || gosom === "pending") {
    return Math.min(55, 35 + rowBoost);
  }
  if (gosom === "ok") {
    return 68;
  }
  return 30;
}

function captionFromRun(run, progress) {
  const phase = run.stats?.phase;
  const phaseText = PHASE_LABELS[phase];
  const rows = run.stats?.rows;
  const rowHint = typeof rows === "number" && rows > 0 ? ` · ${rows} saved` : "";
  if (phaseText) {
    return `${progress}% — ${phaseText}${rowHint}`;
  }
  return `${progress}% — ${run.status}${rowHint}`;
}

export default function RunStatusPanel({ run }) {
  if (!run) {
    return (
      <article className="panel">
        <h2>Run status</h2>
        <p className="muted">Start a scrape to see live progress.</p>
      </article>
    );
  }

  const stats = run.stats || {};
  const tone =
    run.status === "completed" ? "ok" : run.status === "failed" ? "warn" : "neutral";
  const progress = progressFromRun(run);

  return (
    <article className="panel">
      <h2>Run status</h2>
      <div className="progress-track" aria-hidden="true">
        <div className="progress-fill" style={{ width: `${progress}%` }} />
      </div>
      <p className="progress-caption">{captionFromRun(run, progress)}</p>

      <div className="status-row">
        <span className="status-label">Status</span>
        <span className={`status-value tone-${tone}`}>{run.status}</span>
      </div>
      {run.trigger ? (
        <div className="status-row">
          <span className="status-label">Trigger</span>
          <span className="status-value">{run.trigger}</span>
        </div>
      ) : null}
      <div className="status-row">
        <span className="status-label">Run ID</span>
        <span className="status-value run-id">{run.id}</span>
      </div>
      {stats.gosom_status ? (
        <div className="status-row">
          <span className="status-label">Maps job</span>
          <span className="status-value">{stats.gosom_status}</span>
        </div>
      ) : null}
      {typeof stats.rows === "number" ? (
        <div className="status-row">
          <span className="status-label">Rows ingested</span>
          <span className="status-value">{stats.rows}</span>
        </div>
      ) : null}
      {typeof stats.created === "number" ? (
        <div className="status-row">
          <span className="status-label">New leads</span>
          <span className="status-value">{stats.created}</span>
        </div>
      ) : null}
      {typeof stats.enrichment_queued === "number" ? (
        <div className="status-row">
          <span className="status-label">Enrichment queued</span>
          <span className="status-value">{stats.enrichment_queued}</span>
        </div>
      ) : null}
      {typeof stats.max_leads === "number" && stats.max_leads > 0 ? (
        <div className="status-row">
          <span className="status-label">Lead target</span>
          <span className="status-value">{stats.max_leads}</span>
        </div>
      ) : null}
      {run.status === "running" ? (
        <p className="muted run-hint">
          Scrape runs in Docker and keeps going if you lock the PC or switch tabs. Refresh updates
          automatically when you return. Businesses appear in the table as they are saved.
        </p>
      ) : null}
      {run.error_message && run.status === "failed" ? (
        <p className="form-error">{run.error_message}</p>
      ) : null}
      {run.error_message && run.status === "completed" ? (
        <p className="muted run-notice">{run.error_message}</p>
      ) : null}
    </article>
  );
}
