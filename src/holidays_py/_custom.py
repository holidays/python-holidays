"""Loading custom definitions files at runtime, and registering their methods."""

from __future__ import annotations

import dataclasses
import datetime as dt
import os
from collections.abc import Callable

from holidays_py import _cache
from holidays_py._engine import registry
from holidays_py._engine.registry import MethodArgs
from holidays_py._errors import HolidaysError
from holidays_py._generator.parse import DefinitionError, RegionFile, parse_region_file

_CUSTOM_PREFIX = "custom:"


def register_method(name: str, fn: Callable[[MethodArgs], dt.date | None]) -> None:
    """register_method makes fn callable from custom YAML as name(...).

    A function: rule's method returns the holiday's date for args.year, or
    None when the holiday does not occur that year. Only the month and day of
    the returned date are kept: the rule's function_modifier days are added
    first, then the year is forced to the year being resolved.

    An observed: rule's method runs only when observed=True was requested,
    and the date it returns replaces the holiday's date.

    fn receives only a MethodArgs. Arguments written in the YAML call, as in
    my_method(year), must be syntactically valid but are not passed to fn.

    Register every method a file uses before calling load_custom on it. It
    raises ValueError if name is already registered, including any built-in
    method name, and a registered method cannot be removed.
    """
    registry.register_method(name, fn)


def load_custom(*paths: str | os.PathLike[str]) -> None:
    """load_custom registers the rules in one or more definitions YAML files.

    The files use the same syntax as holidays/definitions. Query their rules
    by the codes in each rule's regions list, which are lowercased and
    trimmed like requested regions are.

    Each file is keyed by its base name without the extension. Loading a path
    again replaces its earlier load, and so does loading a different path
    with the same base name (/a/holidays.yaml and /b/holidays.yaml, or
    holidays.yaml and holidays.yml). Files with different base names add
    rules without overwriting one another.

    The YAML's methods: block is parsed but its Ruby source is ignored: every
    function: or observed: reference must name a method already registered
    with register_method, or load_custom raises.

    It is all-or-nothing: if any file cannot be read, parsed or validated it
    raises HolidaysError and registers none of them. It also raises when
    called with no paths. On success it clears the cache, since the rule set
    changed.
    """
    if not paths:
        raise HolidaysError("load_custom: at least one path required")
    loaded = [_parse_and_validate(os.fspath(p)) for p in paths]
    for key, rf in loaded:
        registry.register_country(_CUSTOM_PREFIX + key, rf.rules)
    _cache.reset()


def unload_custom(*paths: str | os.PathLike[str]) -> None:
    """unload_custom removes rules registered by load_custom from the given paths.

    Only the base name matters, and a path that was never loaded is ignored.
    Methods registered with register_method stay registered. It clears the
    cache.
    """
    for p in paths:
        registry.unregister_country(_CUSTOM_PREFIX + _base_name(os.fspath(p)))
    _cache.reset()


def _base_name(path: str) -> str:
    # The file name minus everything from its last dot, so ".yaml" has no
    # base name at all rather than being treated as a dotfile.
    name = os.path.basename(path)
    dot = name.rfind(".")
    return name[:dot] if dot >= 0 else name


def _parse_and_validate(path: str) -> tuple[str, RegionFile]:
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as err:
        raise HolidaysError(f"load_custom: read {path}: {err}") from err
    key = _base_name(path)
    if not key:
        raise HolidaysError(f"load_custom: {path}: cannot derive registry key from filename")
    try:
        rf = parse_region_file(key, data)
    except DefinitionError as err:
        raise HolidaysError(f"load_custom: {path}: {err}") from err
    _normalize_region_codes(rf)
    for r in rf.rules:
        if r.function and not registry.is_method_registered(r.function):
            raise HolidaysError(
                f"load_custom: {path}: rule {r.name!r} references unregistered method "
                f"{r.function!r}; call holidays_py.register_method first"
            )
        if r.observed and not registry.is_method_registered(r.observed):
            raise HolidaysError(
                f"load_custom: {path}: rule {r.name!r} references unregistered observed method "
                f"{r.observed!r}"
            )
    return key, rf


def _normalize_region_codes(rf: RegionFile) -> None:
    """_normalize_region_codes lowercases and trims every region code in a custom file.

    Requested regions are normalized the same way, so without this a rule
    written with MyTeam or a padded code would be unreachable by any query.
    The upstream definitions are already lowercase.
    """

    def norm(codes: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(c.strip().lower() for c in codes)

    rf.rules = [
        dataclasses.replace(r, regions=norm(r.regions), excluded_regions=norm(r.excluded_regions))
        for r in rf.rules
    ]
    rf.region_names = {code.strip().lower(): name for code, name in rf.region_names.items()}
