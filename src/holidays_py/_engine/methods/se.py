"""Custom methods from se.yaml."""

from __future__ import annotations

from holidays_py._engine.methods._util import next_saturday_on_or_after
from holidays_py._engine.registry import register_method

register_method("se_midsommardagen", lambda a: next_saturday_on_or_after(a.year, 6, 20))
register_method("se_alla_helgons_dag", lambda a: next_saturday_on_or_after(a.year, 10, 31))
