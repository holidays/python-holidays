"""Custom methods from ie.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import FRIDAY, MONDAY, add_days, weekday
from holidays_py._engine.registry import MethodArgs, register_method


def _ie_st_brigids_day(a: MethodArgs) -> dt.date:
    """February 1 when it is a Friday, otherwise the first Monday on or after it."""
    d = dt.date(a.year, 2, 1)
    if weekday(d) == FRIDAY:
        return d
    return add_days(d, (MONDAY - weekday(d)) % 7)


register_method("ie_st_brigids_day", _ie_st_brigids_day)
