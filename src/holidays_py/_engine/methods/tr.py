"""Custom methods from tr.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._calc.hijri import hijri_year_occurrences
from holidays_py._engine.methods._hijri_feasts import DHU_AL_HIJJAH, SHAWWAL, feast
from holidays_py._engine.registry import MethodArgs, register_method

# Dates announced by the Diyanet where they differ from the tabular calendar.
_RAMADAN_FEAST = {
    2014: dt.date(2014, 7, 28),
    2015: dt.date(2015, 7, 17),
    2016: dt.date(2016, 7, 5),
    2017: dt.date(2017, 6, 25),
    2019: dt.date(2019, 6, 4),
    2022: dt.date(2022, 5, 2),
    2023: dt.date(2023, 4, 21),
    2025: dt.date(2025, 3, 30),
    2027: dt.date(2027, 3, 9),
    2028: dt.date(2028, 2, 26),
    2030: dt.date(2030, 2, 4),
    2031: dt.date(2031, 1, 24),
    2033: dt.date(2033, 1, 2),
    2035: dt.date(2035, 12, 1),
}
_SACRIFICE_FEAST = {
    2014: dt.date(2014, 10, 4),
    2016: dt.date(2016, 9, 12),
    2017: dt.date(2017, 9, 1),
    2018: dt.date(2018, 8, 21),
    2019: dt.date(2019, 8, 11),
    2022: dt.date(2022, 7, 9),
    2023: dt.date(2023, 6, 28),
    2024: dt.date(2024, 6, 16),
    2025: dt.date(2025, 6, 6),
    2027: dt.date(2027, 5, 16),
    2030: dt.date(2030, 4, 13),
    2031: dt.date(2031, 4, 2),
    2033: dt.date(2033, 3, 11),
}


def _ramadan_feast_second_in_year(a: MethodArgs) -> dt.date | None:
    """The second Ramazan Bayramı of a Gregorian year that has two, else None."""
    occurrences = hijri_year_occurrences(a.year, SHAWWAL, 1)
    return occurrences[-1] if len(occurrences) >= 2 else None


register_method("ramadan_feast", feast(_RAMADAN_FEAST, SHAWWAL, 1))
register_method("ramadan_feast_second_in_year", _ramadan_feast_second_in_year)
register_method("sacrifice_feast", feast(_SACRIFICE_FEAST, DHU_AL_HIJJAH, 10))
