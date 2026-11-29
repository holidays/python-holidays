"""Custom methods from ca.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import MONDAY, add_days, weekday
from holidays_py._engine.registry import MethodArgs, register_method


def _ca_victoria_day(a: MethodArgs) -> dt.date:
    """The Monday on or before May 24."""
    d = dt.date(a.year, 5, 24)
    return add_days(d, -((weekday(d) - MONDAY) % 7))


register_method("ca_victoria_day", _ca_victoria_day)
