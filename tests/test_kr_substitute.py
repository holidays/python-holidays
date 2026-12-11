"""Tests for kr_substitute_holiday (대체공휴일), ported from go-holidays v1.3.0."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import pytest

import holidays_py._definitions  # noqa: F401  (registers the kr rules)
from holidays_py import HolidaysError
from holidays_py._definition import INFORMAL, HolidayRule
from holidays_py._engine import registry

D = dt.date

# _ORACLE is every kr substitute holiday from 2014 to 2050, taken from
# python-holidays 0.109 (holidays.KR), the same table go-holidays tests against.
_ORACLE: dict[int, list[str]] = {
    2014: ["2014-09-10"],
    2015: ["2015-09-29"],
    2016: ["2016-02-10"],
    2017: ["2017-01-30", "2017-10-06"],
    2018: ["2018-05-07", "2018-09-26"],
    2019: ["2019-05-06"],
    2020: ["2020-01-27"],
    2021: ["2021-08-16", "2021-10-04", "2021-10-11"],
    2022: ["2022-09-12", "2022-10-10"],
    2023: ["2023-01-24", "2023-05-29"],
    2024: ["2024-02-12", "2024-05-06"],
    2025: ["2025-03-03", "2025-05-06", "2025-10-08"],
    2026: ["2026-03-02", "2026-05-25", "2026-08-17", "2026-10-05"],
    2027: [
        "2027-02-09",
        "2027-05-03",
        "2027-07-19",
        "2027-08-16",
        "2027-10-04",
        "2027-10-11",
        "2027-12-27",
    ],
    2028: ["2028-10-05"],
    2029: ["2029-05-07", "2029-05-21", "2029-09-24"],
    2030: ["2030-02-05", "2030-05-06"],
    2031: ["2031-03-03"],
    2032: [
        "2032-05-03",
        "2032-05-17",
        "2032-07-19",
        "2032-08-16",
        "2032-09-21",
        "2032-10-04",
        "2032-10-11",
        "2032-12-27",
    ],
    2033: ["2033-02-02", "2033-05-02", "2033-07-18", "2033-10-10", "2033-12-26"],
    2034: ["2034-02-21"],
    2035: ["2035-05-07", "2035-09-18"],
    2036: ["2036-01-30", "2036-03-03", "2036-05-06", "2036-10-06", "2036-10-07"],
    2037: ["2037-02-17", "2037-03-02", "2037-08-17", "2037-10-05"],
    2038: [
        "2038-05-03",
        "2038-07-19",
        "2038-08-16",
        "2038-09-15",
        "2038-10-04",
        "2038-10-11",
        "2038-12-27",
    ],
    2039: [
        "2039-01-26",
        "2039-05-02",
        "2039-05-03",
        "2039-07-18",
        "2039-10-04",
        "2039-10-05",
        "2039-10-10",
        "2039-12-26",
    ],
    2040: ["2040-02-14", "2040-05-07"],
    2041: ["2041-05-06"],
    2042: ["2042-03-03", "2042-09-30"],
    2043: ["2043-03-02", "2043-05-18", "2043-08-17", "2043-10-05"],
    2044: ["2044-02-01", "2044-05-02", "2044-05-06", "2044-07-18", "2044-10-10", "2044-12-26"],
    2045: ["2045-09-27"],
    2046: ["2046-05-07", "2046-05-14", "2046-09-17"],
    2047: ["2047-01-28", "2047-05-06", "2047-10-07"],
    2048: ["2048-03-02", "2048-08-17", "2048-10-05"],
    2049: [
        "2049-05-03",
        "2049-05-10",
        "2049-07-19",
        "2049-08-16",
        "2049-09-13",
        "2049-10-04",
        "2049-10-11",
        "2049-12-27",
    ],
    2050: ["2050-01-25", "2050-05-02", "2050-05-30", "2050-07-18", "2050-10-10", "2050-12-26"],
}

# _ZERO_METHOD is a test-only method that never yields a date.
_ZERO_METHOD = "zz_kr_zero_test"
if not registry.is_method_registered(_ZERO_METHOD):
    registry.register_method(_ZERO_METHOD, lambda _a: None)


@pytest.fixture
def kr_rules() -> Iterator[tuple[HolidayRule, ...]]:
    """kr_rules yields the real kr rules and restores them after the test."""
    original = registry.rules_for_country("kr")
    yield original
    registry.register_country("kr", original)


def nth(year: int, n: int) -> dt.date | None:
    fn = registry.lookup_method("kr_substitute_holiday")
    assert fn is not None
    return fn(registry.MethodArgs(year=year, day=n, region="kr"))


@pytest.mark.parametrize("year", sorted(_ORACLE))
def test_substitutes_in_date_order(year: int) -> None:
    got = [d.isoformat() for n in range(1, 11) if (d := nth(year, n)) is not None]
    assert got == _ORACLE[year]


def test_none_when_the_year_has_fewer_substitutes_than_asked_for() -> None:
    assert nth(2014, 2) is None


def test_none_for_a_position_below_one() -> None:
    assert nth(2027, 0) is None


def test_none_before_substitute_holidays_began_in_2014() -> None:
    assert nth(2013, 1) is None


def test_error_from_a_peer_holiday_names_that_holiday() -> None:
    with pytest.raises(HolidaysError, match=r"^kr 설날 연휴: "):
        nth(2200, 1)


def test_substitute_can_land_on_an_informal_holiday(kr_rules: tuple[HolidayRule, ...]) -> None:
    # Christmas 2027 is a Saturday, so its substitute is Monday 2027-12-27.
    # An informal holiday on that Monday must not push it to Tuesday.
    informal = HolidayRule(name="Informal Day", regions=("kr",), month=12, mday=27, type=INFORMAL)
    registry.register_country("kr", (*kr_rules, informal))
    assert nth(2027, 7) == D(2027, 12, 27)


def test_ignores_a_peer_holiday_with_no_date_in_the_year(kr_rules: tuple[HolidayRule, ...]) -> None:
    # Two dateless 설날 rules would otherwise share one date and count as an
    # overlap, adding a substitute.
    zero = HolidayRule(name="설날", regions=("kr",), month=1, function=_ZERO_METHOD)
    registry.register_country("kr", (*kr_rules, zero, zero))
    assert nth(2014, 1) == D(2014, 9, 10)
    assert nth(2014, 2) is None
