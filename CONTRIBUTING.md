# How to contribute

There are multiple ways to help. We rely on the upstream
[holidays/definitions](https://github.com/holidays/definitions) project and
its contributors to keep holiday data accurate and up to date, and pull
requests to this repository to address bugs or implement new features are
always welcome.

## Code of Conduct

Please read our [Code of Conduct](CODE_OF_CONDUCT.md) before contributing.
Everyone interacting with this project is expected to abide by its terms.

## AI Usage

Please read our [AI Usage Policy](AI_POLICY.md) before contributing.

## Commit requirements

All commits must be GPG-signed and include a `Signed-off-by` trailer. Use both
the `-S` and `-s` flags together:

```sh
git commit -S -s -m "Your commit message"
```

**GPG signing** (`-S`) verifies that the commit genuinely came from you. If you
haven't set up GPG signing with Git yet, GitHub has a guide:
https://docs.github.com/en/authentication/managing-commit-signature-verification

**Signed-off-by** (`-s`) is your acknowledgment of the
[Developer Certificate of Origin](https://developercertificate.org/), certifying
that you have the right to submit the contribution under this project's license.
It appends the following to your commit message automatically:

```
Signed-off-by: Your Name <your@email.com>
```

## General note on the definitions submodule

Definitions live in a git submodule. Clone with:

```sh
git clone --recurse-submodules https://github.com/holidays/python-holidays
```

or, in an existing clone:

```sh
git submodule update --init
```

To bump the submodule to a newer upstream tag:

```sh
make update-definitions DEFS_TAG=vX.Y.Z
git add definitions
git commit -s -m "vendor holidays/definitions vX.Y.Z"
make generate
```

## For definition updates

Definition changes belong upstream, not here. Definitions are written in YAML
and live in the [holidays/definitions](https://github.com/holidays/definitions)
repository so they can be used by tools written in other languages; a
complete guide to the format is in its
[SYNTAX guide](https://github.com/holidays/definitions/blob/master/doc/SYNTAX.md).

Once you have an idea of what you want to change, see that repository's own
[CONTRIBUTING guide](https://github.com/holidays/definitions/blob/master/doc/CONTRIBUTING.md).
After that PR is accepted upstream, this repository's maintainers are
responsible for bumping the submodule, regenerating, and releasing.

Never hand-edit `definitions/*.yaml` (it is a submodule checkout) or
`src/holidays_py/_definitions/*.py` / `tests/definitions/*.py` (they are
generated).

## For non-definition functionality

* Fork this repository.
* Make your changes. Run `make test` to execute the linters, the type checker
  and the test suite (this also enforces 100% line and branch coverage of the
  package, so new code needs tests).
* Open a PR pointing back to `main`.

## Development setup

The project is managed with [uv](https://docs.astral.sh/uv/). `uv sync`
creates `.venv` with the package installed in editable mode and every
development tool pinned by `uv.lock`; the `make` targets run them through
`uv run`.

## Regenerating definitions

The generated `src/holidays_py/_definitions/*.py` and `tests/definitions/*.py`
files are checked in. Regenerate after bumping the submodule or after adding
new per-region methods:

```sh
make generate                                                  # all regions, fail on unported methods
uv run python -m holidays_py._generator --allow-unported       # all regions, skip those with missing methods
uv run python -m holidays_py._generator --regions us,gb        # only specific regions
```

The generator hard-fails on any `function:` or `observed:` YAML reference that
lacks a registered Python implementation. CI runs `make check-generated`, which
fails if the committed generated code differs from what the submodule
produces.

### Adding a missing method

1. Write the Python function in `src/holidays_py/_engine/methods/<cc>.py`,
   ported from the Ruby source in that country's YAML `methods:` block (and
   matching go-holidays' `internal/engine/methods_<cc>.go`).
2. Register it in that module with
   `register_method("<name>", fn)`, where `fn` takes a `MethodArgs` and returns
   a `datetime.date` or `None`. New modules must be imported in
   `src/holidays_py/_engine/methods/__init__.py`.
3. Re-run `make generate`.

## Testing

```sh
make test          # ruff + mypy --strict + pytest with a 100% line and branch coverage gate
```

Region tests under `tests/definitions` are generated from the YAML `tests:`
blocks and must not be hand-edited; change the upstream YAML or the
generator, then `make generate`.

### Test taxonomy

The same categories the Ruby gem and go-holidays use (see
[`holidays/holidays` `test/e2e/README.md`](https://github.com/holidays/holidays/blob/master/test/e2e/README.md)):

* **unit** - isolated, no dependency on real definition data. Examples:
  `tests/test_engine.py`, `tests/test_calc.py`, `tests/test_generator.py`.
* **integration** - uses controlled fixture YAML created at test time, so it
  stays stable across `definitions/` bumps. Example: `tests/test_custom.py`.
* **e2e** - end-user-visible behavior through the public API against the real
  pinned `definitions/`. Intentionally coupled to that data: a definitions bump
  can legitimately change what these assert. Examples: `tests/test_api.py`,
  `tests/test_cli.py`, and the generated `tests/definitions/test_<cc>.py`
  files.

A test with no dependency on real definition content belongs in the unit or
integration category, never e2e.

### Parity

Every result must match the Ruby gem and go-holidays exactly.
[holidays/parity](https://github.com/holidays/parity) checks this, including
an exhaustive 1970-2050 sweep of every region. To check unreleased changes
against it, build its Python oracle from your checkout:

```sh
cd ../parity
make python-env PYTHON_HOLIDAYS_SRC=../python-holidays
make parity
```

## Releasing

Bump `__version__` in `src/holidays_py/_version.py` and add a matching
`## X.Y.Z` section at the top of `CHANGELOG.md` in the same PR (the Changelog
Check workflow requires them to agree). Once that merges and CI passes on
`main`, the Release workflow sees the new version and waits for a maintainer to
approve its publish job (the `pypi` environment requires a reviewer). After
approval it uploads the package to PyPI, tags `vX.Y.Z`, and creates the GitHub
release with the CHANGELOG section as its notes. Versions below 1.0.0 are
marked as pre-releases on GitHub. A merge that does not change the version
publishes nothing and asks for no approval.

## Local development helpers

* `make test` - runs lint, typecheck and pytest with the coverage gate
* `make lint` - runs `ruff check` and `ruff format --check`
* `make typecheck` - runs `mypy` (strict)
* `make pytest` - runs the test suite with the coverage gate only
* `make generate` - regenerates the definitions and their tests from the YAML submodule
* `make check-generated` - fails if the committed generated code is stale
* `make update-definitions DEFS_TAG=vX.Y.Z` - checks the submodule out at a tag
* `make build` - builds the sdist and wheel into `dist/`
* `make clean` - removes build, coverage and tool caches
