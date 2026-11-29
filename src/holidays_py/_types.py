"""The public value types."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Holiday:
    """Holiday is one resolved holiday occurrence.

    date is the calendar date it falls on (or is observed on, when the lookup
    asked for observed dates). regions are the regions of the definition
    that produced it. informal reports whether it is an informal observance
    (for example Valentine's Day) rather than a statutory holiday; it can only
    be true when the lookup asked for informal holidays, since otherwise they
    are filtered out.
    """

    date: dt.date
    name: str
    regions: tuple[str, ...]
    informal: bool = False
