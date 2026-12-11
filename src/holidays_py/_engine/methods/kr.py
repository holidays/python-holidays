"""Custom methods from kr.yaml."""

from __future__ import annotations

import datetime as dt
import enum
from collections import Counter
from dataclasses import dataclass

from holidays_py._calc.dates import SATURDAY, SUNDAY, add_days, weekday
from holidays_py._calc.lunar import lunar_to_solar
from holidays_py._definition import INFORMAL
from holidays_py._engine.registry import MethodArgs, register_method, rules_for_country
from holidays_py._engine.resolve import compute_date
from holidays_py._errors import HolidaysError

# _SUBSTITUTE_METHOD is the name kr.yaml uses for its substitute holiday
# (대체공휴일) entries. Those entries are skipped when the method reads the
# year's holidays, so it never calls itself.
_SUBSTITUTE_METHOD = "kr_substitute_holiday"


class _Trigger(enum.Enum):
    """_Trigger says which days off a holiday earns a substitute for."""

    # A Sunday, or a day shared with another holiday.
    SUNDAY_OR_OVERLAP = 1
    # A Saturday, a Sunday, or a shared day.
    WEEKEND_OR_OVERLAP = 2


@dataclass(frozen=True, slots=True)
class _Eligibility:
    """_Eligibility is one holiday's substitute rule and the first year it applies."""

    trigger: _Trigger
    start: int


# _FIRST_SUBSTITUTE_YEAR is the first year any kr holiday earns a substitute.
_FIRST_SUBSTITUTE_YEAR = 2014

# _SUBSTITUTE_ELIGIBLE maps a kr.yaml holiday name to its substitute rule.
# Holidays missing from the map (신정, 현충일) never earn a substitute.
_SUBSTITUTE_ELIGIBLE: dict[str, _Eligibility] = {
    "설날 연휴": _Eligibility(_Trigger.SUNDAY_OR_OVERLAP, 2014),
    "설날": _Eligibility(_Trigger.SUNDAY_OR_OVERLAP, 2014),
    "추석 연휴": _Eligibility(_Trigger.SUNDAY_OR_OVERLAP, 2014),
    "추석": _Eligibility(_Trigger.SUNDAY_OR_OVERLAP, 2014),
    "어린이날": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2014),
    "광복절": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2021),
    "개천절": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2021),
    "한글날": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2021),
    "3·1절": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2022),
    "석가탄신일": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2023),
    "부처님오신날": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2023),
    "크리스마스": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2023),
    "노동절": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2026),
    "제헌절": _Eligibility(_Trigger.WEEKEND_OR_OVERLAP, 2026),
}


@dataclass(frozen=True, slots=True)
class _Holiday:
    """_Holiday is one resolved kr holiday."""

    name: str
    date: dt.date


def _substitute_holiday(a: MethodArgs) -> dt.date | None:
    """The day-th substitute holiday (대체공휴일) of the year in date order.

    None when the year has fewer than day of them.
    """
    if a.year < _FIRST_SUBSTITUTE_YEAR or a.day < 1:
        return None
    subs = _substitute_holidays(a.year)
    if a.day > len(subs):
        return None
    return subs[a.day - 1]


def _substitute_holidays(year: int) -> list[dt.date]:
    """_substitute_holidays returns every substitute holiday of year in date order.

    Each trigger date, walked in order, gets the first following day that is
    not a weekend, not a kr holiday and not already taken by an earlier
    trigger.
    """
    holidays = _formal_holidays(year)
    per_day = Counter(h.date for h in holidays)
    taken: set[dt.date] = set()
    subs: list[dt.date] = []
    for d in _trigger_dates(year, holidays, per_day):
        s = add_days(d, 1)
        while _is_weekend(s) or per_day[s] > 0 or s in taken:
            s = add_days(s, 1)
        taken.add(s)
        subs.append(s)
    return sorted(subs)


def _formal_holidays(year: int) -> list[_Holiday]:
    """_formal_holidays resolves the formal kr holidays of year.

    It leaves out the substitute entries themselves and any rule that yields
    no date that year. An error computing a peer holiday is re-raised as the
    same type, prefixed with that holiday's name.
    """
    out: list[_Holiday] = []
    for r in rules_for_country("kr"):
        if r.function == _SUBSTITUTE_METHOD or r.type == INFORMAL or not r.applies_in(year):
            continue
        try:
            d = compute_date(r, year)
        except HolidaysError as err:
            raise type(err)(f"kr {r.name}: {err}") from err
        if d is None:
            continue
        out.append(_Holiday(r.name, d))
    return out


def _trigger_dates(year: int, holidays: list[_Holiday], per_day: Counter[dt.date]) -> list[dt.date]:
    """_trigger_dates returns the dates that earn a substitute, sorted and without repeats.

    A date qualifies when an eligible holiday falls on a day off its rule
    covers: a Sunday, a Saturday for WEEKEND_OR_OVERLAP, or a day with two or
    more holidays.
    """
    seen: set[dt.date] = set()
    out: list[dt.date] = []
    for h in holidays:
        rule = _SUBSTITUTE_ELIGIBLE.get(h.name)
        if rule is None or year < rule.start or h.date in seen:
            continue
        wd = weekday(h.date)
        sat = wd == SATURDAY and rule.trigger is _Trigger.WEEKEND_OR_OVERLAP
        if wd != SUNDAY and not sat and per_day[h.date] < 2:
            continue
        seen.add(h.date)
        out.append(h.date)
    return sorted(out)


def _is_weekend(d: dt.date) -> bool:
    """_is_weekend reports whether d is a Saturday or a Sunday."""
    return weekday(d) in (SATURDAY, SUNDAY)


# Seollal eve (설날 연휴): the day before Seollal, which is the first day of
# the first lunar month.
register_method("kr_seollal_eve", lambda a: add_days(lunar_to_solar(a.year, 1, 1, a.region), -1))
register_method(_SUBSTITUTE_METHOD, _substitute_holiday)
