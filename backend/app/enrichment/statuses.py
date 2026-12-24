PENDING = "pending"
IN_PROGRESS = "in_progress"
FOUND_OWNER_PHONE = "found_owner_phone"
FOUND_OWNER_NAME_ONLY = "found_owner_name_only"
FOUND_BUSINESS_PHONE_ONLY = "found_business_phone_only"
EXHAUSTED = "exhausted"

TERMINAL_STATUSES = frozenset(
    {
        FOUND_OWNER_PHONE,
        FOUND_OWNER_NAME_ONLY,
        FOUND_BUSINESS_PHONE_ONLY,
        EXHAUSTED,
    }
)
