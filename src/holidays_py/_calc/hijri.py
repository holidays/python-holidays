"""The arithmetic (tabular) Islamic calendar."""

from __future__ import annotations

import datetime as dt

# _HIJRI_EPOCH_JDN is the Julian day number of 1 Muharram 1 AH minus one day,
# the civil epoch (Friday 16 July 622 CE, proleptic Julian). Ported from
# Holidays::DateCalculator::HijriDate::EPOCH_JDN in the Ruby holidays gem.
_HIJRI_EPOCH_JDN = 1948439

# _ORDINAL_OFFSET converts a Julian day number to a proleptic Gregorian
# ordinal, as date.fromordinal counts them (0001-01-01 is ordinal 1).
_ORDINAL_OFFSET = 1721425


def hijri_to_gregorian(hijri_year: int, hijri_month: int, hijri_day: int) -> dt.date:
    """hijri_to_gregorian converts a tabular Islamic calendar date to Gregorian.

    Months alternate 30 and 29 days, and leap years add a day to the twelfth
    month on a fixed 11-of-30 cycle. This is purely arithmetic, so it can land
    a day (occasionally two) either side of a locally proclaimed date. Callers
    that need the proclaimed date layer their own override table on top.
    """
    return dt.date.fromordinal(_hijri_to_jdn(hijri_year, hijri_month, hijri_day) - _ORDINAL_OFFSET)


def hijri_year_occurrence(gregorian_year: int, hijri_month: int, hijri_day: int) -> dt.date | None:
    """hijri_year_occurrence returns the earliest gregorian_year date of a fixed Hijri date.

    A fixed Hijri date drifts about 11 days earlier each Gregorian year, so
    about once every 33 years it falls twice in one Gregorian year. Only the
    earlier occurrence is returned (see hijri_year_occurrences for both), or
    None when there is none.
    """
    occurrences = hijri_year_occurrences(gregorian_year, hijri_month, hijri_day)
    return occurrences[0] if occurrences else None


def hijri_year_occurrences(gregorian_year: int, hijri_month: int, hijri_day: int) -> list[dt.date]:
    """hijri_year_occurrences returns every gregorian_year date of a Hijri date, earliest first."""
    candidate = gregorian_year - 579
    out = []
    for hijri_year in (candidate - 1, candidate, candidate + 1):
        d = hijri_to_gregorian(hijri_year, hijri_month, hijri_day)
        if d.year == gregorian_year:
            out.append(d)
    return out


def _hijri_to_jdn(year: int, month: int, day: int) -> int:
    return (
        day
        + (59 * (month - 1) + 1) // 2
        + (year - 1) * 354
        + (3 + 11 * year) // 30
        + _HIJRI_EPOCH_JDN
    )
