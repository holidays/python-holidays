"""Custom methods from ph.yaml."""

from __future__ import annotations

from holidays_py._calc.dates import MONDAY
from holidays_py._engine.methods._util import nth_weekday
from holidays_py._engine.registry import register_method

# National Heroes Day is the last Monday of August.
register_method("ph_heroes_day", lambda a: nth_weekday(a.year, 8, -1, MONDAY))
