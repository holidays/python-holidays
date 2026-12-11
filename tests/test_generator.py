"""Tests for the definitions parser, the emitter and gen-holidays."""

from __future__ import annotations

import ast
import textwrap
from pathlib import Path

import pytest

from holidays_py._definition import INFORMAL, YearRange, YearRangeKind
from holidays_py._generator import __main__ as gen
from holidays_py._generator.emit import (
    UnportedMethodsError,
    emit_definitions,
    emit_package_init,
    emit_test_helpers,
    emit_tests,
    validate,
)
from holidays_py._generator.parse import (
    DefinitionError,
    ExpectedSpec,
    load_yaml,
    parse_call,
    parse_flex_date,
    parse_region_file,
)
from holidays_py._generator.source_tag import load_source_tag, normalize_source_tag

FULL = """\
months:
  0:
  - name: Good Friday
    regions: [zz]
    function: easter(year)
    function_modifier: -2
    type: informal
  1:
  - name: "New Year's Day"
    regions: [zz, zz_a]
    mday: 1
    observed: to_monday_if_weekend(date)
    year_ranges:
      from: 1990
  - name: Ranged
    regions: [zz]
    excluded_regions: [zz_a]
    wday: 1
    week: -1
    year_ranges:
      between:
        start: 2000
        end: 2010
  - name: Limited
    regions: [zz]
    mday: 5
    type: Formal
    year_ranges:
      limited: [2001, 2003]
  - name: Until
    regions: [zz]
    mday: 6
    year_ranges:
      until: 1999
methods:
  helper:
    arguments: year, month
    ruby: |
      Date.civil(year, month, 1)
  bare:
    ruby: nil
region_names:
  zz: Zedland
tests:
  - given:
      date: ['2024-1-1', '2024-01-02']
      regions: [zz]
      options: [informal, observed]
    expect:
      name: "New Year's Day"
  - given:
      date: 2024-1-3
      regions: [zz]
      options: informal
    expect:
      holiday: false
  - given:
      date: '2024-1-1'
    expect:
      holyday: true
  - given:
      date: ['not-a-date', '2024-02-30']
    expect:
      holiday: true
"""


def parse(body: str) -> object:
    return parse_region_file("zz", textwrap.dedent(body))


