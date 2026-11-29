"""Shared fixtures for the hand-written tests."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

import holidays_py


@pytest.fixture(autouse=True)
def _fresh_cache() -> Iterator[None]:
    """Every test starts and ends with an empty cache_between cache."""
    holidays_py.reset_cache()
    yield
    holidays_py.reset_cache()


@pytest.fixture
def write_yaml(tmp_path: Path) -> Iterator[Callable[[str, str], Path]]:
    """write_yaml(name, body) writes a custom definitions file and unloads it afterwards."""
    written: list[Path] = []

    def write(name: str, body: str) -> Path:
        path = tmp_path / name
        path.write_text(body)
        written.append(path)
        return path

    yield write
    holidays_py.unload_custom(*written)
