"""The holiday lookup functions."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable

from holidays_py import _cache
from holidays_py._engine import registry
from holidays_py._engine.resolve import Resolved, resolve_year
from holidays_py._errors import UnsupportedYearError
from holidays_py._types import Holiday

Regions = str | Iterable[str] | None
"""Regions is one region code, any iterable of them, or None (all regions)."""

DateLike = dt.date
"""DateLike is a date, or a datetime (whose own calendar day is used)."""

# _NEXT_HOLIDAYS_MAX_FORWARD_YEARS bounds next_holidays' forward scan, so a
# region with too few holidays cannot loop unbounded.
_NEXT_HOLIDAYS_MAX_FORWARD_YEARS = 100


def on(
    date: DateLike, regions: Regions = None, *, informal: bool = False, observed: bool = False
) -> list[Holiday]:
    """on returns every holiday matching the options that falls on date."""
    return between(date, date, regions, informal=informal, observed=observed)


def between(
    start: DateLike,
    end: DateLike,
    regions: Regions = None,
    *,
    informal: bool = False,
    observed: bool = False,
) -> list[Holiday]:
    """between returns every holiday matching the options from start to end, inclusive.

    The result is sorted by date, then name. It raises ValueError when end is
    before start.
    """
    s, e, rs = to_day(start), to_day(end), normalize_regions(regions)
    _check_range(s, e)
    cached = _cache.find(s, e, rs, informal, observed)
    if cached is not None:
        return cached
    return compute_between(s, e, rs, informal, observed)


def year_holidays(
    year: int, regions: Regions = None, *, informal: bool = False, observed: bool = False
) -> list[Holiday]:
    """year_holidays returns every holiday matching the options in year, sorted by date.

    It resolves only the definitions dated in year itself, so unlike
    year_holidays_from it does not include a next-year holiday observed on
    or before December 31 (for example New Year's Day observed on Dec 31).
    """
    rs = normalize_regions(regions)
    return _sorted(resolve_year(year, rs, informal=informal, observed=observed))


def year_holidays_from(
    start: DateLike, regions: Regions = None, *, informal: bool = False, observed: bool = False
) -> list[Holiday]:
    """year_holidays_from returns every holiday from start through December 31 of its year.

    The result is sorted by date and includes next-year holidays whose
    observed date shifts back on or before December 31 (for example New
    Year's Day observed on Dec 31).
    """
    s, rs = to_day(start), normalize_regions(regions)
    upper = dt.date(s.year, 12, 31)
    out: list[Resolved] = []
    for i, year in enumerate((s.year, s.year + 1)):
        try:
            resolved = resolve_year(year, rs, informal=informal, observed=observed)
        except Exception:
            # The primary year must resolve. The following year is only a
            # look-ahead for holidays observed back into [start, Dec 31].
            if i == 0:
                raise
            break
        out.extend(r for r in resolved if s <= r.date <= upper)
    return _sorted(out)


def next_holidays(
    start: DateLike,
    count: int,
    regions: Regions = None,
    *,
    informal: bool = False,
    observed: bool = False,
) -> list[Holiday]:
    """next_holidays returns the next count holidays on or after start, sorted by date.

    It resolves forward year by year until it has count holidays, or has
    scanned 100 years past start. It raises ValueError unless count is a
    positive integer.
    """
    if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
        raise ValueError(f"next_holidays: count must be a positive integer, got {count!r}")
    s, rs = to_day(start), normalize_regions(regions)
    collected: list[Resolved] = []
    for offset in range(_NEXT_HOLIDAYS_MAX_FORWARD_YEARS + 1):
        resolved = resolve_year(s.year + offset, rs, informal=informal, observed=observed)
        collected.extend(r for r in resolved if r.date >= s)
        if len(collected) >= count:
            break
    return _sorted(collected)[:count]


def any_holidays_during_work_week(
    date: DateLike, regions: Regions = None, *, informal: bool = False, observed: bool = False
) -> bool:
    """any_holidays_during_work_week reports whether a holiday falls in date's work week.

    The work week is the Monday to Friday containing date. For a Saturday it
    is the preceding Monday to Friday, and for a Sunday the following one.
    """
    d = to_day(date)
    wday = (d.weekday() + 1) % 7  # Sunday is 0
    monday = d - dt.timedelta(days=wday - 1)
    friday = d + dt.timedelta(days=5 - wday)
    return bool(between(monday, friday, regions, informal=informal, observed=observed))


def available_regions() -> list[str]:
    """available_regions returns every region code on any registered definition, sorted."""
    return registry.available_regions()


def region_name(region: str) -> str | None:
    """region_name returns region's display name, or None if it has none."""
    return registry.region_name(region)


def region_names() -> dict[str, str]:
    """region_names returns every region code that has a display name, mapped to it."""
    return registry.region_names()


def cache_between(
    start: DateLike,
    end: DateLike,
    regions: Regions = None,
    *,
    informal: bool = False,
    observed: bool = False,
) -> None:
    """cache_between pre-computes and stores every holiday from start to end.

    Later on and between calls with the same options and a range inside
    [start, end] are answered from the cache. Caching a new range for the
    same options replaces the old one.
    """
    s, e, rs = to_day(start), to_day(end), normalize_regions(regions)
    _check_range(s, e)
    hs = compute_between(s, e, rs, informal, observed)
    _cache.store(s, e, rs, informal, observed, holidays=hs)


def reset_cache() -> None:
    """reset_cache clears every range stored by cache_between."""
    _cache.reset()


# ---- helpers -----------------------------------------------------------------


def compute_between(
    start: dt.date, end: dt.date, regions: tuple[str, ...], informal: bool, observed: bool
) -> list[Holiday]:
    """compute_between is between without the cache.

    It also resolves the year after end, then clips to [start, end]: a
    next-year holiday whose observed date shifts back into range (New Year's
    Day observed on the preceding Dec 31) belongs to the following year's
    definitions. Each holiday instance comes from exactly one year, so
    nothing is duplicated. When that look-ahead year is past the supported
    range (lunar year 2101, say) while the requested years are not, it is
    skipped, since its dates are outside the window anyway.
    """
    out: list[Resolved] = []
    for year in range(start.year, end.year + 2):
        try:
            resolved = resolve_year(year, regions, informal=informal, observed=observed)
        except UnsupportedYearError:
            if year > end.year:
                break
            raise
        out.extend(r for r in resolved if start <= r.date <= end)
    return _sorted(out)


def normalize_regions(regions: Regions) -> tuple[str, ...]:
    """normalize_regions makes "US", " us " and "us" behave the same.

    Each code is trimmed and lowercased, and codes that are empty after
    trimming are dropped. None or an empty iterable means all regions. A
    single string is one region code. An unknown code is not an error: it
    simply matches no definition.
    """
    if regions is None:
        return ()
    if isinstance(regions, str):
        regions = (regions,)
    out = []
    for r in regions:
        if not isinstance(r, str):
            raise TypeError(f"region codes must be strings, got {r!r}")
        if code := r.strip().lower():
            out.append(code)
    return tuple(out)


def to_day(value: DateLike) -> dt.date:
    """to_day returns value's calendar day. A datetime keeps its own (local) day."""
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    raise TypeError(f"expected a date or datetime, got {type(value).__name__}")


def _check_range(start: dt.date, end: dt.date) -> None:
    if end < start:
        raise ValueError(f"end {end.isoformat()} is before start {start.isoformat()}")


def _sorted(resolved: Iterable[Resolved]) -> list[Holiday]:
    hs = [Holiday(r.date, r.name, r.regions, r.informal) for r in resolved]
    hs.sort(key=lambda h: (h.date, h.name))
    return hs
