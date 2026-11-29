"""The weekend-shifting observance rules from holidays/definitions METHODS.yml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import MONDAY, SATURDAY, SUNDAY, add_days, is_leap_year, weekday


def to_monday_if_sunday(d: dt.date) -> dt.date:
    """to_monday_if_sunday returns the next Monday if d is a Sunday, otherwise d."""
    return add_days(d, 1) if weekday(d) == SUNDAY else d


def to_monday_if_weekend(d: dt.date) -> dt.date:
    """to_monday_if_weekend rolls Saturday and Sunday forward to Monday."""
    match weekday(d):
        case 6:
            return add_days(d, 2)
        case 0:
            return add_days(d, 1)
    return d


def to_weekday_if_weekend(d: dt.date) -> dt.date:
    """to_weekday_if_weekend rolls Saturday back to Friday and Sunday forward to Monday."""
    match weekday(d):
        case 6:
            return add_days(d, -1)
        case 0:
            return add_days(d, 1)
    return d


def to_weekday_if_boxing_weekend(d: dt.date) -> dt.date:
    """to_weekday_if_boxing_weekend handles Boxing Day observance.

    Saturday and Sunday roll forward two days (to Monday and Tuesday). Monday
    rolls forward one day, for when Christmas Day's observance has already
    taken the Monday.
    """
    w = weekday(d)
    if w in (SATURDAY, SUNDAY):
        return add_days(d, 2)
    if w == MONDAY:
        return add_days(d, 1)
    return d


def to_tuesday_if_sunday_or_monday_if_saturday(d: dt.date) -> dt.date:
    """to_tuesday_if_sunday_or_monday_if_saturday observes Saturday on Monday, Sunday on Tuesday."""
    if weekday(d) in (SATURDAY, SUNDAY):
        return add_days(d, 2)
    return d


def to_the_weekday_after(d: dt.date) -> dt.date:
    """to_the_weekday_after returns the day after d, skipping Sundays but not Saturdays.

    It is to_monday_if_sunday(to_monday_if_sunday(d) + 1).
    """
    return to_monday_if_sunday(add_days(to_monday_if_sunday(d), 1))


def to_the_second_weekday_after(d: dt.date) -> dt.date:
    """to_the_second_weekday_after is to_monday_if_sunday(to_the_weekday_after(d) + 1)."""
    return to_monday_if_sunday(add_days(to_the_weekday_after(d), 1))


def to_previous_day_if_leap_year(d: dt.date) -> dt.date:
    """to_previous_day_if_leap_year shifts d back one day in leap years."""
    return add_days(d, -1) if is_leap_year(d.year) else d
