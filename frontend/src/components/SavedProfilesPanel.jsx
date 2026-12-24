import { useCallback, useEffect, useState } from "react";
import { deleteProfile, fetchProfiles, startProfileRun, updateProfileSchedule } from "../api/client.js";
import { formatNextRun, formatScheduleSummary } from "../utils/schedule.js";
import ConfirmDialog from "./ConfirmDialog.jsx";

const EMPTY_SCHEDULE = {
  enabled: false,
  kind: "daily",
  time_utc: "06:00",
  weekday: 0,
  interval_days: 3,
};

export default function SavedProfilesPanel({ onRunStarted }) {
  const [profiles, setProfiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editingId, setEditingId] = useState("");
  const [draft, setDraft] = useState(EMPTY_SCHEDULE);
  const [saving, setSaving] = useState(false);
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadProfiles = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchProfiles();
      setProfiles(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load profiles");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProfiles();
  }, [loadProfiles]);

  function beginEdit(profile) {
    const schedule = profile.schedule || EMPTY_SCHEDULE;
    setEditingId(profile.id);
    setDraft({
      enabled: schedule.enabled,
      kind: schedule.kind === "none" ? "daily" : schedule.kind,
      time_utc: schedule.time_utc || "06:00",
      weekday: schedule.weekday ?? 0,
      interval_days: schedule.interval_days ?? 3,
    });
  }

  async function saveSchedule(profileId) {
    setSaving(true);
    setError("");
    try {
      const payload = {
        enabled: draft.enabled,
        kind: draft.enabled ? draft.kind : "none",
        time_utc: draft.time_utc,
        weekday: draft.kind === "weekly" ? Number(draft.weekday) : null,
        interval_days: draft.kind === "interval_days" ? Number(draft.interval_days) : null,
      };
      await updateProfileSchedule(profileId, payload);
      setEditingId("");
      await loadProfiles();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update schedule");
    } finally {
      setSaving(false);
    }
  }

  async function handleRunNow(profileId) {
    setError("");
    try {
      const response = await startProfileRun(profileId);
      onRunStarted(response.run);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start run");
    }
  }

  async function confirmDeleteProfile() {
    if (!pendingDelete) {
      return;
    }
    setDeleting(true);
    setError("");
    try {
      await deleteProfile(pendingDelete.id);
      setPendingDelete(null);
      if (editingId === pendingDelete.id) {
        setEditingId("");
      }
      await loadProfiles();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete profile");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <article className="panel panel-wide">
      <div className="panel-head">
        <h2>Saved profiles &amp; schedules</h2>
        <button type="button" className="btn-secondary btn-compact" onClick={loadProfiles}>
          Refresh
        </button>
      </div>
      <p className="muted">
        Scheduled profiles run automatically at the times you configure (UTC).
      </p>

      {loading ? <p className="muted">Loading profiles…</p> : null}
      {error ? <p className="form-error">{error}</p> : null}

      {!loading && profiles.length === 0 ? (
        <p className="muted">No saved profiles yet — start a scrape to create one.</p>
      ) : null}

      <ul className="profile-list">
        {profiles.map((profile) => {
          const isEditing = editingId === profile.id;
          const location = [profile.city, profile.state, profile.country].filter(Boolean).join(", ");
          return (
            <li key={profile.id} className="profile-list-item">
              <div className="profile-list-main">
                <strong>{profile.name}</strong>
                <span className="muted">{location || "—"}</span>
                <span>{formatScheduleSummary(profile.schedule)}</span>
                <span className="muted">Next: {formatNextRun(profile.schedule?.next_run_at)}</span>
              </div>
              <div className="profile-list-actions">
                <button type="button" className="btn-secondary btn-compact" onClick={() => handleRunNow(profile.id)}>
                  Run now
                </button>
                <button type="button" className="btn-secondary btn-compact" onClick={() => beginEdit(profile)}>
                  Schedule
                </button>
                <button
                  type="button"
                  className="btn-text-danger btn-compact"
                  onClick={() => setPendingDelete(profile)}
                >
                  Delete
                </button>
              </div>

              {isEditing ? (
                <div className="schedule-editor">
                  <label className="checkbox-field">
                    <input
                      type="checkbox"
                      checked={draft.enabled}
                      onChange={(e) => setDraft((d) => ({ ...d, enabled: e.target.checked }))}
                    />
                    <span>Enable recurring schedule</span>
                  </label>

                  {draft.enabled ? (
                    <>
                      <label className="field field-inline">
                        <span>Frequency</span>
                        <select
                          value={draft.kind}
                          onChange={(e) => setDraft((d) => ({ ...d, kind: e.target.value }))}
                        >
                          <option value="daily">Daily</option>
                          <option value="weekly">Weekly</option>
                          <option value="interval_days">Every N days</option>
                        </select>
                      </label>

                      <label className="field field-inline">
                        <span>Time (UTC)</span>
                        <input
                          type="time"
                          value={draft.time_utc}
                          onChange={(e) => setDraft((d) => ({ ...d, time_utc: e.target.value }))}
                        />
                      </label>

                      {draft.kind === "weekly" ? (
                        <label className="field field-inline">
                          <span>Weekday</span>
                          <select
                            value={draft.weekday}
                            onChange={(e) => setDraft((d) => ({ ...d, weekday: Number(e.target.value) }))}
                          >
                            <option value={0}>Monday</option>
                            <option value={1}>Tuesday</option>
                            <option value={2}>Wednesday</option>
                            <option value={3}>Thursday</option>
                            <option value={4}>Friday</option>
                            <option value={5}>Saturday</option>
                            <option value={6}>Sunday</option>
                          </select>
                        </label>
                      ) : null}

                      {draft.kind === "interval_days" ? (
                        <label className="field field-inline">
                          <span>Interval (days)</span>
                          <input
                            type="number"
                            min={1}
                            max={90}
                            value={draft.interval_days}
                            onChange={(e) =>
                              setDraft((d) => ({ ...d, interval_days: Number(e.target.value) }))
                            }
                          />
                        </label>
                      ) : null}
                    </>
                  ) : null}

                  <div className="schedule-editor-actions">
                    <button
                      type="button"
                      className="btn-primary btn-compact"
                      disabled={saving}
                      onClick={() => saveSchedule(profile.id)}
                    >
                      {saving ? "Saving…" : "Save schedule"}
                    </button>
                    <button
                      type="button"
                      className="btn-secondary btn-compact"
                      onClick={() => setEditingId("")}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete saved profile?"
        message={
          pendingDelete
            ? `Delete "${pendingDelete.name}" and its schedule? Past scrape runs linked to this profile will remain, but the profile will be removed.`
            : ""
        }
        busy={deleting}
        onConfirm={confirmDeleteProfile}
        onCancel={() => {
          if (!deleting) {
            setPendingDelete(null);
          }
        }}
      />
    </article>
  );
}
