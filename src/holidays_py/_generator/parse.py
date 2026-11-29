"""Parsing one holidays/definitions YAML file.

The same parser backs gen-holidays (which compiles the upstream files into
Python source) and load_custom (which registers a user's file at runtime), so
both accept exactly the same syntax. It is strict in the same ways the Go
port's decoder is: unknown keys, duplicate keys and wrongly typed values are
errors rather than being silently ignored.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import yaml

from holidays_py._definition import (
    FORMAL,
    INFORMAL,
    HolidayRule,
    HolidayType,
    YearRange,
    YearRangeKind,
)
from holidays_py._errors import HolidaysError


class DefinitionError(HolidaysError):
    """DefinitionError reports a definitions file that cannot be parsed or is invalid."""


@dataclass(frozen=True, slots=True)
class MethodSpec:
    """MethodSpec is a custom method's declared signature.

    The Ruby body is kept for diagnostics only; it is never interpreted. Every
    referenced method must have a Python implementation registered instead.
    """

    name: str
    arguments: tuple[str, ...]
    ruby: str


@dataclass(frozen=True, slots=True)
class ExpectedSpec:
    """ExpectedSpec is a test's expect: block. holiday is None when only name was given."""

    name: str
    holiday: bool | None


@dataclass(frozen=True, slots=True)
class TestSpec:
    """TestSpec is one entry of a file's tests: block."""

    __test__ = False  # not a pytest test class

    dates: tuple[str, ...]
    regions: tuple[str, ...]
    options: tuple[str, ...]
    expected: ExpectedSpec


@dataclass(slots=True)
class RegionFile:
    """RegionFile is the parsed form of one definitions YAML file."""

    country: str
    rules: list[HolidayRule] = field(default_factory=list)
    methods: dict[str, MethodSpec] = field(default_factory=dict)
    tests: list[TestSpec] = field(default_factory=list)
    region_names: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class MethodCall:
    """MethodCall is a parsed function: or observed: expression."""

    name: str
    args: tuple[str, ...]


# ---- YAML loading ------------------------------------------------------------


class _Loader(yaml.SafeLoader):
    """_Loader resolves plain scalars by the YAML 1.2 core schema.

    PyYAML implements YAML 1.1, where no, yes, on and off are booleans and
    2017-2-28 is a date. The definitions are written for 1.2 (Norway's region
    code is no, test dates are plain strings), so only true/false are
    booleans, only decimal, 0o and 0x numbers are integers, and nothing is a
    timestamp.
    """

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        seen: set[Any] = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise yaml.constructor.ConstructorError(
                    None, None, f"mapping key {key!r} already defined", key_node.start_mark
                )
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


_Loader.yaml_implicit_resolvers = {}
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF")
)
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:int",
    re.compile(r"^(?:[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$"),
    list("-+0123456789"),
)
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(
        r"^(?:[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?"
        r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$"
    ),
    list("-+.0123456789"),
)
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:null", re.compile(r"^(?:~|null|Null|NULL|)$"), ["~", "n", "N", ""]
)


def _construct_int(loader: yaml.SafeLoader, node: yaml.Node) -> int:
    value = str(loader.construct_scalar(node))  # type: ignore[arg-type]
    if value.startswith("0x"):
        return int(value[2:], 16)
    if value.startswith("0o"):
        return int(value[2:], 8)
    return int(value, 10)


_Loader.add_constructor("tag:yaml.org,2002:int", _construct_int)


def load_yaml(data: str | bytes) -> Any:
    """load_yaml parses one YAML document with the definitions' scalar rules."""
    return yaml.load(data, Loader=_Loader)  # _Loader is a SafeLoader


# ---- typed accessors ---------------------------------------------------------