class TestParse:
    def test_parses_every_field(self, capsys: pytest.CaptureFixture[str]) -> None:
        rf = parse_region_file("zz", FULL)
        good_friday, new_year, ranged, limited, until = rf.rules
        assert (good_friday.month, good_friday.function, good_friday.function_args) == (
            0,
            "easter",
            ("year",),
        )
        assert (good_friday.function_modifier, good_friday.type) == (-2, INFORMAL)
        assert (new_year.observed, new_year.wday) == ("to_monday_if_weekend", -1)
        assert new_year.year_ranges == (YearRange(YearRangeKind.FROM, (1990,)),)
        assert (ranged.excluded_regions, ranged.wday, ranged.week) == (("zz_a",), 1, -1)
        assert ranged.year_ranges == (YearRange(YearRangeKind.BETWEEN, (2000, 2010)),)
        assert limited.year_ranges == (YearRange(YearRangeKind.LIMITED, (2001, 2003)),)
        assert until.year_ranges == (YearRange(YearRangeKind.UNTIL, (1999,)),)
        assert rf.methods["helper"].arguments == ("year", "month")
        assert rf.methods["bare"].arguments == ()
        assert rf.region_names == {"zz": "Zedland"}
        assert [t.dates for t in rf.tests] == [
            ("2024-1-1", "2024-01-02"),
            ("2024-1-3",),
            ("2024-1-1",),
        ]
        assert rf.tests[0].options == ("informal", "observed")
        assert rf.tests[1].expected == ExpectedSpec("", False)
        assert rf.tests[2].expected == ExpectedSpec("", True)
        assert "skipping unparseable dates ['not-a-date', '2024-02-30']" in capsys.readouterr().err

    def test_uses_yaml_1_2_scalars(self) -> None:
        doc = load_yaml("a: [no, yes, on, off, 2017-2-28, true, False, 0o17, 0x1f, 08, 1.5, ~]")
        assert doc == {
            "a": ["no", "yes", "on", "off", "2017-2-28", True, False, 15, 31, 8, 1.5, None]
        }

    def test_empty_file_and_empty_month(self) -> None:
        assert parse_region_file("zz", "").rules == []
        assert parse_region_file("zz", "months:\n  1:\n").rules == []

    @pytest.mark.parametrize(
        ("body", "message"),
        [
            ("months: [unclosed", "parse zz.yaml"),
            ("a: 1\na: 2", "already defined"),
            ("- 1", "expected a mapping"),
            ("bogus: 1", "unknown field(s) bogus"),
            ("months: [1]", "months: expected a mapping"),
            ("months: {x: []}", "months key: expected an integer"),
            ("months: {~: []}", "null month key"),
            ("months: {1: {name: x}}", "month 1: expected a list"),
            ("months: {1: [{regions: [zz]}]}", "missing name"),
            ("months: {1: [{name: x}]}", "missing regions"),
            ("months: {1: [{name: x, regions: zz}]}", "regions: expected a list"),
            ("months: {1: [{name: 5, regions: [zz]}]}", "expected a string"),
            ("months: {1: [{name: x, regions: [zz], mday: true}]}", "mday: expected an integer"),
            ("months: {1: [{name: x, regions: [zz], mday: one}]}", "mday: expected an integer"),
            ("months: {1: [{name: x, regions: [zz], type: other}]}", "unknown type 'other'"),
            (
                "months: {1: [{name: x, regions: [zz], function: 'nope'}]}",
                "invalid call expression",
            ),
            ("months: {1: [{name: x, regions: [zz], observed: 'a(b'}]}", "invalid call expression"),
            (
                "months: {1: [{name: x, regions: [zz], excluded_regions: [us]}]}",
                "not a strict descendant",
            ),
            ("months: {1: [{name: x, regions: [zz], year_ranges: {}}]}", "exactly one of"),
            ("months: {1: [{name: x, regions: [zz], year_ranges: {from: 1, until: 2}}]}", "got 2"),
            (
                "months: {1: [{name: x, regions: [zz], year_ranges: {limited: 2000}}]}",
                "limited: expected a list",
            ),
            ("months: {1: [{name: x, regions: [zz], year_ranges: {limited: [~]}}]}", "got null"),
            ("months: {1: [{name: x, regions: [zz], year_ranges: 5}]}", "expected a mapping"),
            ("region_names: {zz: 5}", "region_names zz: expected a string"),
            ("region_names: {5: x}", "region_names key: expected a string"),
            ("methods: {m: {lisp: x}}", "unknown field(s) lisp"),
            ("tests: {a: 1}", "tests: expected a list"),
            ("tests: [{given: {}, expect: {name: x}}]", "missing date"),
            ("tests: [{given: {date: {a: 1}}, expect: {name: x}}]", "expected a string or list"),
            ("tests: [{given: {date: [[1]]}, expect: {name: x}}]", "non-scalar"),
            (
                "tests: [{given: {date: 2024-1-1}, expect: {}}]",
                "expect must specify name or holiday",
            ),
            ("tests: [{given: {date: 2024-1-1}, expect: {holiday: maybe}}]", "expected a boolean"),
        ],
    )
    def test_rejects_invalid_files(self, body: str, message: str) -> None:
        with pytest.raises(DefinitionError, match=message.replace("(", r"\(").replace(")", r"\)")):
            parse_region_file("zz", body)

    def test_between_with_one_bound_defaults_the_other(self) -> None:
        # A between span missing a bound keeps the Go port's zero value for it.
        rf = parse_region_file(
            "zz",
            "months: {1: [{name: x, regions: [zz], mday: 1,"
            " year_ranges: {between: {start: 2000}}}]}",
        )
        assert rf.rules[0].year_ranges == (YearRange(YearRangeKind.BETWEEN, (2000, 0)),)

    def test_scalar_test_values(self) -> None:
        rf = parse_region_file(
            "zz", "tests: [{given: {date: 2024-1-1, options: true}, expect: {name: x}}]"
        )
        assert rf.tests[0].options == ("true",)
        rf = parse_region_file(
            "zz", "tests: [{given: {date: [2024-1-1, ~, false]}, expect: {name: x}}]"
        )
        assert rf.tests[0].dates == ("2024-1-1",)

    def test_parse_call(self) -> None:
        assert parse_call(" easter(year) ").name == "easter"
        assert parse_call("f(a, b )").args == ("a", "b")
        assert parse_call("f()").args == ()

    def test_parse_flex_date(self) -> None:
        assert parse_flex_date("2024-2-29") == (2024, 2, 29)
        assert parse_flex_date("2023-2-29") is None
        assert parse_flex_date("24-1-1") is None


