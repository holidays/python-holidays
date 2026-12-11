"""holidays-py is a small command-line wrapper around the library.

    holidays-py on DATE        [--regions r1,r2] [--informal] [--observed] [--custom f1,f2]
    holidays-py between A B    [--regions r1,r2] [--informal] [--observed] [--custom f1,f2]
    holidays-py year YYYY      [--regions r1,r2] [--informal] [--observed] [--custom f1,f2]
    holidays-py next N FROM    [--regions r1,r2] [--informal] [--observed] [--custom f1,f2]
    holidays-py workweek DATE  [--regions r1,r2] [--informal] [--observed] [--custom f1,f2]
    holidays-py regions

Dates are YYYY-M-D (one- or two-digit month and day). Flags may appear
before or after the positional arguments. Holidays print one per line as
date, name and regions, separated by tabs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from collections.abc import Sequence
from typing import NamedTuple

import holidays_py
from holidays_py._generator.parse import parse_flex_date


def main(argv: Sequence[str] | None = None) -> int:
    """main runs the CLI and returns its exit status."""
    parser = _parser()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        return int(args.run(args) or 0)
    except (holidays_py.HolidaysError, ValueError) as err:
        print(f"holidays-py: {err}", file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="holidays-py",
        description="Look up statutory and other holidays.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Dates are YYYY-M-D. Region codes are comma-separated; none means all regions.",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--regions", default="", help="comma-separated region codes (empty == all)")
    common.add_argument("--informal", action="store_true", help="include informal holidays")
    common.add_argument("--observed", action="store_true", help="use observed dates")
    common.add_argument(
        "--custom", default="", help="comma-separated custom definition files to load first"
    )

    p = sub.add_parser("on", parents=[common], help="holidays on one date")
    p.add_argument("date", type=_date)
    p.set_defaults(run=_on)

    p = sub.add_parser("between", parents=[common], help="holidays from one date to another")
    p.add_argument("start", type=_date)
    p.add_argument("end", type=_date)
    p.set_defaults(run=_between)

    p = sub.add_parser("year", parents=[common], help="holidays in a calendar year")
    p.add_argument("year", type=int)
    p.set_defaults(run=_year)

    p = sub.add_parser("next", parents=[common], help="the next N holidays on or after a date")
    p.add_argument("count", type=int)
    p.add_argument("start", type=_date)
    p.set_defaults(run=_next)

    p = sub.add_parser(
        "workweek", parents=[common], help="whether a holiday falls in a date's Mon-Fri week"
    )
    p.add_argument("date", type=_date)
    p.set_defaults(run=_workweek)

    p = sub.add_parser("regions", help="every available region code")
    p.set_defaults(run=_regions)
    return parser


def _date(text: str) -> dt.date:
    parsed = parse_flex_date(text)
    if parsed is None:
        raise argparse.ArgumentTypeError(f"invalid date {text!r} (want YYYY-M-D)")
    return dt.date(*parsed)


def _split(text: str) -> list[str]:
    return [p.strip() for p in text.split(",") if p.strip()]


class _Query(NamedTuple):
    regions: list[str]
    informal: bool
    observed: bool


def _query(args: argparse.Namespace) -> _Query:
    """_query loads any --custom files and returns the lookup options from args."""
    if paths := _split(args.custom):
        holidays_py.load_custom(*paths)
    return _Query(_split(args.regions), args.informal, args.observed)


def _print(hs: list[holidays_py.Holiday]) -> None:
    for h in sorted(hs, key=lambda h: (h.date, h.name)):
        print(f"{h.date.isoformat()}\t{h.name}\t{','.join(h.regions)}")


def _on(args: argparse.Namespace) -> None:
    q = _query(args)
    _print(holidays_py.on(args.date, q.regions, informal=q.informal, observed=q.observed))


def _between(args: argparse.Namespace) -> None:
    q = _query(args)
    _print(
        holidays_py.between(
            args.start, args.end, q.regions, informal=q.informal, observed=q.observed
        )
    )


def _year(args: argparse.Namespace) -> None:
    q = _query(args)
    _print(
        holidays_py.year_holidays(args.year, q.regions, informal=q.informal, observed=q.observed)
    )


def _next(args: argparse.Namespace) -> None:
    q = _query(args)
    _print(
        holidays_py.next_holidays(
            args.start, args.count, q.regions, informal=q.informal, observed=q.observed
        )
    )


def _workweek(args: argparse.Namespace) -> None:
    q = _query(args)
    found = holidays_py.any_holidays_during_work_week(
        args.date, q.regions, informal=q.informal, observed=q.observed
    )
    print("true" if found else "false")


def _regions(args: argparse.Namespace) -> None:
    for r in holidays_py.available_regions():
        print(r)
