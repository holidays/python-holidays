"""Custom methods from cn.yaml."""

from __future__ import annotations

from holidays_py._calc.qingming import qingming
from holidays_py._engine.registry import register_method

register_method("cn_qingming", lambda a: qingming(a.year))
