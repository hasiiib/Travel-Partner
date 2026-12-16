"""Single source of "now" for the Dhaka-only service area.

Trip departure times are entered in the browser as Dhaka wall-clock values and
stored in naive ``DATETIME`` columns. Every comparison against them must use
Dhaka time, regardless of the host or container time zone (Docker images
default to UTC, which would shift every comparison by six hours).

Bangladesh has observed a fixed UTC+06:00 offset without daylight saving since
2009, so a fixed offset is exact and needs no tz database inside containers or
MySQL time-zone tables.
"""
from datetime import datetime, timedelta, timezone

SERVICE_UTC_OFFSET = "+06:00"
SERVICE_TZ = timezone(timedelta(hours=6), "Asia/Dhaka")


def service_now() -> datetime:
    """Return the current Dhaka wall-clock time as a naive datetime."""
    return datetime.now(SERVICE_TZ).replace(tzinfo=None)
