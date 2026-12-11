"""Equinox and solstice day approximation."""

from __future__ import annotations

import datetime as dt
import math

from holidays_py._errors import UnsupportedYearError

SolarTermBase = tuple[tuple[int, int, float], ...]
"""SolarTermBase is (first_year, last_year, base) ranges for one equinox or solstice."""


def solar_term_day(year: int, month: int, base: SolarTermBase) -> dt.date:
    """solar_term_day returns the date of an equinox or solstice in month of year.

    It uses floor(base + 0.242194*(year-1980) - floor((year-1980)/4)), with
    base taken from the range in base that covers year. A year outside every
    range raises UnsupportedYearError.
    """
    for lo, hi, b in base:
        if lo <= year <= hi:
            diff = year - 1980
            return dt.date(year, month, math.floor(b + 0.242194 * diff - math.floor(diff / 4)))
    raise UnsupportedYearError(f"solar term: year {year} out of supported range")
