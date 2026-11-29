"""Custom methods from co.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import MONDAY, add_days, weekday
from holidays_py._engine.registry import Method, MethodArgs, register_method


def _roll_to_following_monday(d: dt.date) -> dt.date:
    return add_days(d, (MONDAY - weekday(d)) % 7)


def _following_monday_if_not_monday(a: MethodArgs) -> dt.date | None:
    return None if a.date is None else _roll_to_following_monday(a.date)


def _anchor(month: int, day: int) -> Method:
    return lambda a: _roll_to_following_monday(dt.date(a.year, month, day))


register_method("to_following_monday_if_not_monday", _following_monday_if_not_monday)
register_method("epiphany", _anchor(1, 6))
register_method("saint_josephs_day", _anchor(3, 19))
register_method("saint_peter_and_saint_paul", _anchor(6, 29))
register_method("assumption_of_mary", _anchor(8, 15))
register_method("columbus_day", _anchor(10, 12))
register_method("all_saints_day", _anchor(11, 1))
register_method("independence_of_cartagena", _anchor(11, 11))
