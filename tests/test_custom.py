"""Tests for load_custom, unload_custom and register_method (go-holidays' load_custom_test.go)."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from pathlib import Path

import pytest

import holidays_py
from holidays_py import HolidaysError, MethodArgs

WriteYaml = Callable[[str, str], Path]
D = dt.date

SIMPLE = """\
months:
  6:
  - name: Company Founding
    regions: [my_custom_region]
    mday: 1
"""


def names(hs: list[holidays_py.Holiday]) -> list[str]:
    return [h.name for h in hs]


def test_makes_a_custom_rule_visible(write_yaml: WriteYaml) -> None:
    holidays_py.load_custom(write_yaml("custom_holidays.yaml", SIMPLE))
    assert names(holidays_py.on(D(2013, 6, 1), "my_custom_region")) == ["Company Founding"]
    assert "my_custom_region" in holidays_py.available_regions()


def test_accepts_path_objects_and_strings(write_yaml: WriteYaml) -> None:
    path = write_yaml("as_string.yaml", SIMPLE)
    holidays_py.load_custom(str(path))
    assert holidays_py.on(D(2013, 6, 1), "my_custom_region")


def test_does_not_break_built_in_regions(write_yaml: WriteYaml) -> None:
    holidays_py.load_custom(write_yaml("custom_holidays.yaml", SIMPLE))
    assert names(holidays_py.on(D(2024, 12, 25), "us")) == ["Christmas Day"]


def test_adds_to_an_existing_region(write_yaml: WriteYaml) -> None:
    body = "months:\n  3:\n  - name: Extra US Day\n    regions: [us]\n    mday: 12\n"
    holidays_py.load_custom(write_yaml("extra_us.yaml", body))
    assert names(holidays_py.on(D(2024, 3, 12), "us_ca")) == ["Extra US Day"]


def test_normalizes_region_codes(write_yaml: WriteYaml) -> None:
    body = """\
months:
  4:
  - name: Team Day
    regions: [" MyTeam "]
    mday: 9
  - name: Not For Subteam
    regions: [Org]
    excluded_regions: [" ORG_Sub "]
    mday: 10
region_names:
  " MyTeam ": My Team
"""
    holidays_py.load_custom(write_yaml("team.yaml", body))
    assert names(holidays_py.on(D(2024, 4, 9), "myteam")) == ["Team Day"]
    assert names(holidays_py.on(D(2024, 4, 10), "org_other")) == ["Not For Subteam"]
    assert holidays_py.on(D(2024, 4, 10), "org_sub") == []
    assert holidays_py.on(D(2024, 4, 10), "org_sub_deeper") == []
    # A wildcard request is never blocked by exclusions.
    assert names(holidays_py.on(D(2024, 4, 10), "org_")) == ["Not For Subteam"]


def test_errors_for_an_excluded_region_outside_the_rules_regions(write_yaml: WriteYaml) -> None:
    body = (
        "months:\n  1:\n  - name: X\n    regions: [us]\n"
        "    excluded_regions: [ca_on]\n    mday: 2\n"
    )
    with pytest.raises(HolidaysError, match="not a strict descendant"):
        holidays_py.load_custom(write_yaml("bad_exclusion.yaml", body))


def test_errors_for_an_unregistered_function(write_yaml: WriteYaml) -> None:
    body = "months:\n  0:\n  - name: X\n    regions: [zz]\n    function: zz_missing(year)\n"
    with pytest.raises(HolidaysError, match="unregistered method 'zz_missing'"):
        holidays_py.load_custom(write_yaml("missing_fn.yaml", body))


def test_errors_for_an_unregistered_observed_method(write_yaml: WriteYaml) -> None:
    body = (
        "months:\n  1:\n  - name: X\n    regions: [zz]\n    mday: 2\n    observed: zz_nope(date)\n"
    )
    with pytest.raises(HolidaysError, match="unregistered observed method 'zz_nope'"):
        holidays_py.load_custom(write_yaml("missing_observed.yaml", body))


def test_resolves_methods_registered_before_loading(write_yaml: WriteYaml) -> None:
    seen: list[MethodArgs] = []

    def ides(a: MethodArgs) -> dt.date:
        seen.append(a)
        return dt.date(a.year, 3, 15)

    holidays_py.register_method("zz_ides_of_march", ides)
    holidays_py.register_method(
        "zz_push_to_monday",
        lambda a: a.date and a.date + dt.timedelta(days=(8 - a.date.isoweekday()) % 7),
    )
    body = """\
