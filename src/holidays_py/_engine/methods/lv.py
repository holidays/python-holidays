"""Custom methods from lv.yaml."""

from __future__ import annotations

import datetime as dt

from holidays_py._engine.registry import register_method

_SONG_AND_DANCE_FESTIVAL_END = {
    2018: dt.date(2018, 7, 8),
    2023: dt.date(2023, 7, 9),
}

register_method(
    "lv_song_and_dance_festival_end_date", lambda a: _SONG_AND_DANCE_FESTIVAL_END.get(a.year)
)
