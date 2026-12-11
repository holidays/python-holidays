"""Converts go-holidays' internal/calc/lunar_data.go into src/holidays_py/_calc/lunar_data.py.

The lunar tables are data, not logic, and must match the Go port (and through
it the Ruby gem) row for row, so they are converted mechanically rather than
retyped. Usage: python scripts/port_lunar_tables.py path/to/lunar_data.go
"""

import re
import sys
from pathlib import Path

TABLES = {
    "vietnameseLunarYearInfo": "VIETNAMESE_LUNAR_YEAR_INFO",
    "koreanLunarYearInfo": "KOREAN_LUNAR_YEAR_INFO",
    "chineseLunarYearInfo": "CHINESE_LUNAR_YEAR_INFO",
}


def main() -> None:
    src = Path(sys.argv[1]).read_text()
    out = [
        '"""Lunar-to-solar lookup tables.',
        "",
        "Each row is (days_in_year, month1_type, ..., month12_type), where a month",
        "type indexes LUNAR_DAYS_FOR_MONTH_TYPE. Row 0 is lunar year 1900 and the",
        "last row is 2100. The tables match the Ruby holidays gem and go-holidays",
        "row for row; the gem's script/generate_lunar_table.py documents how they",
        "are computed. Converted from go-holidays by scripts/port_lunar_tables.py.",
        '"""',
        "",
    ]
    for go_name, py_name in TABLES.items():
        body = re.search(go_name + r" = \[\]\[\]int\{\n(.*?)\n\}", src, re.S)
        if body is None:
            raise SystemExit(f"table {go_name} not found")
        rows = re.findall(r"\{([0-9, ]+)\}", body.group(1))
        out.append(f"{py_name}: tuple[tuple[int, ...], ...] = (")
        out.extend(f"    ({row}),".replace("{", "(") for row in rows)
        out.append(")")
        out.append("")
    out += [
        "# LUNAR_DAYS_FOR_MONTH_TYPE maps a month type to (total, normal, leap) day",
        "# counts. Types 3 to 6 are intercalary (leap) months.",
        "LUNAR_DAYS_FOR_MONTH_TYPE: dict[int, tuple[int, int, int]] = {",
        "    1: (29, 29, 0),",
        "    2: (30, 30, 0),",
        "    3: (58, 29, 29),",
        "    4: (59, 30, 29),",
        "    5: (59, 29, 30),",
        "    6: (60, 30, 30),",
        "}",
    ]
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
