# Development guide

## Set up a local environment

Use Python 3.11 as the baseline. Python 3.12 is also supported; use the version from
the active virtual environment, not whichever Python happens to be first on `PATH`.
Follow the shell-specific setup in the [README](../README.md). For WSL2 development,
create a separate Linux virtual environment rather than reusing a Windows one.

Install with `python -m pip install -e ".[dev]"`. Editable installation makes source
changes available to the `mlinfra` CLI without reinstalling; reinstall after changing
package dependencies or entry points. Run `python scripts/environment_check.py` from
the project root after installation; it shares the same implementation as `mlinfra env`.

## Checks

```sh
python -m ruff check .
python -m ruff format --check .
python -m pytest -v --cov=mlinfra --cov-report=term-missing
```

Run `python -m ruff format .` to apply formatting. GNU Make is optional: `make check`
runs the quality checks when Make is installed. Pytest discovers tests under `tests/`;
the suite uses temporary directories and simulated diagnostic results, not network
access or a local GPU. A subprocess smoke test exercises the installed CLI.

The CI workflow tests Python 3.11 and 3.12 on Windows and Ubuntu and uploads a
coverage XML artifact for each successful matrix job. The lint workflow checks
linting and formatting separately. Neither workflow downloads datasets or requires
GPU hardware.

## Containers

Start a Docker engine, then run these commands from the repository root:

```sh
docker build -t mlinfra:0.1.0 .
docker run --rm mlinfra:0.1.0 --help
docker run --rm mlinfra:0.1.0 env
docker run --rm mlinfra:0.1.0 config validate
```

The image uses a Python 3.11 slim base and installs the package without dev extras.
`mlinfra` is the entry point, so pass CLI arguments after the image tag. Use
`docker version` to check for a reachable server if builds or runs fail. Missing Git
or `nvidia-smi` inside the image is expected; neither tool is installed there.

Keep virtual environments, caches, local credentials, logs, datasets, and training
artifacts out of Git. Do not add dependencies or modules for future roadmap capabilities without
approval.
