"""holidays_py works with statutory and other holidays.

The holiday definitions come from holidays/definitions and are compiled into
this package. By default lookups return statutory (formal) holidays; pass
informal=True to include informal ones and observed=True to move holidays to
their observed dates.

    >>> import datetime as dt
    >>> import holidays_py
    >>> [h.name for h in holidays_py.on(dt.date(2024, 7, 4), "us")]
    ['Independence Day']
"""

from holidays_py import _definitions  # noqa: F401  (registers the definitions)
from holidays_py._api import (
    any_holidays_during_work_week,
    available_regions,
    between,
    cache_between,
    next_holidays,
    on,
    region_name,
    region_names,
    reset_cache,
    year_holidays,
    year_holidays_from,
)
from holidays_py._custom import load_custom, register_method, unload_custom
from holidays_py._engine.registry import MethodArgs
from holidays_py._errors import HolidaysError, UnsupportedYearError
from holidays_py._types import Holiday
from holidays_py._version import __version__

__all__ = [
    "Holiday",
    "HolidaysError",
    "MethodArgs",
    "UnsupportedYearError",
    "__version__",
    "any_holidays_during_work_week",
    "available_regions",
    "between",
    "cache_between",
    "load_custom",
    "next_holidays",
    "on",
    "region_name",
    "region_names",
    "register_method",
    "reset_cache",
    "unload_custom",
    "year_holidays",
    "year_holidays_from",
]