class TestEmit:
    def test_definitions_compile_and_round_trip(self) -> None:
        rf = parse_region_file("zz", FULL)
        src = emit_definitions(rf, "v1.2.3")
        assert src.startswith("# Code generated by gen-holidays from definitions/zz.yaml@v1.2.3.")
        ast.parse(src)
        namespace: dict[str, object] = {}
        exec(
            compile(src.replace("registry.register", "_ = registry.register"), "zz.py", "exec"),
            namespace,
        )
        assert list(namespace["RULES"]) == rf.rules  # type: ignore[call-overload]
        assert namespace["REGION_NAMES"] == {"zz": "Zedland"}

    def test_definitions_import_only_what_they_use(self) -> None:
        rf = parse_region_file("zz", "months: {1: [{name: x, regions: [zz], mday: 1}]}")
        src = emit_definitions(rf, "v1")
        assert "from holidays_py._definition import HolidayRule\n" in src
        assert "REGION_NAMES" not in src

    def test_rejects_an_unsafe_country(self) -> None:
        rf = parse_region_file("zz", FULL)
        rf.country = "zz; import os"
        with pytest.raises(DefinitionError, match="invalid country"):
            emit_definitions(rf, "v1")
        with pytest.raises(DefinitionError, match="invalid country"):
            emit_package_init(["Bad"], "v1")

    def test_tests_compile(self) -> None:
        src = emit_tests(parse_region_file("zz", FULL), "v1")
        ast.parse(src)
        assert "def test_000_new_year_s_day(s: str) -> None:" in src
        assert "holidays_py.on(parse_flex(s), regions=('zz',), informal=True, observed=True)" in src
        assert "def test_001_negative" in src
        assert "regions=(), informal=False" not in src
        assert "def test_002_positive" in src
        assert "holidays_py.on(parse_flex(s), regions=())" in src

    def test_a_function_without_arguments(self) -> None:
        rf = parse_region_file("zz", "months: {0: [{name: x, regions: [zz], function: easter()}]}")
        src = emit_definitions(rf, "v1")
        assert "function='easter'," in src
        assert "function_args" not in src

    def test_a_name_without_ascii_words(self) -> None:
        rf = parse_region_file("zz", "tests: [{given: {date: 2024-1-1}, expect: {name: 설날}}]")
        assert "def test_000_unnamed(" in emit_tests(rf, "v1")

    def test_package_init_and_helpers_compile(self) -> None:
        src = emit_package_init(["us", "is"], "v1")
        ast.parse(src)
        assert src.index("'is'") < src.index("'us'")
        ast.parse(emit_test_helpers("v1"))

    def test_validate(self) -> None:
        validate(parse_region_file("zz", FULL))
        rf = parse_region_file(
            "zz",
            "months: {0: [{name: x, regions: [zz], function: zz_a(year), observed: zz_b(date)}]}",
        )
        with pytest.raises(UnportedMethodsError) as exc:
            validate(rf)
        assert exc.value.missing == ["zz_a", "zz_b"]


