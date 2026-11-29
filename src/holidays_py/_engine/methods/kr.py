"""Custom methods from kr.yaml."""

from __future__ import annotations

from holidays_py._calc.dates import add_days
from holidays_py._calc.lunar import lunar_to_solar
from holidays_py._engine.registry import register_method

register_method("kr_seollal_eve", lambda a: add_days(lunar_to_solar(a.year, 1, 1, a.region), -1))
