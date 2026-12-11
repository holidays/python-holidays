"""Custom methods from cl.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import FRIDAY, MONDAY, THURSDAY, TUESDAY, WEDNESDAY, add_days, weekday
from holidays_py._engine.registry import MethodArgs, register_method
from holidays_py._engine.solar import SolarTermBase, solar_term_day

_WINTER_SOLSTICE_BASE: SolarTermBase = ((2022, 2099, 21.019),)


def _roll_nearest_monday(d: dt.date) -> dt.date:
    """Tuesday to Thursday move back to Monday, Friday moves forward to Monday."""
    w = weekday(d)
    if w in (TUESDAY, WEDNESDAY, THURSDAY):
        return add_days(d, -(w - MONDAY))
    if w == FRIDAY:
        return add_days(d, 3)
    return d


def _other_churches_day(a: MethodArgs) -> dt.date:
    d = dt.date(a.year, 10, 31)
    w = weekday(d)
    if w == TUESDAY:
        return add_days(d, -4)
    if w == WEDNESDAY:
        return add_days(d, 2)
    return d


def _indigenous_peoples_day(a: MethodArgs) -> dt.date:
    if a.year == 2021:
        return dt.date(2021, 6, 21)
    return solar_term_day(a.year, 6, _WINTER_SOLSTICE_BASE)


register_method("st_peter_st_paul_cl", lambda a: _roll_nearest_monday(dt.date(a.year, 6, 29)))
register_method("columbus_day_cl", lambda a: _roll_nearest_monday(dt.date(a.year, 10, 12)))
register_method("other_churches_day_cl", _other_churches_day)
register_method("indigenous_peoples_day_cl", _indigenous_peoples_day)
