"""Custom methods from ar.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import add_days, weekday
from holidays_py._engine.registry import MethodArgs, register_method

# Shift, by weekday (Sunday first), to the nearest Monday: Tuesday and
# Wednesday move back, Thursday and Friday move forward.
_TO_NEAREST_MONDAY = (0, 0, -1, -2, 4, 3, 0)


def _to_nearest_monday(a: MethodArgs) -> dt.date | None:
    if a.date is None:
        return None
    return add_days(a.date, _TO_NEAREST_MONDAY[weekday(a.date)])


register_method("to_nearest_monday", _to_nearest_monday)
