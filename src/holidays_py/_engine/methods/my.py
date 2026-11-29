"""Custom methods from my.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._engine.methods._hijri_feasts import DHU_AL_HIJJAH, SHAWWAL, feast
from holidays_py._engine.registry import register_method

# Gazetted dates where they differ from the tabular calendar.
_HARI_RAYA_PUASA = {
    2014: dt.date(2014, 7, 28),
    2015: dt.date(2015, 7, 17),
    2016: dt.date(2016, 7, 6),
    2017: dt.date(2017, 6, 25),
    2026: dt.date(2026, 3, 21),
}
_HARI_RAYA_HAJI = {
    2016: dt.date(2016, 9, 12),
    2017: dt.date(2017, 9, 1),
    2019: dt.date(2019, 8, 11),
}

register_method("hari_raya_puasa", feast(_HARI_RAYA_PUASA, SHAWWAL, 1))
register_method("hari_raya_haji", feast(_HARI_RAYA_HAJI, DHU_AL_HIJJAH, 10))
