const WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function scheduleKindLabel(kind) {
  if (kind === "daily") {
    return "Daily";
  }
  if (kind === "weekly") {
    return "Weekly";
  }
  if (kind === "interval_days") {
    return "Every N days";
  }
  return "Off";
}

export function formatScheduleSummary(schedule) {
  if (!schedule?.enabled) {
    return "Not scheduled";
  }
  const time = schedule.time_utc ? `${schedule.time_utc} UTC` : "";
  if (schedule.kind === "daily") {
    return `Daily at ${time}`;
  }
  if (schedule.kind === "weekly") {
    const day = WEEKDAY_LABELS[schedule.weekday] || "?";
    return `${day} at ${time}`;
  }
  if (schedule.kind === "interval_days") {
    return `Every ${schedule.interval_days} days at ${time}`;
  }
  return "Scheduled";
}

export function formatNextRun(iso) {
  if (!iso) {
    return "—";
  }
  try {
    return new Date(iso).toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return iso;
  }
}
