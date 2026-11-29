"""Custom methods from is.yaml (is_ because is is a Python keyword)."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import THURSDAY, add_days, weekday
from holidays_py._engine.registry import MethodArgs, register_method


def _is_sumardagurinn_fyrsti(a: MethodArgs) -> dt.date:
    """The first day of summer: the first Thursday after April 18."""
    d = dt.date(a.year, 4, 18)
    w = weekday(d)
    return add_days(d, THURSDAY - w if w < THURSDAY else 11 - w)


register_method("is_sumardagurinn_fyrsti", _is_sumardagurinn_fyrsti)
