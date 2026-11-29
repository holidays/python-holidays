"""Small date helpers with the calendar semantics the definitions assume."""

from __future__ import annotations

import datetime as dt

# Weekday numbers follow the definitions (and Ruby/Go) convention, where
# Sunday is 0 and Saturday is 6, not Python's Monday-is-0 date.weekday().
SUNDAY = 0
MONDAY = 1
TUESDAY = 2
WEDNESDAY = 3
THURSDAY = 4
FRIDAY = 5
SATURDAY = 6


def make_date(year: int, month: int, day: int) -> dt.date:
    """make_date builds a date, normalizing an out-of-range month or day.

    Month 13 is January of the next year, month 0 is December of the previous
    one, and day 30 of February is March 1 or 2, the same way Go's time.Date
    and Ruby's date arithmetic roll over. The definitions rely on this for a
    few rules (for example a forced year turning February 29 into March 1).
    """
    year += (month - 1) // 12
    month = (month - 1) % 12 + 1
    return dt.date(year, month, 1) + dt.timedelta(days=day - 1)


def add_days(d: dt.date, days: int) -> dt.date:
    """add_days returns d shifted by days (negative moves backwards)."""
    return d + dt.timedelta(days=days)


def weekday(d: dt.date) -> int:
    """weekday returns d's day of the week with Sunday as 0 and Saturday as 6."""
    return (d.weekday() + 1) % 7


def is_leap_year(year: int) -> bool:
    """is_leap_year reports whether year is a Gregorian leap year."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
