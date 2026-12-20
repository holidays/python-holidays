"""Jewish holidays, shared by every region that has them.

A Jewish holiday starts at sunset. The date returned is the day that follows,
so Hanukkah 2026, whose first candle is lit on the evening of December 4, is
2026-12-05.
"""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.dates import FRIDAY, MONDAY, SATURDAY, add_days, weekday
from holidays_py._calc.hebrew import hebrew_to_gregorian
from holidays_py._engine.registry import MethodArgs, register_method

# Hebrew month numbers, counted from Nisan.
_NISAN = 1
_IYAR = 2
_TISHREI = 7
_KISLEV = 9


def _spring_date(year: int, hebrew_month: int, hebrew_day: int) -> dt.date:
    """_spring_date returns a Hebrew date between January and Rosh Hashanah of year.

    The Hebrew year changes in autumn, so a Gregorian year covers parts of two
    of them.
    """
    return hebrew_to_gregorian(year + 3760, hebrew_month, hebrew_day)


def _autumn_date(year: int, hebrew_month: int, hebrew_day: int) -> dt.date:
    """_autumn_date returns a Hebrew date between Rosh Hashanah and the end of year."""
    return hebrew_to_gregorian(year + 3761, hebrew_month, hebrew_day)


def _yom_haatzmaut(a: MethodArgs) -> dt.date:
    """Israel's Independence Day, 5 Iyar.

    It is moved so that neither it nor Memorial Day, the day before, touches
    Shabbat: a Friday or Saturday goes back to Thursday and, since 2004, a
    Monday goes on to Tuesday.
    """
    date = _spring_date(a.year, _IYAR, 5)
    w = weekday(date)
    if w == FRIDAY:
        return add_days(date, -1)
    if w == SATURDAY:
        return add_days(date, -2)
    if w == MONDAY and a.year >= 2004:
        return add_days(date, 1)
    return date


# First day of Passover, 15 Nisan.
register_method("passover", lambda a: _spring_date(a.year, _NISAN, 15))
register_method("yom_haatzmaut", _yom_haatzmaut)
# First day of Rosh Hashanah, 1 Tishrei.
register_method("rosh_hashanah", lambda a: _autumn_date(a.year, _TISHREI, 1))
register_method("yom_kippur", lambda a: _autumn_date(a.year, _TISHREI, 10))
# First day of Hanukkah, 25 Kislev.
register_method("hanukkah", lambda a: _autumn_date(a.year, _KISLEV, 25))
