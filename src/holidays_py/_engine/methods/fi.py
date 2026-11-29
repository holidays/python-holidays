"""Custom methods from fi.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import FRIDAY, add_days, weekday
from holidays_py._engine.methods._util import next_saturday_on_or_after
from holidays_py._engine.registry import MethodArgs, register_method


def _fi_juhannusaatto(a: MethodArgs) -> dt.date:
    """Midsummer Eve: the Friday from June 19 to 25."""
    d = dt.date(a.year, 6, 19)
    w = weekday(d)
    return add_days(d, 6 if w > FRIDAY else FRIDAY - w)


register_method("fi_juhannusaatto", _fi_juhannusaatto)
register_method("fi_juhannuspaiva", lambda a: next_saturday_on_or_after(a.year, 6, 20))
register_method("fi_pyhainpaiva", lambda a: next_saturday_on_or_after(a.year, 10, 31))
