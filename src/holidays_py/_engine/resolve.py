"""Resolving registered rules into dated holidays for one year."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from holidays_py._calc.dates import add_days, make_date
from holidays_py._calc.day_of_month import day_of_month
from holidays_py._definition import INFORMAL, HolidayRule
from holidays_py._engine import registry
from holidays_py._errors import HolidaysError


@dataclass(frozen=True, slots=True)
class Resolved:
    """Resolved is one rule resolved for one year."""

    date: dt.date
    name: str
    regions: tuple[str, ...]
    informal: bool


_Signature = tuple[object, ...]


def resolve_year(
    year: int, regions: tuple[str, ...], *, informal: bool, observed: bool
) -> list[Resolved]:
    """resolve_year returns the holidays the registered rules give for year.

    regions must already be normalized (see holidays_py._api). Rules that are
    identical except for their regions are deduplicated, keeping the first, so
    a multi-region request whose regions each define the same holiday (for
    example informal Easter Sunday in both us and ca) yields it once. Two
    definitions merge only when every field but regions matches (see
    _signature), so for example us's informal Good Friday and the formal
    us-states Good Friday stay distinct.

    An error from a rule's method propagates with a note naming the rule.
    """
    out: list[Resolved] = []
    seen: set[_Signature] = set()
    for rule in registry.matching_rules(regions):
        if not rule.applies_in(year):
            continue
        if rule.type == INFORMAL and not informal:
            continue
        try:
            date = compute_date(rule, year)
        except Exception as err:
            err.add_note(f"while resolving rule {rule.name!r}")
            raise
        if date is None:
            continue
        if observed and rule.has_observed:
            try:
                date = apply_observed(rule.observed, date, requested_region(regions))
            except Exception as err:
                err.add_note(f"while resolving rule {rule.name!r} observed={rule.observed}")
                raise
            if date is None:
                continue
        key = _signature(rule)
        if key in seen:
            continue
        seen.add(key)
        out.append(Resolved(date, rule.name, rule.regions, rule.type == INFORMAL))
    return out


def _signature(r: HolidayRule) -> _Signature:
    # Month is part of the identity because definitions are bucketed per
    # month, so two rules in different months never collide even when every
    # other field matches (wa's first-Monday-of-March Labour Day and
    # act/nsw/sa's first-Monday-of-October Labour Day). Regions are left out
    # on purpose, so rules that differ only by region collapse to one result.
    return (
        r.month,
        r.name,
        r.wday,
        r.mday,
        r.week,
        r.function,
        r.function_modifier,
        r.type,
        r.observed,
        r.year_ranges,
        r.excluded_regions,
    )


def compute_date(rule: HolidayRule, year: int) -> dt.date | None:
    """compute_date returns rule's date in year, or None if it does not occur.

    A function rule keeps the computed month and day but is forced into the
    resolution year. That is a no-op for mid-year results and pulls a lunar
    month-12 eve, whose solar date lands in the next Gregorian year, back
    into year, so kr gets both Seollal holiday days (eve and day after).
    """
    base: dt.date | None = None
    if rule.has_mday:
        base = make_date(year, rule.month, rule.mday)
    elif rule.has_wday:
        base = day_of_month(year, rule.month, rule.week, rule.wday)
        if base is None:
            return None
    if rule.has_function:
        fn = registry.lookup_method(rule.function)
        if fn is None:
            raise HolidaysError(f"unregistered method {rule.function!r}")
        region = rule.regions[0] if rule.regions else ""
        base = fn(registry.MethodArgs(year, rule.month, rule.mday, base, region))
    if base is None:
        if not (rule.has_mday or rule.has_wday or rule.has_function):
            raise HolidaysError("rule has no mday, wday/week, or function")
        return None
    if rule.function_modifier:
        base = add_days(base, rule.function_modifier)
    if rule.has_function:
        base = make_date(year, base.month, base.day)
    return base


def requested_region(regions: tuple[str, ...]) -> str:
    """requested_region picks the region an observed method sees.

    It is the first region the caller asked for, not the first the rule
    declares. That is what lets one shared definition observe differently in
    a subregion: us Juneteenth is defined once for us, and only a us_ut
    request gets Utah's substitution rule. An all-regions request has none.
    """
    return regions[0] if regions else ""


def apply_observed(method_name: str, date: dt.date, region: str) -> dt.date | None:
    """apply_observed runs the named observed method on date."""
    fn = registry.lookup_method(method_name)
    if fn is None:
        raise HolidaysError(f"unregistered observed method {method_name!r}")
    return fn(registry.MethodArgs(date.year, date.month, date.day, date, region))
