"""Lunar-to-solar conversion for the regions that celebrate lunar holidays."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.lunar_data import (
    CHINESE_LUNAR_YEAR_INFO,
    KOREAN_LUNAR_YEAR_INFO,
    LUNAR_DAYS_FOR_MONTH_TYPE,
    VIETNAMESE_LUNAR_YEAR_INFO,
)
from holidays_py._errors import HolidaysError, UnsupportedYearError

FIRST_LUNAR_YEAR = 1900
LAST_LUNAR_YEAR = 2100

# _SOLAR_START is the Gregorian date of lunar 1900-01-01 (Lunar New Year,
# January 31 1900). Every conversion is a day count from this anchor.
_SOLAR_START = dt.date(1900, 1, 31)

_TABLES: dict[str, tuple[tuple[int, ...], ...]] = {
    "kr": KOREAN_LUNAR_YEAR_INFO,
    "vn": VIETNAMESE_LUNAR_YEAR_INFO,
    "cn": CHINESE_LUNAR_YEAR_INFO,
    "hk": CHINESE_LUNAR_YEAR_INFO,
    "sg": CHINESE_LUNAR_YEAR_INFO,
}


def lunar_to_solar(year: int, month: int, day: int, region: str) -> dt.date:
    """lunar_to_solar converts a date in region's lunar calendar to Gregorian.

    The tables cover cn, hk, kr, sg and vn for lunar years 1900..2100 (cn, hk
    and sg share the Chinese table). Other years raise UnsupportedYearError,
    and other regions or an invalid month raise HolidaysError.
    """
    info = _TABLES.get(region)
    if info is None:
        raise HolidaysError(f"lunar_to_solar: no lunar table for region {region!r}")
    if not FIRST_LUNAR_YEAR <= year <= LAST_LUNAR_YEAR:
        raise UnsupportedYearError(
            f"lunar_to_solar: lunar calendar data for {region!r} covers lunar years "
            f"{FIRST_LUNAR_YEAR}..{LAST_LUNAR_YEAR}, got {year}"
        )
    if not 1 <= month <= 12:
        raise HolidaysError(f"lunar_to_solar: invalid lunar month {month}")
    year_diff = year - FIRST_LUNAR_YEAR
    days = sum(row[0] for row in info[:year_diff])
    days += sum(LUNAR_DAYS_FOR_MONTH_TYPE[info[year_diff][i + 1]][0] for i in range(month - 1))
    days += day - 1
    return _SOLAR_START + dt.timedelta(days=days)
