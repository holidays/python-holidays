"""Custom methods from jp.yaml."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable

from holidays_py._calc.dates import MONDAY, SUNDAY, WEDNESDAY, add_days, weekday
from holidays_py._engine.methods._util import nth_weekday
from holidays_py._engine.registry import Method, MethodArgs, register_method, rules_for_country
from holidays_py._engine.solar import SolarTermBase, solar_term_day
from holidays_py._errors import UnsupportedYearError

# Astronomical base constants, from jp.yaml.
_VERNAL_EQUINOX_BASE: SolarTermBase = (
    (1851, 1899, 19.8277),
    (1900, 1979, 20.8357),
    (1980, 2099, 20.8431),
    (2100, 2150, 21.8510),
)
_AUTUMN_EQUINOX_BASE: SolarTermBase = (
    (1851, 1899, 22.2588),
    (1900, 1979, 23.2588),
    (1980, 2099, 23.2488),
    (2100, 2150, 24.2488),
)


def _vernal_equinox(year: int) -> dt.date:
    return solar_term_day(year, 3, _VERNAL_EQUINOX_BASE)


def _autumn_equinox(year: int) -> dt.date:
    return solar_term_day(year, 9, _AUTUMN_EQUINOX_BASE)


def _citizens_holiday(a: MethodArgs) -> dt.date | None:
    """The day before Autumn Equinox Day when the equinox is a Wednesday."""
    eq = _autumn_equinox(a.year)
    return add_days(eq, -1) if weekday(eq) == WEDNESDAY else None


def _substitute_holiday(a: MethodArgs) -> dt.date | None:
    """The next working day after a holiday on a Sunday, or None if it is not a Sunday."""
    if a.date is None or weekday(a.date) != SUNDAY:
        return None
    return _next_weekday(add_days(a.date, 1), a.year)


def _substitute_wrapper(original: Callable[[int], dt.date]) -> Method:
    def method(a: MethodArgs) -> dt.date | None:
        try:
            base = original(a.year)
        except UnsupportedYearError:
            # Past the equinox formula's range there is no original date, and
            # so no substitute. The original holiday's own rule reports the
            # unsupported year.
            return None
        if weekday(base) != SUNDAY:
            return None
        return _next_weekday(add_days(base, 1), a.year)

    return method


def _next_weekday(d: dt.date, year: int) -> dt.date:
    """_next_weekday walks forward from d past Sundays and jp's fixed-date holidays in year."""
    fixed = {
        (r.month, r.mday)
        for r in rules_for_country("jp")
        if r.mday > 0 and not r.function and r.applies_in(year)
    }
    while weekday(d) == SUNDAY or (d.month, d.day) in fixed:
        d = add_days(d, 1)
    return d


register_method("jp_vernal_equinox_day", lambda a: _vernal_equinox(a.year))
# Autumn Equinox Day, named jp_national_culture_day upstream for historical reasons.
register_method("jp_national_culture_day", lambda a: _autumn_equinox(a.year))
register_method("jp_mountain_holiday", lambda a: dt.date(a.year, 8, 11))
register_method("jp_citizens_holiday", _citizens_holiday)
register_method("jp_substitute_holiday", _substitute_holiday)
register_method(
    "jp_marine_day_substitute", _substitute_wrapper(lambda y: nth_weekday(y, 7, 3, MONDAY))
)
register_method(
    "jp_health_sports_day_substitute",
    _substitute_wrapper(lambda y: nth_weekday(y, 10, 2, MONDAY)),
)
register_method(
    "jp_respect_for_aged_holiday_substitute",
    _substitute_wrapper(lambda y: nth_weekday(y, 9, 3, MONDAY)),
)
register_method("jp_mountain_holiday_substitute", _substitute_wrapper(lambda y: dt.date(y, 8, 11)))
register_method("jp_vernal_equinox_day_substitute", _substitute_wrapper(_vernal_equinox))
register_method("jp_national_culture_day_substitute", _substitute_wrapper(_autumn_equinox))
