"""Custom methods from de.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import WEDNESDAY, add_days, weekday
from holidays_py._engine.registry import MethodArgs, register_method


def _de_buss_und_bettag(a: MethodArgs) -> dt.date:
    """The last Wednesday before November 23."""
    d = dt.date(a.year, 11, 23)
    w = weekday(d)
    return add_days(d, -(w - WEDNESDAY) if w > WEDNESDAY else -(w + 4))


register_method("de_buss_und_bettag", _de_buss_und_bettag)
