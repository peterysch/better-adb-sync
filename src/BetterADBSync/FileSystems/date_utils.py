import datetime
import re


def datetime_string_to_posix_timestamp(date_str: str) -> float:
    """
    Parse a 'YYYY-MM-DD HH:MM' timestamp string in local time to a POSIX timestamp.
    Supports dates before 1970 on Windows where naive datetime.timestamp() raises OSError.
    """
    pattern = r"^(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})$"
    match = re.match(pattern, date_str)
    if not match:
        raise ValueError(f"Invalid date: {date_str} expected format: YYYY-MM-DD HH:MM")

    year, month, day, hour, minute = map(int, match.groups())
    dt = datetime.datetime(year, month, day, hour, minute)
    try:
        return dt.timestamp()
    except (OSError, OverflowError, ValueError):
        local_tz = datetime.datetime.now().astimezone().tzinfo
        return dt.replace(tzinfo=local_tz).timestamp()


def posix_timestamp_to_local_datetime(timestamp: float) -> datetime.datetime:
    """
    Convert a POSIX timestamp to a local datetime, supporting pre-1970 dates on Windows.
    """
    try:
        return datetime.datetime.fromtimestamp(timestamp)
    except (OSError, OverflowError, ValueError):
        local_tz = datetime.datetime.now().astimezone().tzinfo
        return (
            datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
            + datetime.timedelta(seconds=timestamp)
        ).astimezone(local_tz)
