import julian
import datetime

DEFAULT_JULIAN_FORMAT = 'jd'

def to_julian(dt: datetime.datetime) -> float:
    return julian.to_jd(dt, fmt=DEFAULT_JULIAN_FORMAT)

def from_julian(jul: float, format: str = DEFAULT_JULIAN_FORMAT) -> datetime.datetime:
    return julian.from_jd(jul, fmt=format)

def is_julian(jul: float, format: str = DEFAULT_JULIAN_FORMAT) -> bool:
    try:
        dt = from_julian(jul, format)
        return isinstance(dt, datetime.datetime)
    except Exception:
        return False