"""The Qingming solar term (Tomb-Sweeping Day)."""

from __future__ import annotations

import datetime as dt
import math

from holidays_py._errors import UnsupportedYearError


def qingming(year: int) -> dt.date:
    """qingming returns the Gregorian date of the Qingming solar term.

    It uses an astronomical approximation: a per-century base constant plus a
    linear drift, corrected for leap years. Qingming always falls on April 4
    or 5 in the supported range, 1900..2100. The formula is a day off in 2100
    only (the sun reaches 15 degrees at 00:45 on April 5 2100, Beijing time,
    per JPL DE440s), so that year is fixed. Other years raise
    UnsupportedYearError.
    """
    if 1900 <= year <= 1999:
        constant = 5.59
    elif 2000 <= year <= 2099:
        constant = 4.81
    elif year == 2100:
        return dt.date(2100, 4, 5)
    else:
        raise UnsupportedYearError(f"qingming: covers 1900..2100, got {year}")
    y = year % 100
    return dt.date(year, 4, math.floor(y * 0.2422 + constant) - y // 4)
