UV              ?= uv
RUN             := $(UV) run --frozen
DEFS_TAG        ?= v9.3.0

.PHONY: test lint typecheck pytest generate check-generated update-definitions build clean

# test runs the linters and the type checker, then the full test suite with
# branch coverage, and fails if any line or branch of the package is not
# covered (fail_under = 100 in pyproject.toml).
test: lint typecheck pytest

lint:
	$(RUN) ruff check src tests scripts
	$(RUN) ruff format --check src tests scripts

typecheck:
	$(RUN) mypy

pytest:
	$(RUN) pytest --cov --cov-report=term-missing

# generate compiles definitions/*.yaml into src/holidays_py/_definitions and
# the generated tests into tests/definitions.
generate:
	$(RUN) python -m holidays_py._generator --in definitions --out src/holidays_py/_definitions --tests-out tests/definitions

# check-generated fails when the committed generated code does not match
# what the definitions submodule produces.
check-generated: generate
	@git diff --exit-code -- src/holidays_py/_definitions tests/definitions || { \
		echo "error: generated code is stale; run make generate and commit the result" >&2; \
		exit 1; \
	}
	@untracked="$$(git ls-files --others --exclude-standard -- src/holidays_py/_definitions tests/definitions)"; \
	if [ -n "$$untracked" ]; then \
		echo "error: generated files are not committed: $$untracked" >&2; \
		exit 1; \
	fi

update-definitions:
	cd definitions && git fetch --tags && git checkout $(DEFS_TAG)
	@echo "Submodule now at $(DEFS_TAG). Don't forget: git add definitions && make generate && git commit"

build:
	$(UV) build

clean:
	rm -rf dist build .coverage .pytest_cache .mypy_cache .ruff_cache
