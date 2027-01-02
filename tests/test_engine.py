"""Tests for the resolver, registry and rule types (go-holidays' internal/engine tests)."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import pytest

from holidays_py import HolidaysError
from holidays_py._definition import FORMAL, INFORMAL, HolidayRule, YearRange, YearRangeKind
from holidays_py._engine import registry
from holidays_py._engine.resolve import (
    Resolved,
    apply_observed,
    compute_date,
    requested_region,
    resolve_year,
)

D = dt.date


@pytest.fixture
def country() -> Iterator[str]:
    """country is a scratch registry key, unregistered after the test."""
    yield "zz_engine"
    registry.unregister_country("zz_engine")


def rule(**kw: object) -> HolidayRule:
    fields: dict[str, object] = {"name": "Rule", "regions": ("zz",), "month": 1, "mday": 2}
    fields.update(kw)
    return HolidayRule(**fields)  # type: ignore[arg-type]


def resolve(rules: list[HolidayRule], country: str, **kw: bool) -> list[tuple[dt.date, str]]:
    registry.register_country(country, rules)
    return [
        (r.date, r.name)
        for r in resolve_year(2024, ("zz",), **{"informal": False, "observed": False, **kw})
    ]


class TestYearRange:
    @pytest.mark.parametrize(
        ("kind", "years", "year", "want"),
        [
            (YearRangeKind.UNTIL, (2000,), 2000, True),
            (YearRangeKind.UNTIL, (2000,), 2001, False),
            (YearRangeKind.FROM, (2000,), 1999, False),
            (YearRangeKind.FROM, (2000,), 2000, True),
            (YearRangeKind.LIMITED, (1999, 2001), 2001, True),
            (YearRangeKind.LIMITED, (1999, 2001), 2000, False),
            (YearRangeKind.BETWEEN, (1999, 2001), 2000, True),
            (YearRangeKind.BETWEEN, (1999, 2001), 2002, False),
            (YearRangeKind.ANY, (), 1, True),
        ],
    )
    def test_matches(
        self, kind: YearRangeKind, years: tuple[int, ...], year: int, want: bool
    ) -> None:
        assert YearRange(kind, years).matches(year) is want

    def test_a_rule_applies_if_any_range_matches(self) -> None:
        r = rule(
            year_ranges=(
                YearRange(YearRangeKind.LIMITED, (1990,)),
                YearRange(YearRangeKind.FROM, (2020,)),
            )
        )
        assert r.applies_in(1990)
        assert not r.applies_in(2000)
        assert r.applies_in(2024)


class TestResolveYear:
    def test_skips_a_rule_outside_its_years(self, country: str) -> None:
        assert (
            resolve([rule(year_ranges=(YearRange(YearRangeKind.UNTIL, (2000,)),))], country) == []
        )

    def test_skips_informal_unless_requested(self, country: str) -> None:
        rules = [rule(type=INFORMAL)]
        assert resolve(rules, country) == []
        assert resolve(rules, country, informal=True) == [(D(2024, 1, 2), "Rule")]

    def test_skips_a_rule_for_other_regions(self, country: str) -> None:
        assert resolve([rule(regions=("yy",))], country) == []

    def test_skips_a_rule_whose_date_does_not_exist(self, country: str) -> None:
        assert resolve([rule(mday=0, week=5, wday=1, month=2)], country) == []

    def test_applies_observed_only_when_requested(self, country: str) -> None:
        rules = [rule(mday=6, observed="to_monday_if_weekend")]  # Saturday
        assert resolve(rules, country) == [(D(2024, 1, 6), "Rule")]
        assert resolve(rules, country, observed=True) == [(D(2024, 1, 8), "Rule")]

    def test_drops_a_holiday_whose_observed_method_gives_no_date(self, country: str) -> None:
        name = "zz_engine_observed_none"
        registry.register_method(name, lambda a: None)
        assert resolve([rule(observed=name)], country, observed=True) == []

    def test_notes_the_rule_on_a_function_error(self, country: str) -> None:
        name = "zz_engine_raises"

        def boom(a: registry.MethodArgs) -> dt.date:
            raise HolidaysError("boom")

        registry.register_method(name, boom)
        with pytest.raises(HolidaysError, match="boom") as exc:
            resolve([rule(name="Broken", mday=0, function=name)], country)
        assert "while resolving rule 'Broken'" in exc.value.__notes__

    def test_notes_the_rule_on_an_observed_error(self, country: str) -> None:
        with pytest.raises(HolidaysError, match="unregistered observed method") as exc:
            resolve([rule(name="Broken", observed="zz_engine_missing")], country, observed=True)
        assert exc.value.__notes__ == ["while resolving rule 'Broken' observed=zz_engine_missing"]

    def test_merges_regions_in_first_seen_order_at_the_first_rules_position(
        self, country: str
    ) -> None:
        rules = [
            rule(regions=("zz",), excluded_regions=("zz_a",)),
            rule(name="Other"),
            rule(regions=("zz_a", "zz")),
            rule(regions=("zz_b",), mday=0, week=1, wday=2),
        ]
        registry.register_country(country, rules)
        assert resolve_year(2024, ("zz_",), informal=False, observed=False) == [
            Resolved(D(2024, 1, 2), "Rule", ("zz", "zz_a", "zz_b"), False),
            Resolved(D(2024, 1, 2), "Other", ("zz",), False),
        ]

    def test_keeps_the_same_name_on_different_dates_apart(self, country: str) -> None:
        assert resolve([rule(), rule(mday=3)], country) == [
            (D(2024, 1, 2), "Rule"),
            (D(2024, 1, 3), "Rule"),
        ]

    def test_merges_by_the_observed_date(self, country: str) -> None:
        rules = [
            rule(regions=("zz_a",), mday=6, observed="to_monday_if_weekend"),
            rule(regions=("zz_b",), mday=6),
            rule(regions=("zz_c",), mday=8),
        ]
        registry.register_country(country, rules)
        assert resolve_year(2024, ("zz_",), informal=False, observed=True) == [
            Resolved(D(2024, 1, 8), "Rule", ("zz_a", "zz_c"), False),
            Resolved(D(2024, 1, 6), "Rule", ("zz_b",), False),
        ]

    @pytest.mark.parametrize(
        ("first", "second", "want"),
        [(INFORMAL, FORMAL, False), (FORMAL, INFORMAL, False), (INFORMAL, INFORMAL, True)],
    )
    def test_a_merged_holiday_is_informal_only_when_every_rule_is(
        self, country: str, first: int, second: int, want: bool
    ) -> None:
        registry.register_country(country, [rule(type=first), rule(type=second)])
        (got,) = resolve_year(2024, ("zz",), informal=True, observed=False)
        assert got.informal is want


class TestComputeDate:
    def test_fixed_date_and_nth_weekday(self) -> None:
        assert compute_date(rule(month=7, mday=4), 2024) == D(2024, 7, 4)
        assert compute_date(rule(month=11, mday=0, week=4, wday=4), 2024) == D(2024, 11, 28)
        assert compute_date(rule(month=5, mday=0, week=-1, wday=1), 2024) == D(2024, 5, 27)

    def test_errors_for_an_unregistered_function(self) -> None:
        with pytest.raises(HolidaysError, match="unregistered method"):
            compute_date(rule(function="zz_engine_absent"), 2024)

    def test_errors_for_a_rule_with_nothing_to_compute(self) -> None:
        with pytest.raises(HolidaysError, match="no mday, wday/week, or function"):
            compute_date(rule(mday=0), 2024)

    def test_passes_the_first_rule_region_and_forces_the_year(self) -> None:
        name = "zz_engine_capture"
        seen: list[registry.MethodArgs] = []

        def next_year(a: registry.MethodArgs) -> dt.date:
            seen.append(a)
            return D(a.year + 1, 1, 30)

        registry.register_method(name, next_year)
        got = compute_date(
            rule(regions=("kr", "zz"), month=0, mday=0, function=name, function_modifier=-1), 2024
        )
        assert got == D(2024, 1, 29)
        assert seen == [registry.MethodArgs(2024, 0, 0, None, "kr")]

    def test_a_function_with_no_regions_sees_an_empty_region(self) -> None:
        name = "zz_engine_region"
        registry.register_method(name, lambda a: D(a.year, 5, 5) if a.region == "" else None)
        assert compute_date(rule(regions=(), function=name), 2024) == D(2024, 5, 5)

    def test_a_function_giving_no_date_is_not_forced(self) -> None:
        name = "zz_engine_none"
        registry.register_method(name, lambda a: None)
        assert compute_date(rule(function=name, function_modifier=3), 2024) is None


class TestObserved:
    def test_requested_region(self) -> None:
        assert requested_region(()) == ""
        assert requested_region(("us_ut", "us")) == "us_ut"

    def test_apply_observed(self) -> None:
        with pytest.raises(HolidaysError, match="unregistered observed method"):
            apply_observed("zz_engine_absent", D(2024, 1, 1), "")
        name = "zz_engine_observed_args"
        seen: list[registry.MethodArgs] = []

        def capture(a: registry.MethodArgs) -> dt.date | None:
            seen.append(a)
            return a.date

        registry.register_method(name, capture)
        assert apply_observed(name, D(2024, 2, 3), "us") == D(2024, 2, 3)
        assert seen == [registry.MethodArgs(2024, 2, 3, D(2024, 2, 3), "us")]


class TestRegistry:
    def test_register_method_rejects_duplicates(self) -> None:
        registry.register_method("zz_engine_once", lambda a: None)
        assert registry.is_method_registered("zz_engine_once")
        assert not registry.is_method_registered("zz_engine_never")
        with pytest.raises(ValueError, match="already registered"):
            registry.register_method("zz_engine_once", lambda a: None)

    def test_rules_for_country(self, country: str) -> None:
        rules = (rule(),)
        registry.register_country(country, rules)
        assert registry.rules_for_country(country) == rules
        assert registry.rules_for_country("zz_engine_absent") == ()

    def test_unregistering_invalidates_matching(self, country: str) -> None:
        registry.register_country(country, [rule()])
        assert registry.matching_rules(("zz",))
        registry.unregister_country(country)
        assert registry.matching_rules(("zz",)) == ()

    def test_matching_cache_is_bounded(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(registry, "_MATCHING_MAX", 2)
        registry.matching_rules(("zz_a",))
        registry.matching_rules(("zz_b",))
        registry.matching_rules(("zz_c",))
        assert list(registry._matching) == [("zz_c",)]

    @pytest.mark.parametrize(
        ("rule_regions", "excluded", "requested", "want"),
        [
            (("us",), (), (), True),
            (("us",), (), ("us",), True),
            (("us",), (), ("us_ga",), True),
            (("us_ga",), (), ("us",), False),
            (("usa",), (), ("us",), False),
            (("gb",), (), ("gb_",), True),
            (("gb_sct",), (), ("gb_eng_",), True),
            (("gbx",), (), ("gb_",), False),
            (("us",), ("us_hi",), ("us_hi",), False),
            (("us",), ("us_hi",), ("us_hi_x",), False),
            (("us",), ("us_hi",), ("us_hi", "us_ca"), True),
            (("us",), ("us_hi",), ("us_",), True),
        ],
    )
    def test_rule_matches_requested(
        self,
        rule_regions: tuple[str, ...],
        excluded: tuple[str, ...],
        requested: tuple[str, ...],
        want: bool,
    ) -> None:
        r = rule(regions=rule_regions, excluded_regions=excluded)
        assert registry.rule_matches_requested(r, requested) is want
