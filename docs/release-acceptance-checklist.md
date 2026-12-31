# Release acceptance checklist — v0.1.0

Run from the repository root with the supported virtual environment activated.
Record the Python version, OS, command exit codes, test counts, coverage, and Docker
engine availability. A checklist entry is not evidence that a check has run.

| Command | Acceptance criterion |
| --- | --- |
| `python --version` | Python 3.11 or 3.12; 3.11 is the baseline. |
| `python -m pip install -e ".[dev]"` | Editable package and dev tools install successfully. |
| `ruff check .` | No lint violations. |
| `ruff format --check .` | No files need reformatting. |
| `pytest -v --cov=mlinfra --cov-report=term-missing` | Tests pass and terminal coverage is reported. |
| `mlinfra --help` | Commands listed; exit 0. |
| `mlinfra --version` | Installed package version reported; exit 0. |
| `mlinfra env` | Environment report produced; optional probe outcomes labeled; exit 0. |
| `mlinfra config validate --config configs/default.yaml` | Default YAML validates; exit 0. |
| `python scripts/environment_check.py` | Standalone environment report produced; exit 0. |
| `docker build -t mlinfra:0.1.0 .` | Image builds with runtime dependencies only. |
| `docker run --rm mlinfra:0.1.0 --help` | Container prints CLI help and exits 0. |

When the Docker engine is unavailable, record the error and rerun both Docker commands
once the engine is reachable. When the engine is reachable, a build or execution error
is a test failure to investigate, not an environment-blocked pass. Verify
`docker run --rm mlinfra:0.1.0 env` as an additional smoke check.

## Review gates

- Inspect the staged diff and confirm it contains no secrets, local environment files,
  generated caches, datasets, model weights, or large artifacts.
- Record the feature branch, commit, and whether a remote push was confirmed. Report
  GitHub Actions results only after they have actually run.
- Before starting dataset-management work, review the foundation and agree on the
  first deliverable and its acceptance criteria. Do not start it without explicit
  approval.
