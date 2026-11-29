"""Custom methods from nz.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import FRIDAY, MONDAY, SUNDAY, TUESDAY, add_days, weekday
from holidays_py._engine.registry import MethodArgs, register_method


def _closest_monday(a: MethodArgs) -> dt.date | None:
    """Sunday and Friday to Saturday move forward to Monday, Tuesday to Thursday move back."""
    if a.date is None:
        return None
    w = weekday(a.date)
    if w == SUNDAY:
        return add_days(a.date, 1)
    if w <= 4:
        return add_days(a.date, -(w - MONDAY))
    return add_days(a.date, 8 - w)


def _nz_canterbury_anniversary(a: MethodArgs) -> dt.date:
    """The second Friday after the first Tuesday of November (Show Day)."""
    d = dt.date(a.year, 11, 1)
    d = add_days(d, (TUESDAY - weekday(d)) % 7)
    d = add_days(d, 1)
    d = add_days(d, (FRIDAY - weekday(d)) % 7)
    return add_days(d, 7)


# Matariki is set in New Zealand legislation each year; these are the legislated dates.
_MATARIKI = {
    2022: dt.date(2022, 6, 24),
    2023: dt.date(2023, 7, 14),
    2024: dt.date(2024, 6, 28),
    2025: dt.date(2025, 6, 20),
    2026: dt.date(2026, 7, 10),
    2027: dt.date(2027, 6, 25),
    2028: dt.date(2028, 7, 14),
    2029: dt.date(2029, 7, 6),
    2030: dt.date(2030, 6, 21),
    2031: dt.date(2031, 7, 11),
    2032: dt.date(2032, 7, 2),
    2033: dt.date(2033, 6, 24),
    2034: dt.date(2034, 7, 7),
    2035: dt.date(2035, 6, 29),
    2036: dt.date(2036, 7, 18),
    2037: dt.date(2037, 7, 10),
    2038: dt.date(2038, 6, 25),
    2039: dt.date(2039, 7, 15),
    2040: dt.date(2040, 7, 6),
    2041: dt.date(2041, 7, 19),
    2042: dt.date(2042, 7, 11),
    2043: dt.date(2043, 7, 3),
    2044: dt.date(2044, 6, 24),
    2045: dt.date(2045, 7, 7),
    2046: dt.date(2046, 6, 29),
    2047: dt.date(2047, 7, 19),
    2048: dt.date(2048, 7, 3),
    2049: dt.date(2049, 6, 25),
    2050: dt.date(2050, 7, 15),
    2051: dt.date(2051, 6, 30),
    2052: dt.date(2052, 6, 21),
}

register_method("closest_monday", _closest_monday)
register_method("previous_friday", lambda a: None if a.date is None else add_days(a.date, -3))
register_method("next_week", lambda a: None if a.date is None else add_days(a.date, 7))
register_method("nz_canterbury_anniversary", _nz_canterbury_anniversary)
register_method("matariki", lambda a: _MATARIKI.get(a.year))
