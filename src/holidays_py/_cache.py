"""The range cache behind cache_between."""

from __future__ import annotations

import datetime as dt
import threading
from dataclasses import dataclass

from holidays_py._types import Holiday

_Key = tuple[tuple[str, ...], bool, bool]


@dataclass(frozen=True, slots=True)
class _Entry:
    start: dt.date
    end: dt.date
    holidays: tuple[Holiday, ...]


_lock = threading.Lock()
_entries: dict[_Key, _Entry] = {}


def _key(regions: tuple[str, ...], informal: bool, observed: bool) -> _Key:
    # Region order does not change the result, so it does not change the key.
    return (tuple(sorted(regions)), informal, observed)


def find(
    start: dt.date, end: dt.date, regions: tuple[str, ...], informal: bool, observed: bool
) -> list[Holiday] | None:
    """find returns the cached holidays in [start, end], or None on a miss.

    It hits only when a cached range for the same options fully contains
    [start, end]. Hits are sorted by date, then name.
    """
    with _lock:
        entry = _entries.get(_key(regions, informal, observed))
    if entry is None or start < entry.start or end > entry.end:
        return None
    hs = [h for h in entry.holidays if start <= h.date <= end]
    hs.sort(key=lambda h: (h.date, h.name))
    return hs


def store(
    start: dt.date,
    end: dt.date,
    regions: tuple[str, ...],
    informal: bool,
    observed: bool,
    *,
    holidays: list[Holiday],
) -> None:
    """store caches holidays as the complete answer for [start, end] and these options."""
    with _lock:
        _entries[_key(regions, informal, observed)] = _Entry(start, end, tuple(holidays))


def reset() -> None:
    """reset clears every cached range."""
    with _lock:
        _entries.clear()
