"""Western and Orthodox Easter."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import add_days


def easter(year: int) -> dt.date:
    """easter returns Gregorian Easter Sunday using the anonymous Gregorian algorithm."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    ll = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ll) // 451
    month = (h + ll - 7 * m + 114) // 31
    day = ((h + ll - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def orthodox_easter_julian(year: int) -> dt.date:
    """orthodox_easter_julian returns Orthodox Easter Sunday as a Julian calendar date.

    The result is the unconverted Julian month and day (Meeus's Julian
    algorithm), labelled with the Gregorian year, for churches that observe
    Easter on the Julian date.
    """
    a = year % 4
    b = year % 7
    c = year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month = (d + e + 114) // 31
    day = ((d + e + 114) % 31) + 1
    return dt.date(year, month, day)


def orthodox_easter(year: int) -> dt.date:
    """orthodox_easter returns Orthodox Easter Sunday in the Gregorian calendar."""
    return add_days(orthodox_easter_julian(year), _julian_to_gregorian_offset(year))


def _julian_to_gregorian_offset(year: int) -> int:
    century = year // 100
    return century - century // 4 - 2
