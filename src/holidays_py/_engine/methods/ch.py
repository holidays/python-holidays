"""Custom methods from ch.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import MONDAY, SUNDAY, THURSDAY, add_days
from holidays_py._calc.easter import easter
from holidays_py._engine.methods._util import nth_weekday
from holidays_py._engine.registry import MethodArgs, register_method


def _ch_gl_naefelser_fahrt(a: MethodArgs) -> dt.date:
    """The first Thursday of April, or the second if the first is Maundy Thursday."""
    thu = nth_weekday(a.year, 4, 1, THURSDAY)
    if thu == add_days(easter(a.year), -3):
        thu = add_days(thu, 7)
    return thu


register_method(
    "ch_vd_lundi_du_jeune_federal", lambda a: add_days(nth_weekday(a.year, 9, 1, SUNDAY), 15)
)
register_method("ch_ge_jeune_genevois", lambda a: add_days(nth_weekday(a.year, 9, 1, SUNDAY), 4))
register_method("ch_gl_naefelser_fahrt", _ch_gl_naefelser_fahrt)
register_method("ch_be_zibelemaerit", lambda a: nth_weekday(a.year, 11, 4, MONDAY))
