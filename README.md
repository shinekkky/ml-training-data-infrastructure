# ML Training Data Infrastructure

`mlinfra` is the Python 3.11/3.12 engineering foundation for a machine learning
training data platform. Batch 0 provides YAML configuration, logging, path utilities,
and environment diagnostics. It does not provide dataset, storage, data loading,
profiling, or training functionality.

## Install

From the repository root, create and activate a virtual environment:

| Shell | Create | Activate |
| --- | --- | --- |
| Windows PowerShell | `py -3.11 -m venv .venv` | `.\.venv\Scripts\Activate.ps1` |
| Windows Git Bash | `py -3.11 -m venv .venv` | `source .venv/Scripts/activate` |
| Linux / WSL2 | `python3.11 -m venv .venv` | `source .venv/bin/activate` |

```sh
python -m pip install -e ".[dev]"
```

For a runtime-only install, run `python -m pip install .`. PyYAML is the only
runtime dependency in the regular wheel.

## Use the CLI

```sh
mlinfra --help
mlinfra --version
mlinfra env
mlinfra config validate --config configs/default.yaml
mlinfra config validate
python scripts/environment_check.py
```

`config validate` checks that YAML can be safely loaded as a non-empty mapping. It
does not apply a schema or configure logging. Without `--config`, it uses the default
configuration, which is also bundled with the installed package.
`env` reports optional probes independently; missing tools are not evidence that the
hardware is absent. See [architecture](docs/architecture.md) for path and exit-code
rules.

## Verify and run in Docker

```sh
ruff check .
ruff format --check .
pytest -v --cov=mlinfra --cov-report=term-missing
```

With a running Docker engine:

```sh
docker build -t mlinfra:batch0 .
docker run --rm mlinfra:batch0 --help
docker run --rm mlinfra:batch0 env
```

The image runs the CLI as a non-root user. It contains no datasets, model weights,
CUDA, or training libraries.

## Project guides

- [Architecture and scope](docs/architecture.md)
- [Development guide](docs/development-guide.md)
- [Batch 0 acceptance checklist](docs/batch-0-acceptance.md)

Licensed under the [MIT License](LICENSE).