months:
  0:
  - name: Ides
    regions: [rome]
    function: zz_ides_of_march(year)
    observed: zz_push_to_monday(date)
"""
    holidays_py.load_custom(write_yaml("rome.yaml", body))
    assert names(holidays_py.on(D(2025, 3, 15), "rome")) == ["Ides"]  # a Saturday
    assert names(holidays_py.on(D(2025, 3, 17), "rome", observed=True)) == ["Ides"]
    assert seen[0] == MethodArgs(year=2025, month=0, day=0, date=None, region="rome")


def test_register_method_rejects_a_taken_name() -> None:
    with pytest.raises(ValueError, match="already registered"):
        holidays_py.register_method("easter", lambda a: None)


def test_errors_when_called_with_no_paths() -> None:
    with pytest.raises(HolidaysError, match="at least one path"):
        holidays_py.load_custom()


def test_errors_for_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(HolidaysError, match="read"):
        holidays_py.load_custom(tmp_path / "nope.yaml")


def test_errors_when_the_filename_has_no_base_name(write_yaml: WriteYaml) -> None:
    with pytest.raises(HolidaysError, match="cannot derive registry key"):
        holidays_py.load_custom(write_yaml(".yaml", SIMPLE))


def test_errors_for_invalid_yaml(write_yaml: WriteYaml) -> None:
    with pytest.raises(HolidaysError, match="parse"):
        holidays_py.load_custom(write_yaml("broken.yaml", "months: [unclosed\n"))


def test_is_all_or_nothing(write_yaml: WriteYaml) -> None:
    good = write_yaml("good_one.yaml", SIMPLE)
    bad = write_yaml("bad_one.yaml", "months: {1: [{name: X}]}\n")
    with pytest.raises(HolidaysError, match="missing regions"):
        holidays_py.load_custom(good, bad)
    assert holidays_py.on(D(2013, 6, 1), "my_custom_region") == []


def test_accepts_a_region_names_block(write_yaml: WriteYaml) -> None:
    body = SIMPLE + "region_names:\n  my_custom_region: My Custom Region\n"
    holidays_py.load_custom(write_yaml("named.yaml", body))
    assert holidays_py.on(D(2013, 6, 1), "my_custom_region")


def test_reloading_the_same_base_name_replaces_the_rules(
    write_yaml: WriteYaml, tmp_path: Path
) -> None:
    holidays_py.load_custom(write_yaml("holidays.yaml", SIMPLE))
    other = tmp_path / "elsewhere"
    other.mkdir()
    moved = other / "holidays.yml"
    moved.write_text(SIMPLE.replace("mday: 1", "mday: 2"))
    holidays_py.load_custom(moved)
    assert holidays_py.on(D(2013, 6, 1), "my_custom_region") == []
    assert names(holidays_py.on(D(2013, 6, 2), "my_custom_region")) == ["Company Founding"]


def test_unload_removes_the_rules_and_ignores_unknown_paths(write_yaml: WriteYaml) -> None:
    path = write_yaml("temporary.yaml", SIMPLE)
    holidays_py.load_custom(path)
    holidays_py.unload_custom(path, "never_loaded.yaml", "no_extension")
    assert holidays_py.on(D(2013, 6, 1), "my_custom_region") == []


def test_load_and_unload_clear_the_cache(write_yaml: WriteYaml) -> None:
    holidays_py.cache_between(D(2013, 1, 1), D(2013, 12, 31), "my_custom_region")
    path = write_yaml("cached.yaml", SIMPLE)
    holidays_py.load_custom(path)
    assert holidays_py.on(D(2013, 6, 1), "my_custom_region")
    holidays_py.cache_between(D(2013, 1, 1), D(2013, 12, 31), "my_custom_region")
    holidays_py.unload_custom(path)
    assert holidays_py.on(D(2013, 6, 1), "my_custom_region") == []
