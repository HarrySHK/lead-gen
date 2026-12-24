SCHEDULE_NONE = "none"
SCHEDULE_DAILY = "daily"
SCHEDULE_WEEKLY = "weekly"
SCHEDULE_INTERVAL_DAYS = "interval_days"

SCHEDULE_KINDS = frozenset(
    {
        SCHEDULE_NONE,
        SCHEDULE_DAILY,
        SCHEDULE_WEEKLY,
        SCHEDULE_INTERVAL_DAYS,
    }
)
