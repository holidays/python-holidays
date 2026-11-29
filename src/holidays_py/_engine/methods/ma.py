"""Custom methods from ma.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._engine.methods._hijri_feasts import DHU_AL_HIJJAH, SHAWWAL, feast
from holidays_py._engine.registry import register_method

# Dates announced by Morocco's Ministry of Habous and Islamic Affairs where
# they differ from the tabular calendar.
_EID_AL_FITR = {2022: dt.date(2022, 5, 2)}
_EID_AL_ADHA = {2021: dt.date(2021, 7, 21)}

register_method("eid_al_fitr", feast(_EID_AL_FITR, SHAWWAL, 1))
register_method("eid_al_adha", feast(_EID_AL_ADHA, DHU_AL_HIJJAH, 10))
