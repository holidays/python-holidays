"""Custom methods from au.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import FRIDAY, MONDAY, SATURDAY, add_days, weekday
from holidays_py._engine.methods._util import nth_weekday
from holidays_py._engine.registry import MethodArgs, register_method

# The AFL Grand Final holiday is declared each year by the Victorian
# government. Known years are listed, otherwise it is the last Friday of
# September.
_AFL_GRAND_FINAL = {
    2015: dt.date(2015, 10, 2),
    2016: dt.date(2016, 9, 30),
    2017: dt.date(2017, 9, 29),
    2020: dt.date(2020, 10, 23),
    2022: dt.date(2022, 9, 23),
}


def _afl_grand_final(a: MethodArgs) -> dt.date:
    return _AFL_GRAND_FINAL.get(a.year) or nth_weekday(a.year, 9, -1, FRIDAY)


def _qld_brisbane_ekka_holiday(a: MethodArgs) -> dt.date:
    """The Wednesday of Brisbane's RNA Show.

    The show starts on the first Friday of August, or the second when the
    first is before August 5, and Show Day is the following Wednesday.
    """
    start = nth_weekday(a.year, 8, 1, FRIDAY)
    if start.day < 5:
        start = nth_weekday(a.year, 8, 2, FRIDAY)
    return add_days(start, 5)


def _to_nearest_monday_after(a: MethodArgs) -> dt.date | None:
    if a.date is None:
        return None
    return add_days(a.date, (MONDAY - weekday(a.date)) % 7)


register_method("afl_grand_final", _afl_grand_final)
register_method("qld_queens_bday_october", lambda a: nth_weekday(a.year, 10, 1, MONDAY))
register_method("qld_kings_bday_october", lambda a: nth_weekday(a.year, 10, 1, MONDAY))
register_method("qld_queens_birthday_june", lambda a: nth_weekday(a.year, 6, 2, MONDAY))
register_method("qld_labour_day_may", lambda a: nth_weekday(a.year, 5, 1, MONDAY))
register_method("qld_labour_day_october", lambda a: nth_weekday(a.year, 10, 1, MONDAY))
# Hobart Show Day is the Thursday before the fourth Saturday of October.
register_method("hobart_show_day", lambda a: add_days(nth_weekday(a.year, 10, 4, SATURDAY), -2))
register_method("march_pub_hol_sa", lambda a: nth_weekday(a.year, 3, 2, MONDAY))
register_method("may_pub_hol_sa", lambda a: nth_weekday(a.year, 5, 3, MONDAY))
register_method("qld_brisbane_ekka_holiday", _qld_brisbane_ekka_holiday)
register_method("to_nearest_monday_after", _to_nearest_monday_after)
