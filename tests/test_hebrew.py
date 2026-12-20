"""Tests of the Jewish holidays calculated from the Hebrew calendar."""

from __future__ import annotations

import datetime as dt

import pytest

import holidays_py
from holidays_py._calc.hebrew import hebrew_to_gregorian
from holidays_py._engine import registry

_METHODS = ("passover", "yom_haatzmaut", "rosh_hashanah", "yom_kippur", "hanukkah")

# Reference dates from hebcal.com, in the order of _METHODS.
_EXPECTED = """
2014-04-15 2014-05-06 2014-09-25 2014-10-04 2014-12-17
2015-04-04 2015-04-23 2015-09-14 2015-09-23 2015-12-07
2016-04-23 2016-05-12 2016-10-03 2016-10-12 2016-12-25
2017-04-11 2017-05-02 2017-09-21 2017-09-30 2017-12-13
2018-03-31 2018-04-19 2018-09-10 2018-09-19 2018-12-03
2019-04-20 2019-05-09 2019-09-30 2019-10-09 2019-12-23
2020-04-09 2020-04-29 2020-09-19 2020-09-28 2020-12-11
2021-03-28 2021-04-15 2021-09-07 2021-09-16 2021-11-29
2022-04-16 2022-05-05 2022-09-26 2022-10-05 2022-12-19
2023-04-06 2023-04-26 2023-09-16 2023-09-25 2023-12-08
2024-04-23 2024-05-14 2024-10-03 2024-10-12 2024-12-26
2025-04-13 2025-05-01 2025-09-23 2025-10-02 2025-12-15
2026-04-02 2026-04-22 2026-09-12 2026-09-21 2026-12-05
2027-04-22 2027-05-12 2027-10-02 2027-10-11 2027-12-25
2028-04-11 2028-05-02 2028-09-21 2028-09-30 2028-12-13
2029-03-31 2029-04-19 2029-09-10 2029-09-19 2029-12-02
2030-04-18 2030-05-08 2030-09-28 2030-10-07 2030-12-21
2031-04-08 2031-04-29 2031-09-18 2031-09-27 2031-12-10
2032-03-27 2032-04-15 2032-09-06 2032-09-15 2032-11-28
2033-04-14 2033-05-04 2033-09-24 2033-10-03 2033-12-17
2034-04-04 2034-04-25 2034-09-14 2034-09-23 2034-12-07
2035-04-24 2035-05-15 2035-10-04 2035-10-13 2035-12-26
2036-04-12 2036-05-01 2036-09-22 2036-10-01 2036-12-14
2037-03-31 2037-04-21 2037-09-10 2037-09-19 2037-12-03
2038-04-20 2038-05-11 2038-09-30 2038-10-09 2038-12-22
2039-04-09 2039-04-28 2039-09-19 2039-09-28 2039-12-12
2040-03-29 2040-04-18 2040-09-08 2040-09-17 2040-11-30
"""

# 5 Iyar is a Monday in 1990, 1993, 1997 and 2004, and Independence Day only
# leaves a Monday from 2004.
_YOM_HAATZMAUT = """
1990-04-30 1991-04-18 1992-05-07 1993-04-26
1994-04-14 1995-05-04 1996-04-24 1997-05-12
1998-04-30 1999-04-21 2000-05-10 2001-04-26
2002-04-17 2003-05-07 2004-04-27 2005-05-12
"""


def call(method: str, year: int) -> dt.date | None:
    fn = registry.lookup_method(method)
    assert fn is not None, method
    return fn(registry.MethodArgs(year=year))


@pytest.mark.parametrize("row", _EXPECTED.split("\n")[1:-1])
def test_holidays_match_the_reference_dates(row: str) -> None:
    dates = [dt.date.fromisoformat(s) for s in row.split()]
    assert [call(method, dates[0].year) for method in _METHODS] == dates


@pytest.mark.parametrize("day", _YOM_HAATZMAUT.split())
def test_yom_haatzmaut_only_leaves_a_monday_from_2004(day: str) -> None:
    want = dt.date.fromisoformat(day)
    assert call("yom_haatzmaut", want.year) == want


# The first day of every month, from hebcal.com. 5784 is a leap year with a
# short Heshvan and Kislev, 5785 an ordinary year with a long Heshvan and
# Kislev.
_MONTH_STARTS = {
    5784: {
        7: "2023-09-16",
        8: "2023-10-16",
        9: "2023-11-14",
        10: "2023-12-13",
        11: "2024-01-11",
        12: "2024-02-10",
        13: "2024-03-11",
        1: "2024-04-09",
        2: "2024-05-09",
        3: "2024-06-07",
        4: "2024-07-07",
        5: "2024-08-05",
        6: "2024-09-04",
    },
    5785: {
        7: "2024-10-03",
        8: "2024-11-02",
        9: "2024-12-02",
        10: "2025-01-01",
        11: "2025-01-30",
        12: "2025-03-01",
        1: "2025-03-30",
        2: "2025-04-29",
        3: "2025-05-28",
        4: "2025-06-27",
        5: "2025-07-26",
        6: "2025-08-25",
    },
}


@pytest.mark.parametrize("hebrew_year", _MONTH_STARTS)
def test_hebrew_to_gregorian_starts_every_month_on_the_right_day(hebrew_year: int) -> None:
    for month, want in _MONTH_STARTS[hebrew_year].items():
        assert hebrew_to_gregorian(hebrew_year, month, 1).isoformat() == want


def test_hebrew_to_gregorian_postpones_rosh_hashanah_to_avoid_impossible_year_lengths() -> None:
    # Keeping 5745 as is would make it 356 days long, and the year before 5766
    # 382, so Rosh Hashanah moves by two days and by one.
    assert hebrew_to_gregorian(5745, 7, 1) == dt.date(1984, 9, 27)
    assert hebrew_to_gregorian(5766, 7, 1) == dt.date(2005, 10, 4)


def test_us_tx_has_rosh_hashanah_and_yom_kippur_in_every_year() -> None:
    for year in range(1970, 2051):
        names = {h.name for h in holidays_py.year_holidays(year, "us_tx")}
        assert {"Rosh Hashanah", "Yom Kippur"} <= names, year
