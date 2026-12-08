# Release Validation Record — v0.1.0

- **Validation date:** 2026-12-08
- **Baseline commit:** `6a9a6c784edca3debf8800ea24c5bd8fa3b5556d` (`main`)
- **Branch used:** `docs/release-readiness-v0.1.0`
- **Host:** Windows 11 (build 22621), 20 logical CPUs
- **Data source:** every result below was produced by actually running the listed
  command in this workspace. Docker is the only item that could not be executed.

## 1. Python environment

| Item | Value |
| --- | --- |
| Command | `py -3.11 -m venv .venv-release` |
| Python | 3.11.7 |
| pip (after upgrade) | 26.3 |
| Editable install | `python -m pip install -e ".[dev]"` — success |
| Dependency check | `python -m pip check` — `No broken requirements found.` |

The environment was newly created for this validation; existing `.venv*` folders
were not reused.

## 2. CLI acceptance

All commands were executed through the console script installed in `.venv-release`.

| Command | Exit code | Observed result |
| --- | --- | --- |
| `mlinfra --help` | 0 | Usage lists `env` and `config`; help text printed. |
| `mlinfra --version` | 0 | `mlinfra 0.1.0` |
| `mlinfra env` | 0 | Python 3.11.7, Windows 10.0.22621, CPU count 20, available memory, Git available, `nvidia-smi` output printed. |
| `mlinfra config validate` | 0 | `Valid configuration: default configuration` |
| `mlinfra config validate --config configs/default.yaml` | 0 | `Valid configuration: <repo>/configs/default.yaml` |
| `mlinfra config validate --config <missing file>` | 1 | `Could not read configuration: [Errno 2] No such file or directory ...` — no traceback. |

`env` does not require a GPU; when probes fail it reports a status instead of raising.
Exit codes match the documented design: `0` success, `1` configuration failure, `2`
invalid CLI syntax.

## 3. pytest

```text
$ python -m pytest -v
collected 49 items
... 49 passed in 1.63s
```

| Metric | Value |
| --- | --- |
| Passed | 49 |
| Failed | 0 |
| Skipped | 0 |
| Warnings treated as errors | No (none configured) |
| Tests requiring GPU/network/dataset | None |

The suite contains unit tests for configuration, logging, paths, CLI dispatch, and
environment probes, plus one integration test that runs the installed `mlinfra`
executable from a temporary directory.

## 4. Coverage

```text
$ python -m pytest --cov=mlinfra --cov-report=term-missing
49 passed
```

| File | Statements | Missed | Cover | Missing |
| --- | ---: | ---: | ---: | --- |
| `src/mlinfra/__init__.py` | 2 | 0 | 100% | — |
| `src/mlinfra/cli.py` | 36 | 1 | 97% | 48 |
| `src/mlinfra/config.py` | 21 | 0 | 100% | — |
| `src/mlinfra/environment.py` | 98 | 2 | 98% | 79, 81 |
| `src/mlinfra/logging.py` | 29 | 0 | 100% | — |
| `src/mlinfra/utils/__init__.py` | 2 | 0 | 100% | — |
| `src/mlinfra/utils/paths.py` | 24 | 0 | 100% | — |
| **Total** | **212** | **3** | **99%** | |

The three missed statements are the `if __name__ == "__main__"` guard in `cli.py`
(exercised via the console script instead) and the non-Windows/non-Linux branches of
memory detection in `environment.py`. Statement coverage says which lines executed;
it does not prove behavioral correctness or coverage of every platform.

## 5. Ruff

```text
$ ruff check .
All checks passed!

$ ruff format --check .
23 files already formatted
```

Configuration (from `pyproject.toml`): rules `E, F, I, UP`, line length 100, target
`py311`. No files required reformatting.

## 6. Wheel

| Step | Command | Result |
| --- | --- | --- |
| Build | `python -m pip wheel . --no-deps -w dist` | `mlinfra-0.1.0-py3-none-any.whl` |
| Size | — | 9,033 bytes |
| SHA-256 | — | `87387e5cb078b0cc66c85fbbc86aa7ac7957185b69bcab5edbf4c526fb4ce444` |
| Isolated env | `py -3.11 -m venv .venv-wheel-release` | success |
| Install | `pip install dist/mlinfra-0.1.0-py3-none-any.whl` | success |
| Dependency check | `pip check` | `No broken requirements found.` |

Outside the checkout (temporary directory, no repository files present):

| Command | Exit code | Observed result |
| --- | --- | --- |
| `mlinfra --help` | 0 | Help printed. |
| `mlinfra --version` | 0 | `mlinfra 0.1.0` |
| `mlinfra config validate` | 0 | `Valid configuration: default configuration` — packaged default used. |
| `mlinfra env` | 0 | Report produced. |

Imported module path:
`.../.venv-wheel-release/Lib/site-packages/mlinfra/__init__.py`.

Wheel contents include `mlinfra/default.yaml`; metadata declares exactly one runtime
requirement (`pyyaml<7,>=6.0.2`) and the console entry point
`mlinfra = mlinfra.cli:main`.

## 7. Docker

**Status: NOT VERIFIED (environment-blocked).**

```text
$ docker version
Client: 29.5.3-rd  (windows/amd64)
failed to connect to the docker API at npipe:////./pipe/docker_engine:
open //./pipe/docker_engine: The system cannot find the file specified.
```

| Command | Exit code | Result |
| --- | --- | --- |
| `docker info` | 1 | Client information only; no server. |
| `docker build -t mlinfra:0.1.0 .` | 1 | Engine unreachable; no build attempted. |
| `docker run --rm mlinfra:0.1.0 --help` | 1 | Engine unreachable. |
| `docker run --rm mlinfra:0.1.0 env` | 1 | Engine unreachable. |

No image, container, non-root check, or in-container CLI result is claimed. To verify
later on a machine with a running engine:

```bash
docker build -t mlinfra:0.1.0 .
docker run --rm mlinfra:0.1.0 --help
docker run --rm mlinfra:0.1.0 env
docker run --rm mlinfra:0.1.0 config validate
```

## 8. GitHub Actions

Repository is public, default branch `main`. Latest runs for `main` at `6a9a6c7`:

| Workflow | File | Result | Link |
| --- | --- | --- | --- |
| CI | `.github/workflows/ci.yml` | success | [run 47784856305](https://github.com/shinekkky/ml-training-data-infrastructure/actions/runs/47784856305) |
| Lint | `.github/workflows/lint.yml` | success | [run 47784856450](https://github.com/shinekkky/ml-training-data-infrastructure/actions/runs/47784856450) |

CI matrix jobs, all successful:

| Job | Conclusion |
| --- | --- |
| `test (ubuntu-latest, 3.11)` | success |
| `test (ubuntu-latest, 3.12)` | success |
| `test (windows-latest, 3.11)` | success |
| `test (windows-latest, 3.12)` | success |

Workflow badge URLs were checked and return HTTP 200. Batch 0 PR #1 was merged; its
merge commit is `6a9a6c7`.

## 9. Summary

| Area | Status |
| --- | --- |
| Clean environment install | Passed |
| CLI commands | Passed |
| pytest | 49 passed |
| Coverage | 99% statement |
| Ruff check | Passed |
| Ruff format check | Passed |
| Wheel build + isolated install + outside-checkout run | Passed |
| Docker build/run | **NOT VERIFIED** (no engine) |
| GitHub Actions on `main` | Passed (4/4 matrix + lint) |
