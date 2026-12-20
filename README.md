# python-holidays

> **Not ready for use.** holidays-py is under development. Its 0.x versions
> are published for testing only, and its API may change without notice.
> Please don't depend on it yet.

A Python library for working with statutory and other holidays.

All holiday definitions are maintained in the
[holidays/definitions](https://github.com/holidays/definitions) repository
(vendored here as a submodule and compiled into the package). By default this
library returns statutory (formally government-defined) holidays. Culturally
recognized but non-statutory holidays (such as Valentine's Day) are available
via `informal=True`. See the
[definitions syntax guide](https://github.com/holidays/definitions/blob/master/doc/SYNTAX.md#formalinformal)
for details on how holidays are classified.

This is the Python port of the Ruby [holidays](https://github.com/holidays/holidays)
gem and of [go-holidays](https://github.com/holidays/go-holidays). All three
return the same results for the same definitions, which
[holidays/parity](https://github.com/holidays/parity) checks call by call.

It is not related to the [`holidays`](https://pypi.org/project/holidays/)
package on PyPI, and the two can be installed side by side.

## Installation

```bash
pip install holidays-py
```

The distribution is `holidays-py` and the import name is `holidays_py`.

## Tested versions

This package requires **Python 3.11+**, the floor declared by
`requires-python` in `pyproject.toml`.

CI runs the full test suite against every Python release that is not past its
end of life:

  * 3.14
  * 3.13
  * 3.12
  * 3.11

That list lives in the `test` job in `.github/workflows/ci.yml` and moves
forward as new Python minors are released and old ones reach end of life,
with the floor in `pyproject.toml` moving up in step.

## Semver

This package follows [semantic versioning](http://semver.org/). The guarantee
covers the names exported by `holidays_py` (listed in its `__all__`): their
functions, types, and fields. Modules whose names start with an underscore are
internal.

Please note that we consider definition changes to be "minor" bumps, meaning
they are backwards compatible with your code but might give different holiday
results.

## Dates and time zones

Every function takes `datetime.date` values. A `datetime.datetime` is also
accepted, and its own calendar day is used as is (no conversion to UTC or any
other zone). Results are always `datetime.date`.

## Usage

Every example below assumes these imports, shown once here and omitted from
the rest for brevity:

```python
import datetime as dt

import holidays_py
```

You can also import names directly, for example
`from holidays_py import Holiday, between`.

This library offers multiple ways to check for holidays for a variety of
scenarios. Each lookup returns a list of `holidays_py.Holiday`, sorted by date
and then name. A `Holiday` has a `date`, a `name`, the `regions` of the
definition it came from, and an `informal` flag.

#### Checking a specific date

Get all holidays on April 25, 2008 in Australia:

```python
hs = holidays_py.on(dt.date(2008, 4, 25), "au")
# hs[0].name == "ANZAC Day"
```

You can check multiple regions in a single call:

```python
hs = holidays_py.on(dt.date(2008, 1, 1), ["us", "fr"])
# hs contains "Jour de l'an" (regions: ("fr",)) and "New Year's Day" (regions: ("us",))
```

You can leave the regions out to get holidays for any registered region:

```python
hs = holidays_py.on(dt.date(2007, 4, 25))
# hs contains "ANZAC Day" (au), "Festa della Liberazione" (it), ...
```

Region codes are case-insensitive and surrounding whitespace is ignored, so
`"US"`, `" us "` and `"us"` are the same. A single code can be passed as a
string; several as any iterable of strings.

#### Wildcard regions

A region code ending in an underscore (e.g. `au_`, `ca_`) is a *wildcard*. It
matches the parent country region and all of its sub-regions in a single call:

```python
hs = holidays_py.on(dt.date(2017, 3, 13), "au_")
# hs contains "Canberra Day" (au_act), "Eight Hours Day" (au_tas),
# "Labour Day" (au_vic), "March Public Holiday" (au_sa)
```

The same date queried with the plain `au` region returns nothing, because none
of those holidays are observed nation-wide:

```python
hs = holidays_py.on(dt.date(2017, 3, 13), "au")
# hs == []
```

Use a wildcard when you want "this country and every sub-region it defines"
without listing each sub-region explicitly.

Note that a wildcard always collapses to the top-level country region. The
portion between the country prefix and the trailing underscore is ignored, so
`au_vic_` behaves identically to `au_` (it loads every Australian sub-region,
not just Victoria's). There is currently no way to wildcard-match only the
children of a sub-region.

#### Checking a date range

Get all holidays during the month of July 2008 in Canada and the US:

```python
hs = holidays_py.between(dt.date(2008, 7, 1), dt.date(2008, 7, 31), ["ca", "us"])
# hs contains "Canada Day", "Independence Day"
```

Both ends are inclusive. An end before the start raises `ValueError`.

#### Informal holidays

Pass `informal=True` to include holidays specified as informal in your
results. See the [definitions syntax guide](https://github.com/holidays/definitions/blob/master/doc/SYNTAX.md#formalinformal)
for what constitutes "informal" vs "formal".

By default this option is `False`, meaning no informal holidays are returned.

Get Valentine's Day in the US:

```python
hs = holidays_py.on(dt.date(2018, 2, 14), "us", informal=True)
# hs[0].name == "Valentine's Day"
```

Leaving `informal` off means Valentine's Day is not returned:

```python
hs = holidays_py.on(dt.date(2018, 2, 14), "us")
# hs == []
```

#### Observed holidays

Pass `observed=True` to include holidays that are observed on different days
than they actually occur. See the [definitions syntax guide](https://github.com/holidays/definitions/blob/master/doc/SYNTAX.md#observed)
for further explanation of "observed".

By default this option is `False`, meaning no observed logic is applied.

Get holidays that are observed on Monday July 2, 2007 in British Columbia,
Canada:

```python
hs = holidays_py.on(dt.date(2007, 7, 2), "ca_bc", observed=True)
# hs[0].name == "Canada Day"
```

Leaving `observed` off means "Canada Day" is not returned on July 2, since it
actually falls on Sunday July 1:

```python
hs = holidays_py.on(dt.date(2007, 7, 2), "ca_bc")
# hs == []

hs = holidays_py.on(dt.date(2007, 7, 1), "ca_bc")
# hs[0].name == "Canada Day"
```

#### Any holidays during work week

`any_holidays_during_work_week` reports whether any holiday matching the
options falls during the Monday-Friday work week containing the given date.
For a Saturday that is the preceding work week, and for a Sunday the following
one.

Check whether a holiday falls during the first week of the year for any
region:

```python
holidays_py.any_holidays_during_work_week(dt.date(2016, 1, 1))
# True
```

`informal` and `observed` apply the same way they do everywhere else:

```python
# True: Valentine's Day falls on a Wednesday
holidays_py.any_holidays_during_work_week(dt.date(2018, 2, 14), "us", informal=True)

# False without informal
holidays_py.any_holidays_during_work_week(dt.date(2018, 2, 14), "us")

# True: Veterans Day is observed on Monday November 12, 2018
holidays_py.any_holidays_during_work_week(dt.date(2018, 11, 12), "us", observed=True)

# False without observed: the actual holiday is on Sunday November 11
holidays_py.any_holidays_during_work_week(dt.date(2018, 11, 12), "us")
```

#### Next holidays

`next_holidays` returns the next `count` holidays on or after a given date,
sorted by date ascending:

```python
hs = holidays_py.next_holidays(dt.date(2016, 2, 23), 3, "us", informal=True)
# hs contains "St. Patrick's Day", "Good Friday", "Easter Sunday"
```

`count` must be a positive integer, otherwise it raises `ValueError`.

#### Year holidays

`year_holidays` returns every holiday matching the options in a given calendar
year:

```python
hs = holidays_py.year_holidays(2016, "ca_on")
```

`year_holidays_from` returns every holiday from a given date through December
31 of that date's year. Unlike `year_holidays`, it also includes a next-year
holiday whose observed date falls back into the range (for example New Year's
Day observed on December 31):

```python
hs = holidays_py.year_holidays_from(dt.date(2016, 2, 23), "ca_on")
# hs contains "Good Friday", "Victoria Day", "Canada Day", "Labour Day",
# "Thanksgiving", "Christmas Day", "Boxing Day"
```

#### Available regions

`available_regions` returns every registered region code, sorted
lexicographically:

```python
regions = holidays_py.available_regions()
# regions == ["ar", "at", ..., "sg", ...]
```

#### Region display names

`region_name` returns the display name for one region code, or `None` if it
has none. `region_names` returns every region code that has a display name,
mapped to it:

```python
holidays_py.region_name("gb_sct")
# "Scotland"

holidays_py.region_names()["ch_ge"]
# "Genève"
```

#### Errors

Lookups raise `holidays_py.HolidaysError` (or its subclass
`holidays_py.UnsupportedYearError`) when a holiday cannot be computed, for
example a lunar holiday past the end of the lunar calendar tables (lunar years
1900 to 2100). Invalid arguments raise `ValueError` or `TypeError`.

## Command-line interface

Installing the package installs a `holidays-py` command (also runnable as
`python -m holidays_py`) that wraps the same public API:

```bash
holidays-py on 2024-07-04 --regions us
holidays-py between 2024-12-20 2024-12-31 --regions us
holidays-py year 2024 --regions us
holidays-py next 5 2024-05-28 --regions us
holidays-py workweek 2024-11-25 --regions us
holidays-py regions
```

Every subcommand except `regions` also accepts `--informal`, `--observed` and
`--custom`, a comma-separated list of [custom definition](#loading-custom-definitions-on-the-fly)
files to load before the query:

```bash
holidays-py on 2013-06-01 --regions my_custom_region --custom custom_holidays.yaml
```

Flags may appear before or after the positional arguments.

## Loading custom definitions on the fly

In addition to the [provided definitions](https://github.com/holidays/definitions)
you can load a custom definitions file on the fly and use it immediately.

To load a custom "Company Founding" holiday on June 1st, put this in
`custom_holidays.yaml`:

```yaml
months:
  6:
  - name: Company Founding
    regions: [my_custom_region]
    mday: 1
```

Then load it and query it by the region code from its `regions:` list:

```python
holidays_py.load_custom("/home/user/holiday_definitions/custom_holidays.yaml")
hs = holidays_py.on(dt.date(2013, 6, 1), "my_custom_region")
# hs[0].name == "Company Founding"
```

Custom definition files must match the [syntax of the existing definition files](https://github.com/holidays/definitions/blob/master/doc/SYNTAX.md).
Region codes are lowercased and trimmed, the same as requested regions.

Multiple files can be loaded at the same time:

```python
holidays_py.load_custom(
    "/home/user/holidays/custom_holidays1.yaml",
    "/home/user/holidays/custom_holidays2.yaml",
)
```

Each file is keyed by its base name without the directory or extension. Loading
the same path again replaces its prior load, and so does loading any other file
with the same base name (`/a/holidays.yaml` and `/b/holidays.yaml`, or
`holidays.yaml` and `holidays.yml`), so give every file a distinct base name.
Files with different base names add rules without overwriting one another.

`load_custom` is all-or-nothing: if any file fails to read, parse, or validate,
it raises `HolidaysError` and none of the files are registered.
`unload_custom` removes rules previously loaded from the given paths, matched by
base name. Both clear the cache, since the rule set changed.

### Custom methods

Custom rules can't embed executable logic in YAML: a rule's `function:` or
`observed:` reference must point at a method already registered in Python
before you call `load_custom`, or `load_custom` raises:

```python
holidays_py.register_method("my_method", lambda args: dt.date(args.year, 3, 15))
holidays_py.load_custom("my_team.yaml")  # YAML can now use function: my_method(year)
```

The method receives only a `holidays_py.MethodArgs`. The parentheses in the
YAML call are required, but any arguments inside them (the `year` above) are
not passed to your function.

- `function:` methods return the holiday's date for `args.year`, or `None` when
  the holiday does not occur that year. Only the month and day of the result
  are kept, after the rule's `function_modifier:` days are added: the year is
  forced to the year being resolved. `args.month` and `args.day` are the rule's
  month and mday (`day` is 0 when the rule uses wday instead), `args.date` is
  the date computed from them or the rule's wday/week (`None` when the rule has
  neither), and `args.region` is the first region listed on the rule.
- `observed:` methods run only when `observed=True` is requested. `args.date`
  is the holiday's date, `args.region` is the first requested region (`""` if
  none), and the date you return replaces the holiday's date.
- `register_method` raises `ValueError` if the name is already registered,
  including any built-in method name, and a registered method can't be
  removed. Register each name once, for example at import time.

## Caching holiday lookups

If you are checking holidays regularly you can cache your results for improved
performance. Run this before looking up a holiday (e.g. during startup):

```python
today = dt.date.today()
holidays_py.cache_between(today, today + dt.timedelta(days=2 * 365), ["ca", "us"], observed=True)
```

Holidays for the regions and options specified within the dates specified will
be pre-computed and stored in memory. Subsequent `on`/`between` calls with the
same options and a range fully contained in the cached window are answered
from the cache. `reset_cache` clears every cached range.

## How to contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for information on how to help out.

## Credits

* Holiday definitions come from [holidays/definitions](https://github.com/holidays/definitions),
  along with all of its wonderful contributors.
