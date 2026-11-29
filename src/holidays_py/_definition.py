"""The in-memory form of one upstream holiday definition."""

from __future__ import annotations

import enum
from dataclasses import dataclass


class HolidayType(enum.IntEnum):
    """HolidayType distinguishes a formal, statutory holiday from an informal observance."""

    FORMAL = 0
    INFORMAL = 1


FORMAL = HolidayType.FORMAL
INFORMAL = HolidayType.INFORMAL


class YearRangeKind(enum.IntEnum):
    """YearRangeKind identifies which shape of year restriction a YearRange applies."""

    ANY = 0
    UNTIL = 1
    FROM = 2
    LIMITED = 3
    BETWEEN = 4


@dataclass(frozen=True, slots=True)
class YearRange:
    """YearRange restricts a HolidayRule to a subset of years.

    The meaning of years depends on kind: one bound year for UNTIL and FROM,
    every allowed year for LIMITED, and an inclusive [start, end] for BETWEEN.
    """

    kind: YearRangeKind
    years: tuple[int, ...]

    def matches(self, year: int) -> bool:
        """matches reports whether year satisfies this range's kind and years."""
        match self.kind:
            case YearRangeKind.UNTIL:
                return len(self.years) == 1 and year <= self.years[0]
            case YearRangeKind.FROM:
                return len(self.years) == 1 and year >= self.years[0]
            case YearRangeKind.LIMITED:
                return year in self.years
            case YearRangeKind.BETWEEN:
                return len(self.years) == 2 and self.years[0] <= year <= self.years[1]
            case _:
                return True


@dataclass(frozen=True, slots=True)
class HolidayRule:
    """HolidayRule is one upstream holiday definition.

    It carries the holiday's name, the regions it applies to (minus any
    excluded subregions), how its date is computed (a fixed month/day, an nth
    weekday, or a named function), and any observed-date or year-range
    restrictions. A requested region equal to, or a descendant of, one of
    excluded_regions does not qualify for the rule.

    wday is -1 when the YAML gave none. week, mday, function and observed are
    0 or "" when absent.
    """

    name: str
    regions: tuple[str, ...]
    month: int
    excluded_regions: tuple[str, ...] = ()
    mday: int = 0
    wday: int = -1
    week: int = 0
    function: str = ""
    function_args: tuple[str, ...] = ()
    function_modifier: int = 0
    observed: str = ""
    type: HolidayType = FORMAL
    year_ranges: tuple[YearRange, ...] = ()

    @property
    def has_wday(self) -> bool:
        """has_wday reports whether the rule is computed from an nth-weekday-of-month rule."""
        return self.week != 0

    @property
    def has_mday(self) -> bool:
        """has_mday reports whether the rule is computed from a fixed month/day."""
        return self.mday != 0

    @property
    def has_function(self) -> bool:
        """has_function reports whether the rule's date is computed by a named function."""
        return self.function != ""

    @property
    def has_observed(self) -> bool:
        """has_observed reports whether the rule has an observed-date adjustment function."""
        return self.observed != ""

    def applies_in(self, year: int) -> bool:
        """applies_in reports whether the rule applies in year, honoring year_ranges.

        An empty year_ranges means the rule applies in every year.
        """
        if not self.year_ranges:
            return True
        return any(yr.matches(year) for yr in self.year_ranges)
