from datetime import datetime, timezone


def is_expired(expires_at: datetime | None, now: datetime | None = None) -> bool:
    if expires_at is None:
        return True
    current = now or datetime.now(timezone.utc)
    # PyMongo decodes UTC dates as naive datetimes unless tz_aware=True.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return expires_at <= current
