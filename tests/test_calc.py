"""Tests for the date calculations and the country methods' edge cases."""

from __future__ import annotations

import datetime as dt

import pytest

from holidays_py import HolidaysError, UnsupportedYearError
from holidays_py._calc.dates import make_date
from holidays_py._calc.day_of_month import day_of_month
from holidays_py._calc.easter import easter, orthodox_easter, orthodox_easter_julian
from holidays_py._calc.hijri import hijri_to_gregorian, hijri_year_occurrence
from holidays_py._calc.lunar import lunar_to_solar
from holidays_py._calc.qingming import qingming
from holidays_py._engine import registry
from holidays_py._engine.solar import solar_term_day

D = dt.date


def call(method: str, **kw: object) -> dt.date | None:
    fn = registry.lookup_method(method)
    assert fn is not None, method
    args: dict[str, object] = {"year": 2024}
    args.update(kw)
    return fn(registry.MethodArgs(**args))  # type: ignore[arg-type]


def test_make_date_rolls_over_like_go() -> None:
    assert make_date(2023, 2, 29) == D(2023, 3, 1)
    assert make_date(2024, 13, 1) == D(2025, 1, 1)
    assert make_date(2024, 0, 31) == D(2023, 12, 31)


def test_day_of_month() -> None:
    assert day_of_month(2024, 2, 5, 4) == D(2024, 2, 29)
    assert day_of_month(2024, 2, 5, 5) is None
    assert day_of_month(2024, 12, -1, 0) == D(2024, 12, 29)


def test_easter() -> None:
    assert easter(2024) == D(2024, 3, 31)
    assert orthodox_easter(2024) == D(2024, 5, 5)
    assert orthodox_easter_julian(2024) == D(2024, 4, 22)


def test_hijri() -> None:
    assert hijri_to_gregorian(1445, 10, 1) == D(2024, 4, 10)
    assert hijri_year_occurrence(2024, 10, 1) == D(2024, 4, 10)


def test_lunar_to_solar() -> None:
    assert lunar_to_solar(2024, 1, 1, "cn") == D(2024, 2, 10)
    assert lunar_to_solar(2100, 1, 1, "kr")
    with pytest.raises(UnsupportedYearError):
        lunar_to_solar(2101, 1, 1, "kr")
    with pytest.raises(UnsupportedYearError):
        lunar_to_solar(1899, 1, 1, "vn")
    with pytest.raises(HolidaysError, match="no lunar table"):
        lunar_to_solar(2024, 1, 1, "us")
    with pytest.raises(HolidaysError, match="invalid lunar month"):
        lunar_to_solar(2024, 13, 1, "cn")


@pytest.mark.parametrize(
    ("year", "want"),
    [(1900, D(1900, 4, 5)), (1999, D(1999, 4, 5)), (2024, D(2024, 4, 4)), (2100, D(2100, 4, 5))],
)
def test_qingming(year: int, want: dt.date) -> None:
    assert qingming(year) == want


def test_qingming_out_of_range() -> None:
    with pytest.raises(UnsupportedYearError):
        qingming(2101)


def test_solar_term_out_of_range() -> None:
    with pytest.raises(UnsupportedYearError):
        solar_term_day(2200, 3, ((1980, 2099, 20.8431),))


@pytest.mark.parametrize(
    "method",
    [
        "to_monday_if_sunday",
        "to_nearest_monday",
        "to_nearest_monday_after",
        "closest_monday",
        "previous_friday",
        "next_week",
        "christmas_eve_holiday",
        "juneteenth_national_independence_day",
        "independence_day",
        "to_following_monday_if_not_monday",
    ],
)
def test_date_methods_give_no_date_without_one(method: str) -> None:
    assert call(method) is None


@pytest.mark.parametrize(
    ("date", "want"),
    [
        (D(2024, 4, 21), D(2024, 4, 22)),
        (D(2024, 4, 22), D(2024, 4, 22)),
        (D(2024, 4, 24), D(2024, 4, 22)),
    ],
)
def test_closest_monday(date: dt.date, want: dt.date) -> None:
    assert call("closest_monday", date=date) == want


def test_jp_substitute_has_none_past_the_equinox_formula() -> None:
    assert call("jp_vernal_equinox_day_substitute", year=2200) is None
    with pytest.raises(UnsupportedYearError):
        call("jp_vernal_equinox_day", year=2200)


@pytest.mark.parametrize(
    ("region", "date", "want"),
    [
        ("us_ut", D(2022, 6, 19), D(2022, 6, 20)),
        ("us_ut", D(2021, 6, 19), D(2021, 6, 21)),
        ("us_ut", D(2024, 6, 19), D(2024, 6, 17)),
        ("us", D(2022, 6, 19), D(2022, 6, 20)),
        ("us", D(2021, 6, 19), D(2021, 6, 18)),
        ("us", D(2024, 6, 19), D(2024, 6, 19)),
    ],
)
def test_juneteenth_observed(region: str, date: dt.date, want: dt.date) -> None:
    assert call("juneteenth_national_independence_day", date=date, region=region) == want


@pytest.mark.parametrize(
    ("region", "date", "want"),
    [
        ("us_ri", D(2026, 7, 4), D(2026, 7, 6)),
        ("us_tx", D(2026, 7, 4), D(2026, 7, 4)),
        ("us", D(2026, 7, 4), D(2026, 7, 3)),
        ("us", D(2027, 7, 4), D(2027, 7, 5)),
        ("us", D(2024, 7, 4), D(2024, 7, 4)),
    ],
)
def test_independence_day_observed(region: str, date: dt.date, want: dt.date) -> None:
    assert call("independence_day", date=date, region=region) == want