def _mapping(value: Any, where: str, allowed: frozenset[str]) -> Mapping[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise DefinitionError(f"{where}: expected a mapping, got {type(value).__name__}")
    unknown = sorted(str(k) for k in value if k not in allowed)
    if unknown:
        raise DefinitionError(f"{where}: unknown field(s) {', '.join(unknown)}")
    return value


def _str(value: Any, where: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise DefinitionError(f"{where}: expected a string, got {value!r}")
    return value


def _int(value: Any, where: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise DefinitionError(f"{where}: expected an integer, got {value!r}")
    return value


def _str_list(value: Any, where: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise DefinitionError(f"{where}: expected a list, got {value!r}")
    return [_str(v, where) for v in value]


def _str_or_list(value: Any, where: str) -> list[str]:
    """_str_or_list accepts a scalar or a list of scalars, as test dates and options do."""
    if value is None:
        return []
    if isinstance(value, list):
        out = []
        for v in value:
            if isinstance(v, dict | list):
                raise DefinitionError(f"{where}: list contains non-scalar")
            out.append(_scalar_text(v))
        return out
    if isinstance(value, dict):
        raise DefinitionError(f"{where}: expected a string or list, got a mapping")
    text = _scalar_text(value)
    return [text] if text else []


def _scalar_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


# ---- parsing -----------------------------------------------------------------

_ROOT_FIELDS = frozenset({"months", "methods", "tests", "region_names"})
_RULE_FIELDS = frozenset(
    {
        "name",
        "regions",
        "excluded_regions",
        "mday",
        "wday",
        "week",
        "function",
        "function_modifier",
        "observed",
        "type",
        "year_ranges",
    }
)
_YEAR_RANGE_FIELDS = frozenset({"until", "from", "limited", "between"})
_BETWEEN_FIELDS = frozenset({"start", "end"})
_METHOD_FIELDS = frozenset({"arguments", "ruby"})
_TEST_FIELDS = frozenset({"given", "expect"})
_GIVEN_FIELDS = frozenset({"date", "regions", "options"})
# holyday is a typo some upstream files use for holiday; it is treated as an alias.
_EXPECT_FIELDS = frozenset({"name", "holiday", "holyday"})


def parse_region_file(country: str, data: str | bytes) -> RegionFile:
    """parse_region_file parses one definitions YAML file.

    Rules come out ordered by month, then by their order within the month.
    A test whose dates are all unparseable is dropped with a warning on
    stderr, as upstream has a few such entries.
    """
    try:
        raw = load_yaml(data)
    except yaml.YAMLError as err:
        raise DefinitionError(f"parse {country}.yaml: {err}") from err
    root = _mapping(raw, f"{country}.yaml", _ROOT_FIELDS)
    rf = RegionFile(country=country)

    names = root.get("region_names")
    if names is not None:
        for code, name in _mapping(names, f"{country}.yaml region_names", frozenset(names)).items():
            rf.region_names[_str(code, f"{country}.yaml region_names key")] = _str(
                name, f"{country}.yaml region_names {code}"
            )

    months = root.get("months")
    if months is not None:
        if not isinstance(months, dict):
            raise DefinitionError(f"{country}.yaml months: expected a mapping")
        for month in months:
            if _int(month, f"{country}.yaml months key") is None:
                raise DefinitionError(f"{country}.yaml months: null month key")
        for month in sorted(months):
            entries = months[month] or []
            if not isinstance(entries, list):
                raise DefinitionError(f"{country}.yaml month {month}: expected a list")
            for i, entry in enumerate(entries):
                where = f"{country}.yaml month {month} entry {i}"
                rf.rules.append(_convert_rule(month, entry, where))

    methods = root.get("methods")
    if methods is not None:
        for name, spec in _mapping(methods, f"{country}.yaml methods", frozenset(methods)).items():
            where = f"{country}.yaml method {name}"
            m = _mapping(spec, where, _METHOD_FIELDS)
            rf.methods[name] = MethodSpec(
                name=name,
                arguments=_split_args(_str(m.get("arguments"), where)),
                ruby=_str(m.get("ruby"), where),
            )

    tests = root.get("tests")
    if tests is not None:
        if not isinstance(tests, list):
            raise DefinitionError(f"{country}.yaml tests: expected a list")
        for i, entry in enumerate(tests):
            spec = _convert_test(country, i, entry)
            if spec is not None:
                rf.tests.append(spec)
    return rf


def _convert_rule(month: int, entry: Any, where: str) -> HolidayRule:
    r = _mapping(entry, where, _RULE_FIELDS)
    name = _str(r.get("name"), where + " name")
    if not name:
        raise DefinitionError(f"{where}: missing name")
    regions = _str_list(r.get("regions"), where + " regions")
    if not regions:
        raise DefinitionError(f"{where}: missing regions")
    excluded = _str_list(r.get("excluded_regions"), where + " excluded_regions")
    for ex in excluded:
        code = _norm_region(ex)
        if not any(code.startswith(_norm_region(reg) + "_") for reg in regions):
            raise DefinitionError(
                f"{where}: excluded region {ex!r} is not a strict descendant of any of "
                f"regions {regions}"
            )

    kind = _str(r.get("type"), where + " type").lower()
    holiday_type: HolidayType
    if kind in ("", "formal"):
        holiday_type = FORMAL
    elif kind == "informal":
        holiday_type = INFORMAL
    else:
        raise DefinitionError(f"{where}: unknown type {r.get('type')!r}")

    function = ""
    function_args: tuple[str, ...] = ()
    if expr := _str(r.get("function"), where + " function"):
        try:
            call = parse_call(expr)
        except DefinitionError as err:
            raise DefinitionError(f"{where}: function {expr!r}: {err}") from err
        function, function_args = call.name, call.args
    observed = ""
    if expr := _str(r.get("observed"), where + " observed"):
        try:
            observed = parse_call(expr).name
        except DefinitionError as err:
            raise DefinitionError(f"{where}: observed {expr!r}: {err}") from err

    year_ranges: tuple[YearRange, ...] = ()
    if "year_ranges" in r and r["year_ranges"] is not None:
        year_ranges = (_convert_year_range(r["year_ranges"], where + " year_ranges"),)

    wday = _int(r.get("wday"), where + " wday")
    return HolidayRule(
        name=name,
        regions=tuple(regions),
        month=month,
        excluded_regions=tuple(excluded),
        mday=_int(r.get("mday"), where + " mday") or 0,
        wday=-1 if wday is None else wday,
        week=_int(r.get("week"), where + " week") or 0,
        function=function,
        function_args=function_args,
        function_modifier=_int(r.get("function_modifier"), where + " function_modifier") or 0,
        observed=observed,
        type=holiday_type,
        year_ranges=year_ranges,
    )


def _convert_year_range(value: Any, where: str) -> YearRange:
    yr = _mapping(value, where, _YEAR_RANGE_FIELDS)
    present = [k for k in ("until", "from", "limited", "between") if yr.get(k) is not None]
    if len(present) != 1:
        raise DefinitionError(
            f"{where}: year_ranges must have exactly one of until/from/limited/between, "
            f"got {len(present)}"
        )
    key = present[0]
    if key == "limited":
        if not isinstance(yr[key], list):
            raise DefinitionError(f"{where} limited: expected a list")
        years = tuple(_required_int(y, where + " limited") for y in yr[key])
        return YearRange(YearRangeKind.LIMITED, years)
    if key == "between":
        span = _mapping(yr[key], where + " between", _BETWEEN_FIELDS)
        start = _int(span.get("start"), where + " between start") or 0
        end = _int(span.get("end"), where + " between end") or 0
        return YearRange(YearRangeKind.BETWEEN, (start, end))
    kind = YearRangeKind.UNTIL if key == "until" else YearRangeKind.FROM
    return YearRange(kind, (_required_int(yr[key], f"{where} {key}"),))


def _required_int(value: Any, where: str) -> int:
    out = _int(value, where)
    if out is None:
        raise DefinitionError(f"{where}: expected an integer, got null")
    return out


def _convert_test(country: str, idx: int, entry: Any) -> TestSpec | None:
    where = f"{country}.yaml test {idx}"
    t = _mapping(entry, where, _TEST_FIELDS)
    given = _mapping(t.get("given"), where + " given", _GIVEN_FIELDS)
    expect = _mapping(t.get("expect"), where + " expect", _EXPECT_FIELDS)

    dates = _str_or_list(given.get("date"), where + " given.date")
    if not dates:
        raise DefinitionError(f"{where}: given.date: missing date")
    valid = [d for d in dates if parse_flex_date(d) is not None]
    skipped = [d for d in dates if parse_flex_date(d) is None]
    if skipped:
        print(f"  warn: {where}: skipping unparseable dates {skipped}", file=sys.stderr)
    if not valid:
        return None

    holiday = expect.get("holiday", expect.get("holyday"))
    if holiday is not None and not isinstance(holiday, bool):
        raise DefinitionError(f"{where}: expect.holiday: expected a boolean, got {holiday!r}")
    name = _str(expect.get("name"), where + " expect.name")
    if not name and holiday is None:
        raise DefinitionError(f"{where}: expect must specify name or holiday")
    return TestSpec(
        dates=tuple(valid),
        regions=tuple(_str_list(given.get("regions"), where + " given.regions")),
        options=tuple(_str_or_list(given.get("options"), where + " given.options")),
        expected=ExpectedSpec(name=name, holiday=holiday),
    )


_FLEX_DATE = re.compile(r"^([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})$")


def parse_flex_date(text: str) -> tuple[int, int, int] | None:
    """parse_flex_date parses YYYY-M-D (one- or two-digit month and day).

    It returns (year, month, day), or None if text is not such a date or is
    not a real calendar day.
    """
    m = _FLEX_DATE.match(text)
    if m is None:
        return None
    y, mo, d = (int(g) for g in m.groups())
    try:
        dt.date(y, mo, d)
    except ValueError:
        return None
    return y, mo, d


def _split_args(text: str) -> tuple[str, ...]:
    if not text.strip():
        return ()
    return tuple(p.strip() for p in text.split(","))


def _norm_region(code: str) -> str:
    return code.strip().lower()


_CALL = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\(([^)]*)\)$")


def parse_call(expr: str) -> MethodCall:
    """parse_call splits "name(arg1, arg2)" into its name and arguments."""
    m = _CALL.match(expr.strip())
    if m is None:
        raise DefinitionError(f"invalid call expression {expr!r}")
    args = tuple(a.strip() for a in m.group(2).split(",")) if m.group(2).strip() else ()
    return MethodCall(m.group(1), args)
