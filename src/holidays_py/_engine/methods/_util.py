"""Helpers shared by several countries' methods."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import SATURDAY, add_days, weekday
from holidays_py._calc.day_of_month import day_of_month


def nth_weekday(year: int, month: int, week: int, wday: int) -> dt.date:
    """nth_weekday is day_of_month for a week that always exists (1..4 or -1)."""
    d = day_of_month(year, month, week, wday)
    assert d is not None, (year, month, week, wday)
    return d


def next_saturday_on_or_after(year: int, month: int, day: int) -> dt.date:
    """next_saturday_on_or_after returns the first Saturday on or after year-month-day."""
    d = dt.date(year, month, day)
    return add_days(d, (SATURDAY - weekday(d)) % 7)
