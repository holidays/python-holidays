"""Nth and last weekday of a month."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import add_days, make_date, weekday


def day_of_month(year: int, month: int, week: int, wday: int) -> dt.date | None:
    """day_of_month returns the date of the week-th wday in (year, month).

    week -1 is the last occurrence and 1..5 count from the start. wday uses
    Sunday as 0. It returns None when the month has no such day, for example a
    fifth Monday in a month with only four.
    """
    if week == -1:
        last = add_days(make_date(year, month + 1, 1), -1)
        return add_days(last, -((weekday(last) - wday + 7) % 7))
    first = make_date(year, month, 1)
    candidate = make_date(year, month, 1 + (wday - weekday(first) + 7) % 7 + (week - 1) * 7)
    if candidate.month != first.month:
        return None
    return candidate
