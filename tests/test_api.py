"""Tests for the lookup functions, mirroring go-holidays' holidays_test.go."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

import holidays_py
from holidays_py import Holiday, _cache
from holidays_py._generator.__main__ import select_input_files
from holidays_py._generator.parse import parse_region_file

D = dt.date
DEFINITIONS = Path(__file__).parent.parent / "definitions"


def names(hs: list[Holiday]) -> list[str]:
    return [h.name for h in hs]


class TestOn:
    def test_finds_a_holiday(self) -> None:
        assert names(holidays_py.on(D(2008, 4, 25), "au")) == ["ANZAC Day"]

    def test_checks_multiple_regions(self) -> None:
        hs = holidays_py.on(D(2008, 1, 1), ["us", "fr"])
        assert {(h.name, h.regions) for h in hs} == {
            ("New Year's Day", ("us",)),
            ("Jour de l'an", ("fr",)),
        }

    def test_no_regions_means_every_region(self) -> None:
        hs = holidays_py.on(D(2007, 4, 25))
        assert {"ANZAC Day", "Festa della Liberazione"} <= set(names(hs))

    def test_accepts_a_datetime_and_uses_its_own_calendar_day(self) -> None:
        tz = dt.timezone(dt.timedelta(hours=-10))
        late = dt.datetime(2024, 7, 4, 23, 30, tzinfo=tz)  # already July 5 in UTC
        assert names(holidays_py.on(late, "us")) == ["Independence Day"]

    def test_rejects_a_non_date(self) -> None:
        with pytest.raises(TypeError, match="expected a date"):
            holidays_py.on("2024-07-04", "us")  # type: ignore[arg-type]

    def test_informal_and_observed(self) -> None:
        assert holidays_py.on(D(2018, 2, 14), "us") == []
        assert names(holidays_py.on(D(2018, 2, 14), "us", informal=True)) == ["Valentine's Day"]
        assert holidays_py.on(D(2007, 7, 2), "ca_bc") == []
        assert names(holidays_py.on(D(2007, 7, 2), "ca_bc", observed=True)) == ["Canada Day"]

    def test_marks_informal_holidays(self) -> None:
        (h,) = holidays_py.on(D(2018, 2, 14), "us", informal=True)
        assert h.informal
        (h,) = holidays_py.on(D(2018, 7, 4), "us", informal=True)
        assert not h.informal


class TestWildcards:
    def test_matches_the_country_and_every_subregion(self) -> None:
        hs = holidays_py.on(D(2017, 3, 13), "au_")
        assert set(names(hs)) == {
            "Eight Hours Day",
            "Labour Day",
            "March Public Holiday",
            "Canberra Day",
        }
        assert holidays_py.on(D(2017, 3, 13), "au") == []

    def test_multi_segment_wildcard_includes_country_wide_holidays(self) -> None:
        assert names(holidays_py.on(D(2017, 1, 26), "au_vic_")) == ["Australia Day"]

    def test_multi_segment_wildcard_is_the_country_wildcard(self) -> None:
        span = (D(2024, 1, 1), D(2024, 12, 31))
        assert holidays_py.between(*span, "au_vic_") == holidays_py.between(*span, "au_")

    def test_keeps_both_labour_day_and_queens_birthday_on_the_same_date(self) -> None:
        hs = holidays_py.on(D(2020, 10, 5), "au_")
        assert {"Labour Day", "Queen's Birthday"} <= set(names(hs))


class TestRegionNormalization:
    def test_lowercases_and_trims(self) -> None:
        want = holidays_py.on(D(2024, 7, 4), "us")
        assert holidays_py.on(D(2024, 7, 4), "US") == want
        assert holidays_py.on(D(2024, 7, 4), ["  us ", "", " "]) == want

    def test_preserves_a_wildcard_underscore(self) -> None:
        assert holidays_py.on(D(2017, 3, 13), " AU_ ") == holidays_py.on(D(2017, 3, 13), "au_")

    def test_an_empty_list_is_every_region(self) -> None:
        assert holidays_py.on(D(2007, 4, 25), []) == holidays_py.on(D(2007, 4, 25))

    def test_an_unknown_region_matches_nothing(self) -> None:
        assert holidays_py.on(D(2024, 12, 25), "zz_nowhere") == []

    def test_rejects_non_string_codes(self) -> None:
        with pytest.raises(TypeError, match="region codes must be strings"):
            holidays_py.on(D(2024, 1, 1), [1])  # type: ignore[list-item]


class TestBetween:
    def test_returns_sorted_holidays_in_range(self) -> None:
        hs = holidays_py.between(D(2008, 7, 1), D(2008, 7, 31), ["ca", "us"])
        assert names(hs) == ["Canada Day", "Independence Day"]

    def test_errors_when_end_is_before_start(self) -> None:
        with pytest.raises(ValueError, match="before start"):
            holidays_py.between(D(2024, 2, 1), D(2024, 1, 1), "us")

    def test_includes_a_next_year_holiday_observed_back_into_range(self) -> None:
        hs = holidays_py.between(D(2021, 12, 31), D(2021, 12, 31), "us", observed=True)
        assert names(hs) == ["New Year's Day"]

    def test_returns_a_holiday_defined_for_several_requested_regions_once(self) -> None:
        hs = holidays_py.between(D(2024, 3, 29), D(2024, 3, 31), ["us", "ca"], informal=True)
        assert names(hs).count("Easter Sunday") == 1
        # Good Friday is informal in us and formal in some states and in ca.
        assert names(hs).count("Good Friday") == 1

    def test_skips_a_look_ahead_year_past_the_lunar_tables(self) -> None:
        hs = holidays_py.between(D(2100, 1, 1), D(2100, 12, 31), "kr")
        assert hs
        assert all(h.date.year == 2100 for h in hs)

    def test_raises_for_a_requested_year_past_the_lunar_tables(self) -> None:
        with pytest.raises(holidays_py.UnsupportedYearError):
            holidays_py.between(D(2101, 1, 1), D(2101, 12, 31), "kr")

    def test_distinguishes_formal_from_informal(self) -> None:
        span = (D(2024, 1, 1), D(2024, 12, 31))
        formal = holidays_py.between(*span, "us")
        everything = holidays_py.between(*span, "us", informal=True)
        assert not any(h.informal for h in formal)
        assert {h for h in everything if not h.informal} == set(formal)
        assert any(h.informal for h in everything)


class TestYearHolidays:
    def test_returns_the_whole_year(self) -> None:
        hs = holidays_py.year_holidays(2016, "ca_on")
        assert hs[0].date.year == 2016
        assert "Christmas Day" in names(hs)
        assert hs == sorted(hs, key=lambda h: (h.date, h.name))

    def test_propagates_an_unsupported_year(self) -> None:
        with pytest.raises(holidays_py.UnsupportedYearError):
            holidays_py.year_holidays(2101, "kr")


class TestYearHolidaysFrom:
    def test_from_january_first_is_the_full_year(self) -> None:
        hs = holidays_py.year_holidays_from(D(2016, 1, 1), "ca_on")
        assert hs == holidays_py.between(D(2016, 1, 1), D(2016, 12, 31), "ca_on")

    def test_from_mid_year_is_the_remainder(self) -> None:
        hs = holidays_py.year_holidays_from(D(2016, 2, 23), "ca_on")
        assert names(hs) == [
            "Good Friday",
            "Victoria Day",
            "Canada Day",
            "Labour Day",
            "Thanksgiving",
            "Christmas Day",
            "Boxing Day",
        ]

    def test_includes_a_next_year_holiday_observed_back_into_range(self) -> None:
        hs = holidays_py.year_holidays_from(D(2021, 12, 1), "us", observed=True)
        assert (D(2021, 12, 31), "New Year's Day") in [(h.date, h.name) for h in hs]

    def test_tolerates_a_look_ahead_failure_at_the_top_of_the_lunar_tables(self) -> None:
        assert holidays_py.year_holidays_from(D(2100, 1, 1), "kr")

    def test_propagates_a_primary_year_failure(self) -> None:
        with pytest.raises(holidays_py.UnsupportedYearError):
            holidays_py.year_holidays_from(D(2101, 1, 1), "kr")

    def test_emits_both_seollal_days_that_flank_seollal(self) -> None:
        hs = holidays_py.year_holidays_from(D(2017, 1, 1), "kr")
        seollal = [h.date for h in hs if "설날" in h.name]
        assert D(2017, 1, 27) in seollal
        assert D(2017, 1, 29) in seollal


class TestNextHolidays:
    def test_returns_the_next_holidays(self) -> None:
        hs = holidays_py.next_holidays(D(2016, 2, 23), 3, "us", informal=True)
        assert names(hs) == ["St. Patrick's Day", "Good Friday", "Easter Sunday"]

    def test_includes_the_start_date(self) -> None:
        assert names(holidays_py.next_holidays(D(2024, 12, 25), 1, "us")) == ["Christmas Day"]

    def test_crosses_years_as_needed(self) -> None:
        hs = holidays_py.next_holidays(D(2024, 12, 26), 25, "us")
        assert len(hs) == 25
        assert hs[-1].date.year == 2027

    @pytest.mark.parametrize("count", [0, -1, True, 1.5])
    def test_requires_a_positive_integer_count(self, count: int) -> None:
        with pytest.raises(ValueError, match="positive integer"):
            holidays_py.next_holidays(D(2024, 1, 1), count, "us")

    def test_gives_up_after_a_hundred_years(self) -> None:
        assert holidays_py.next_holidays(D(2024, 1, 1), 5, "zz_nowhere") == []

    def test_propagates_a_resolution_error(self) -> None:
        with pytest.raises(holidays_py.UnsupportedYearError):
            holidays_py.next_holidays(D(2100, 12, 1), 50, "kr")


class TestAnyHolidaysDuringWorkWeek:
    def test_any_region(self) -> None:
        assert holidays_py.any_holidays_during_work_week(D(2016, 1, 1))

    def test_true_for_a_holiday_week_false_otherwise(self) -> None:
        assert holidays_py.any_holidays_during_work_week(D(2024, 12, 24), "us")
        assert not holidays_py.any_holidays_during_work_week(D(2024, 3, 12), "us")

    def test_saturday_uses_the_preceding_week(self) -> None:
        assert holidays_py.any_holidays_during_work_week(D(2024, 7, 6), "us")

    def test_sunday_uses_the_following_week(self) -> None:
        assert holidays_py.any_holidays_during_work_week(D(2024, 12, 22), "us")
        assert not holidays_py.any_holidays_during_work_week(D(2024, 7, 7), "us")

    def test_honors_informal_and_observed(self) -> None:
        valentines = D(2018, 2, 14)
        assert holidays_py.any_holidays_during_work_week(valentines, "us", informal=True)
        assert not holidays_py.any_holidays_during_work_week(valentines, "us")
        veterans_observed = D(2018, 11, 12)
        assert holidays_py.any_holidays_during_work_week(veterans_observed, "us", observed=True)
        assert not holidays_py.any_holidays_during_work_week(veterans_observed, "us")


class TestRegions:
    def test_available_regions_are_sorted_and_complete(self) -> None:
        defined = {
            region
            for path in select_input_files(DEFINITIONS, "")
            for rule in parse_region_file(path.stem, path.read_bytes()).rules
            for region in rule.regions
        }
        assert defined, "definitions/ is empty, run: git submodule update --init definitions"
        assert holidays_py.available_regions() == sorted(defined)

    def test_region_name(self) -> None:
        assert holidays_py.region_name("gb_sct") == "Scotland"
        assert holidays_py.region_name("ch_ge") == "Genève"
        assert holidays_py.region_name("zz_nowhere") is None

    def test_region_names_is_a_copy(self) -> None:
        names_ = holidays_py.region_names()
        assert names_["ch_ge"] == "Genève"
        names_["ch_ge"] = "changed"
        assert holidays_py.region_name("ch_ge") == "Genève"


class TestCache:
    def test_cached_results_match_uncached(self) -> None:
        span = (D(2024, 1, 1), D(2024, 12, 31))
        want = holidays_py.between(*span, ["ca", "us"], observed=True)
        holidays_py.cache_between(*span, ["us", "ca"], observed=True)
        assert holidays_py.between(*span, ["ca", "us"], observed=True) == want
        assert names(holidays_py.on(D(2024, 7, 4), ["us", "ca"], observed=True)) == [
            "Independence Day"
        ]

    def test_a_narrower_range_returns_only_its_subset(self) -> None:
        holidays_py.cache_between(D(2024, 1, 1), D(2024, 12, 31), "us")
        hs = holidays_py.between(D(2024, 6, 1), D(2024, 8, 31), "us")
        assert names(hs) == ["Juneteenth National Independence Day", "Independence Day"]

    def test_is_answered_from_the_cache(self, monkeypatch: pytest.MonkeyPatch) -> None:
        holidays_py.cache_between(D(2024, 1, 1), D(2024, 12, 31), "us")

        def fail(*args: object, **kwargs: object) -> object:
            raise AssertionError("cache hit expected")

        monkeypatch.setattr("holidays_py._api.compute_between", fail)
        assert names(holidays_py.on(D(2024, 12, 25), "us")) == ["Christmas Day"]

    def test_misses_outside_the_range_or_with_other_options(self) -> None:
        holidays_py.cache_between(D(2024, 6, 1), D(2024, 6, 30), "us")
        assert names(holidays_py.on(D(2024, 7, 4), "us")) == ["Independence Day"]
        assert names(holidays_py.on(D(2024, 5, 27), "us")) == ["Memorial Day"]
        assert names(holidays_py.on(D(2024, 6, 19), "us", informal=True)) == [
            "Juneteenth National Independence Day"
        ]

    def test_breaks_a_same_date_tie_by_name(self) -> None:
        holidays_py.cache_between(D(2024, 1, 1), D(2024, 12, 31), ["us", "fr"])
        hs = holidays_py.on(D(2024, 1, 1), ["us", "fr"])
        assert names(hs) == sorted(names(hs))

    def test_rejects_end_before_start_and_caches_nothing(self) -> None:
        with pytest.raises(ValueError, match="before start"):
            holidays_py.cache_between(D(2024, 2, 1), D(2024, 1, 1), "us")
        assert not _cache._entries

    def test_reset_clears_it(self) -> None:
        holidays_py.cache_between(D(2024, 1, 1), D(2024, 1, 31), "us")
        assert _cache._entries
        holidays_py.reset_cache()
        assert not _cache._entries
