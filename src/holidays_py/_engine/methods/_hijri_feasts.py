"""Hijri-calendar feasts with a per-country table of proclaimed dates."""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping

from holidays_py._calc.hijri import hijri_year_occurrence
from holidays_py._engine.registry import Method

SHAWWAL = 10
DHU_AL_HIJJAH = 12


def feast(overrides: Mapping[int, dt.date], hijri_month: int, hijri_day: int) -> Method:
    """feast returns a method giving the proclaimed date when known, else the tabular one.

    The tabular date is the year's earliest occurrence of hijri_month/hijri_day.
    """
    return lambda a: overrides.get(a.year) or hijri_year_occurrence(a.year, hijri_month, hijri_day)
