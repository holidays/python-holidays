"""The well-known methods from holidays/definitions METHODS.yml.

calculate_day_of_month is intentionally not registered: upstream only uses it
as an internal helper, never as a YAML function: reference.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable

from holidays_py._calc import observance
from holidays_py._calc.easter import easter, orthodox_easter, orthodox_easter_julian
from holidays_py._calc.lunar import lunar_to_solar
from holidays_py._engine.registry import Method, register_method


def _on_date(fn: Callable[[dt.date], dt.date]) -> Method:
    """_on_date adapts a date transform into a method. With no date there is no result."""
    return lambda a: None if a.date is None else fn(a.date)


register_method("easter", lambda a: easter(a.year))
register_method("orthodox_easter", lambda a: orthodox_easter(a.year))
register_method("orthodox_easter_julian", lambda a: orthodox_easter_julian(a.year))
register_method("to_monday_if_sunday", _on_date(observance.to_monday_if_sunday))
register_method("to_monday_if_weekend", _on_date(observance.to_monday_if_weekend))
register_method("to_weekday_if_weekend", _on_date(observance.to_weekday_if_weekend))
register_method(
    "to_weekday_if_boxing_weekend",
    _on_date(observance.to_weekday_if_boxing_weekend),
)
# Defined upstream as to_tuesday_if_sunday_or_monday_if_saturday(Dec 26):
# Saturday +2, Sunday +2, Monday unchanged (au_tas and au_nt Boxing Day).
register_method(
    "to_weekday_if_boxing_weekend_from_year",
    lambda a: observance.to_tuesday_if_sunday_or_monday_if_saturday(dt.date(a.year, 12, 26)),
)
# Despite the name, defined upstream as to_weekday_if_boxing_weekend(Dec 26):
# Saturday +2, Sunday +2, Monday +1 (au_sa Proclamation Day).
register_method(
    "to_weekday_if_boxing_weekend_from_year_or_to_tuesday_if_monday",
    lambda a: observance.to_weekday_if_boxing_weekend(dt.date(a.year, 12, 26)),
)
register_method(
    "to_tuesday_if_sunday_or_monday_if_saturday",
    _on_date(observance.to_tuesday_if_sunday_or_monday_if_saturday),
)
register_method("to_the_weekday_after", _on_date(observance.to_the_weekday_after))
register_method("to_the_second_weekday_after", _on_date(observance.to_the_second_weekday_after))
register_method("to_previous_day_if_leap_year", _on_date(observance.to_previous_day_if_leap_year))
register_method("lunar_to_solar", lambda a: lunar_to_solar(a.year, a.month, a.day, a.region))
