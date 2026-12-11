"""Custom methods from us.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import (
    FRIDAY,
    MONDAY,
    SATURDAY,
    SUNDAY,
    THURSDAY,
    add_days,
    weekday,
)
from holidays_py._engine.methods._util import nth_weekday
from holidays_py._engine.registry import MethodArgs, register_method

_ROSH_HASHANAH = {
    2014: dt.date(2014, 9, 25),
    2015: dt.date(2015, 9, 14),
    2016: dt.date(2016, 10, 3),
    2017: dt.date(2017, 9, 21),
    2018: dt.date(2018, 9, 10),
    2019: dt.date(2019, 9, 30),
    2020: dt.date(2020, 9, 19),
}

_YOM_KIPPUR = {
    2014: dt.date(2014, 10, 4),
    2015: dt.date(2015, 9, 23),
    2016: dt.date(2016, 10, 12),
    2017: dt.date(2017, 9, 30),
    2018: dt.date(2018, 9, 19),
    2019: dt.date(2019, 10, 9),
    2020: dt.date(2020, 9, 28),
}


def _christmas_eve_holiday(a: MethodArgs) -> dt.date | None:
    if a.date is None:
        return None
    match weekday(a.date):
        case 6:
            return add_days(a.date, -1)
        case 0:
            return add_days(a.date, -2)
    return a.date


def _georgia_state_holiday(a: MethodArgs) -> dt.date:
    """Monday on or before April 26."""
    d = dt.date(a.year, a.month, 26)
    return add_days(d, -((weekday(d) - MONDAY) % 7))


def _lee_jackson_day(a: MethodArgs) -> dt.date:
    """Friday before the third Monday in January."""
    return add_days(nth_weekday(a.year, a.month, 3, MONDAY), -((MONDAY - FRIDAY) % 7))


def _election_day(year: int) -> dt.date:
    """Tuesday after the first Monday of November."""
    return add_days(nth_weekday(year, 11, 1, MONDAY), 1)


def _day_after_thanksgiving(a: MethodArgs) -> dt.date:
    return add_days(nth_weekday(a.year, 11, 4, THURSDAY), 1)


def _juneteenth(a: MethodArgs) -> dt.date | None:
    """Juneteenth's observed date, which depends on the requested region.

    Utah moves it to a Monday from either direction: Tuesday to Friday back to
    the preceding Monday, Saturday and Sunday forward to the next one.
    Everywhere else it behaves as to_weekday_if_weekend.
    """
    if a.date is None:
        return None
    w = weekday(a.date)
    if a.region == "us_ut":
        if w == SUNDAY:
            return add_days(a.date, 1)
        if w == SATURDAY:
            return add_days(a.date, 2)
        return add_days(a.date, -(w - MONDAY))
    if w == SUNDAY:
        return add_days(a.date, 1)
    if w == SATURDAY:
        return add_days(a.date, -1)
    return a.date


def _independence_day(a: MethodArgs) -> dt.date | None:
    """Independence Day's observed date, which depends on the requested region.

    Rhode Island moves a weekend date to the following Monday, Texas never
    moves it, and everywhere else uses the nearest weekday.
    """
    if a.date is None:
        return None
    w = weekday(a.date)
    if a.region == "us_tx":
        return a.date
    if w == SATURDAY:
        return add_days(a.date, 2 if a.region == "us_ri" else -1)
    if w == SUNDAY:
        return add_days(a.date, 1)
    return a.date


register_method("christmas_eve_holiday", _christmas_eve_holiday)
register_method("rosh_hashanah", lambda a: _ROSH_HASHANAH.get(a.year))
register_method("yom_kippur", lambda a: _YOM_KIPPUR.get(a.year))
register_method("georgia_state_holiday", _georgia_state_holiday)
register_method("lee_jackson_day", _lee_jackson_day)
register_method("election_day", lambda a: _election_day(a.year))
register_method(
    "even_year_election_day", lambda a: _election_day(a.year) if a.year % 2 == 0 else None
)
# Inauguration Day is January 20 in years after a presidential election.
register_method(
    "us_inauguration_day", lambda a: dt.date(a.year, 1, 20) if a.year % 4 == 1 else None
)
register_method("day_after_thanksgiving", _day_after_thanksgiving)
register_method("juneteenth_national_independence_day", _juneteenth)
register_method("independence_day", _independence_day)
