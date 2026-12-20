"""The arithmetic Hebrew calendar."""

from __future__ import annotations

import datetime as dt

# _HEBREW_EPOCH_JDN is the Julian day number of 1 Tishrei of Hebrew year 1
# (Monday, 7 October 3761 BCE proleptic Julian).
_HEBREW_EPOCH_JDN = 347998

# _ORDINAL_OFFSET converts a Julian day number to a proleptic Gregorian
# ordinal, as date.fromordinal counts them (0001-01-01 is ordinal 1).
_ORDINAL_OFFSET = 1721425

# _TISHREI is the month in which the year number changes.
_TISHREI = 7


def hebrew_to_gregorian(hebrew_year: int, hebrew_month: int, hebrew_day: int) -> dt.date:
    """hebrew_to_gregorian converts a Hebrew calendar date to Gregorian.

    The calendar is arithmetic, as fixed since the 4th century. Unlike the
    Islamic calendar it does not depend on sightings or proclamations, so the
    result is exact. The algorithm is from Reingold and Dershowitz,
    "Calendrical Calculations".

    Months are numbered from Nisan = 1, while the year number changes at
    Tishrei = 7. Adar is 12, and Adar II, which only leap years have, is 13.
    """
    days_before_month = sum(
        _days_in_month(hebrew_year, month) for month in _months_before(hebrew_year, hebrew_month)
    )
    jdn = _new_year_jdn(hebrew_year) + days_before_month + hebrew_day - 1
    return dt.date.fromordinal(jdn - _ORDINAL_OFFSET)


def _months_before(year: int, month: int) -> list[int]:
    """_months_before lists the year's months before month, in order from Tishrei."""
    if month >= _TISHREI:
        return list(range(_TISHREI, month))
    last_month = 13 if _is_leap_year(year) else 12
    return [*range(_TISHREI, last_month + 1), *range(1, month)]


def _is_leap_year(year: int) -> bool:
    return (7 * year + 1) % 19 < 7


def _days_in_month(year: int, month: int) -> int:
    match month:
        case 2 | 4 | 6 | 10 | 13:
            return 29
        case 8:
            return 30 if _days_in_year(year) % 10 == 5 else 29
        case 9:
            return 29 if _days_in_year(year) % 10 == 3 else 30
        case 12:
            return 30 if _is_leap_year(year) else 29
        case _:
            return 30


def _days_in_year(year: int) -> int:
    return _new_year_jdn(year + 1) - _new_year_jdn(year)


def _new_year_jdn(year: int) -> int:
    """_new_year_jdn returns the Julian day number of Rosh Hashanah.

    On top of the weekday rule in _elapsed_days it is postponed when a year
    would otherwise have an impossible length.
    """
    current = _elapsed_days(year)
    jdn = _HEBREW_EPOCH_JDN + current
    if _elapsed_days(year + 1) - current == 356:
        return jdn + 2
    if current - _elapsed_days(year - 1) == 382:
        return jdn + 1
    return jdn


def _elapsed_days(year: int) -> int:
    """_elapsed_days counts the days from the epoch to the year's mean new moon of Tishrei.

    It is moved a day later when that would put Rosh Hashanah on a Sunday,
    Wednesday or Friday. An hour has 1080 parts, so a day has 25920 and a mean
    lunar month 29 days and 13753 parts.
    """
    months = (235 * year - 234) // 19
    days = 29 * months + (12084 + 13753 * months) // 25920
    return days + 1 if 3 * (days + 1) % 7 < 3 else days
