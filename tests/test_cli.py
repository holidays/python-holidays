"""Tests for the holidays-py command line (go-holidays' cmd/holidays tests)."""

from __future__ import annotations

import runpy
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from holidays_py._cli import main

WriteYaml = Callable[[str, str], Path]


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_on(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(capsys, "on", "2024-7-4", "--regions", "us") == (
        0,
        "2024-07-04\tIndependence Day\tus\n",
        "",
    )


def test_flags_before_positionals(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "on", "--regions", "ca_bc", "--observed", "2007-07-02")
    assert (code, out) == (0, "2007-07-02\tCanada Day\tca\n")


def test_between(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "between", "2008-7-1", "2008-7-31", "--regions", "ca,us")
    assert (code, out) == (0, "2008-07-01\tCanada Day\tca\n2008-07-04\tIndependence Day\tus\n")


def test_year(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "year", "2024", "--regions", "us")
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == "2024-01-01\tNew Year's Day\tus"
    assert "2024-07-04\tIndependence Day\tus" in lines
    assert lines[-1] == "2024-12-25\tChristmas Day\tus"


def test_next(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "next", "2", "2016-2-23", "--regions", "us", "--informal")
    assert (code, out) == (0, "2016-03-17\tSt. Patrick's Day\tus,ca\n2016-03-25\tGood Friday\tus\n")


def test_next_rejects_a_bad_count(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(capsys, "next", "-3", "2016-2-23")
    assert code == 1
    assert "count must be a positive integer" in err


def test_workweek(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(capsys, "workweek", "2024-11-25", "--regions", "us")[:2] == (0, "true\n")
    assert run(capsys, "workweek", "2024-3-12", "--regions", "us")[:2] == (0, "false\n")


def test_regions(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "regions")
    assert code == 0
    assert "us_ca" in out.splitlines()


def test_custom(capsys: pytest.CaptureFixture[str], write_yaml: WriteYaml) -> None:
    path = write_yaml(
        "cli_custom.yaml",
        "months: {6: [{name: Company Founding, regions: [my_custom_region], mday: 1}]}\n",
    )
    code, out, _ = run(
        capsys, "on", "2013-06-01", "--regions", "my_custom_region", "--custom", f"{path},"
    )
    assert (code, out) == (0, "2013-06-01\tCompany Founding\tmy_custom_region\n")


def test_custom_errors(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code, _, err = run(capsys, "on", "2013-06-01", "--custom", str(tmp_path / "missing.yaml"))
    assert code == 1
    assert "holidays-py: load_custom: read" in err


@pytest.mark.parametrize(
    "argv",
    [[], ["bogus"], ["on"], ["on", "2024-13-1"], ["year", "twenty"], ["regions", "extra"]],
)
def test_usage_errors(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(argv)
    assert exc.value.code == 2
    assert "usage:" in capsys.readouterr().err


def test_python_dash_m(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["holidays-py", "on", "2024-12-25", "--regions", "us"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("holidays_py", run_name="__main__")
    assert exc.value.code == 0
    assert capsys.readouterr().out == "2024-12-25\tChristmas Day\tus\n"


def test_main_reads_sys_argv(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["holidays-py", "regions"])
    assert main() == 0
    capsys.readouterr()
