"""The upstream version a generated file came from."""

from __future__ import annotations

import re
from pathlib import Path

from holidays_py._generator.parse import DefinitionError

VERSION_FILE = "VERSION.txt"

# A tag is written unquoted into generated header comments, so a newline or
# other stray text in VERSION.txt must not get through.
_TAG_FORMAT = re.compile(r"^v[0-9A-Za-z][0-9A-Za-z.+-]*$")


def load_source_tag(in_dir: Path) -> str:
    """load_source_tag reads in_dir/VERSION.txt and returns it as a tag such as v9.3.0.

    A missing, unreadable, blank or malformed VERSION.txt raises, so
    generation fails loudly instead of stamping an empty or stale tag.
    """
    path = in_dir / VERSION_FILE
    try:
        raw = path.read_text()
    except OSError as err:
        raise DefinitionError(f"read {path}: {err}") from err
    try:
        return normalize_source_tag(raw)
    except DefinitionError as err:
        raise DefinitionError(f"{path}: {err}") from err


def normalize_source_tag(raw: str) -> str:
    """normalize_source_tag trims raw VERSION.txt contents and prefixes v when absent."""
    tag = raw.strip()
    if not tag:
        raise DefinitionError(f"{VERSION_FILE} is blank")
    if not tag.startswith("v"):
        tag = "v" + tag
    if not _TAG_FORMAT.match(tag):
        raise DefinitionError(f"{VERSION_FILE} is not a version: {tag!r}")
    return tag
