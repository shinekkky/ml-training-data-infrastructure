PYTHON ?= python

.PHONY: install lint format test check

install:
	$(PYTHON) -m pip install -e ".[dev]"

lint:
	$(PYTHON) -m ruff check .

format:
	$(PYTHON) -m ruff format .

test:
	$(PYTHON) -m pytest -v --cov=mlinfra --cov-report=term-missing

check: lint
	$(PYTHON) -m ruff format --check .
	$(MAKE) test
