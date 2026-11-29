"""Process-wide registries of methods, country rules and region display names."""

from __future__ import annotations

import datetime as dt
import threading
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from holidays_py._definition import HolidayRule


@dataclass(frozen=True, slots=True)
class MethodArgs:
    """MethodArgs is the input every registered method receives.

    For a function: rule, year is the year being resolved, month and day are
    the rule's month and mday (day is 0 when the rule uses wday instead), date
    is the date computed from the rule's month and its mday or wday/week (None
    when the rule has neither), and region is the first region listed on the
    rule.

    For an observed: rule, date is the holiday's date and year, month and day
    are its parts, and region is the first requested region ("" when the
    request named none).
    """

    year: int
    month: int = 0
    day: int = 0
    date: dt.date | None = None
    region: str = ""


Method = Callable[[MethodArgs], "dt.date | None"]
"""Method computes or transforms a date. Returning None means "no date"."""

_lock = threading.RLock()
_methods: dict[str, Method] = {}
_countries: dict[str, tuple[HolidayRule, ...]] = {}
_region_names: dict[str, str] = {}

# _matching caches, per normalized request, the registered rules whose
# regions match it. Region matching does not depend on the year, so resolving
# many years for the same request (the common case) skips rescanning every
# registered rule. Any (un)registration clears it.
_matching: dict[tuple[str, ...], tuple[HolidayRule, ...]] = {}
_MATCHING_MAX = 4096


def register_method(name: str, fn: Method) -> None:
    """register_method registers fn under name. It raises ValueError if name is taken."""
    with _lock:
        if name in _methods:
            raise ValueError(f"method {name!r} already registered")
        _methods[name] = fn


def lookup_method(name: str) -> Method | None:
    """lookup_method returns the method registered under name, or None."""
    return _methods.get(name)


def is_method_registered(name: str) -> bool:
    """is_method_registered reports whether name has been registered."""
    return name in _methods


def register_country(country: str, rules: Iterable[HolidayRule]) -> None:
    """register_country installs the rules of one definitions file (us from us.yaml).

    Subregions such as us_ga are addressed through the same rules, since each
    rule carries its own regions. Registering an existing key replaces it.
    """
    with _lock:
        _countries[country] = tuple(rules)
        _matching.clear()


def unregister_country(country: str) -> None:
    """unregister_country removes a registered key. Unknown keys are ignored."""
    with _lock:
        _countries.pop(country, None)
        _matching.clear()


def rules_for_country(country: str) -> tuple[HolidayRule, ...]:
    """rules_for_country returns the rules registered under country (empty if none).

    Methods call this at resolve time to inspect peer rules, for example jp's
    substitute holidays need to know which days are already holidays.
    """
    return _countries.get(country, ())


def register_region_names(names: Mapping[str, str]) -> None:
    """register_region_names merges region code to display name entries.

    Every file's names share one flat map, so a code registered by more than
    one file is last-write-wins. Current upstream data only repeats a code
    with an identical name (us appears in both us.yaml and
    northamericainformal.yaml).
    """
    with _lock:
        _region_names.update(names)


def region_name(region: str) -> str | None:
    """region_name returns region's display name, or None if it has none."""
    return _region_names.get(region)


def region_names() -> dict[str, str]:
    """region_names returns a copy of every region code mapped to its display name."""
    with _lock:
        return dict(_region_names)


def available_regions() -> list[str]:
    """available_regions returns every region code on any registered rule, sorted."""
    with _lock:
        return sorted({r for rules in _countries.values() for rule in rules for r in rule.regions})


def matching_rules(requested: tuple[str, ...]) -> tuple[HolidayRule, ...]:
    """matching_rules returns the registered rules that apply to any requested region.

    An empty request matches every rule. Registered keys do not line up with
    region prefixes (be_fr.yaml registers be_fr, not be), so every registered
    rule is considered and rule_matches_requested decides.
    """
    with _lock:
        cached = _matching.get(requested)
        if cached is not None:
            return cached
        out = tuple(
            rule
            for rules in _countries.values()
            for rule in rules
            if rule_matches_requested(rule, requested)
        )
        if len(_matching) >= _MATCHING_MAX:
            _matching.clear()
        _matching[requested] = out
        return out


def rule_matches_requested(rule: HolidayRule, requested: tuple[str, ...]) -> bool:
    """rule_matches_requested reports whether rule applies to any requested region.

    A requested region matches a rule region that equals it or is its
    ancestor (rule us applies to a us_ga request). A requested region ending
    in "_" is a wildcard that always collapses to its country segment, the
    part before the first "_": gb_ and gb_eng_ both match gb and every gb_*
    region.

    Each concrete requested region is judged on its own and does not qualify
    when one of the rule's excluded_regions equals it or is its ancestor. An
    empty request and wildcard requests are never blocked by exclusions.
    """
    if not requested:
        return True
    for req in requested:
        if req.endswith("_"):
            bare = req.split("_", 1)[0]
            if any(rr == bare or rr.startswith(bare + "_") for rr in rule.regions):
                return True
            continue
        if _covers(rule.regions, req) and not _covers(rule.excluded_regions, req):
            return True
    return False


def _covers(regions: tuple[str, ...], req: str) -> bool:
    return any(r == req or req.startswith(r + "_") for r in regions)