class TestSourceTag:
    @pytest.mark.parametrize(
        ("raw", "want"),
        [("9.3.0\n", "v9.3.0"), (" v9.3.0 ", "v9.3.0"), ("1.0.0-rc.1+b", "v1.0.0-rc.1+b")],
    )
    def test_normalizes(self, raw: str, want: str) -> None:
        assert normalize_source_tag(raw) == want

    @pytest.mark.parametrize(
        ("raw", "message"), [("  \n", "is blank"), ("9.3.0\nrm -rf", "is not a version")]
    )
    def test_rejects(self, raw: str, message: str) -> None:
        with pytest.raises(DefinitionError, match=message):
            normalize_source_tag(raw)

    def test_load(self, tmp_path: Path) -> None:
        with pytest.raises(DefinitionError, match="read"):
            load_source_tag(tmp_path)
        (tmp_path / "VERSION.txt").write_text("")
        with pytest.raises(DefinitionError, match=r"VERSION\.txt is blank"):
            load_source_tag(tmp_path)
        (tmp_path / "VERSION.txt").write_text("9.3.0\n")
        assert load_source_tag(tmp_path) == "v9.3.0"


class TestGenHolidays:
    @pytest.fixture
    def defs(self, tmp_path: Path) -> Path:
        d = tmp_path / "definitions"
        d.mkdir()
        (d / "VERSION.txt").write_text("9.3.0\n")
        (d / "zz.yaml").write_text(FULL)
        (d / "zy.yaml").write_text("months: {1: [{name: x, regions: [zy], mday: 1}]}\n")
        (d / "index.yaml").write_text("defs: {}\n")
        (d / "empty.yaml").write_text("tests: []\n")
        (d / "README.md").write_text("not yaml")
        (d / "sub.yaml").mkdir()
        return d

    def run(self, defs: Path, *extra: str) -> int:
        out, tests = defs.parent / "out", defs.parent / "tests"
        return gen.main(["--in", str(defs), "--out", str(out), "--tests-out", str(tests), *extra])

    def test_generates_every_file(self, defs: Path, capsys: pytest.CaptureFixture[str]) -> None:
        out, tests = defs.parent / "out", defs.parent / "tests"
        out.mkdir()
        (out / "stale.py").write_text(
            "# Code generated by gen-holidays from definitions/stale.yaml@v1. DO NOT EDIT.\n"
        )
        (out / "handwritten.py").write_text("x = 1\n")
        assert self.run(defs) == 0
        assert sorted(p.name for p in out.iterdir()) == [
            "__init__.py",
            "handwritten.py",
            "zy.py",
            "zz.py",
        ]
        assert sorted(p.name for p in tests.iterdir()) == [
            "__init__.py",
            "_helpers.py",
            "test_zz.py",
        ]
        captured = capsys.readouterr()
        assert "generated 2 regions: zy, zz" in captured.out
        assert "skip empty (no months: block)" in captured.err

    def test_restricts_to_named_regions(self, defs: Path) -> None:
        assert self.run(defs, "--regions", " zy, ,") == 0
        assert sorted(p.name for p in (defs.parent / "out").iterdir()) == ["__init__.py", "zy.py"]

    def test_fails_for_an_unknown_region(
        self, defs: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert self.run(defs, "--regions", "nope") == 1
        assert "region nope" in capsys.readouterr().err

    def test_fails_when_nothing_matches(
        self, defs: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert self.run(defs, "--regions", ",") == 1
        assert "no input YAML files matched" in capsys.readouterr().err

    def test_unported_methods(self, defs: Path, capsys: pytest.CaptureFixture[str]) -> None:
        (defs / "zx.yaml").write_text(
            "months: {0: [{name: x, regions: [zx], function: zz_unported(year)}]}\n"
        )
        assert self.run(defs) == 1
        assert "zx.yaml references unported methods: zz_unported" in capsys.readouterr().err
        assert self.run(defs, "--allow-unported") == 0
        assert "  - zx: missing zz_unported" in capsys.readouterr().out
