# ML Training Data Infrastructure

**A Python-based engineering foundation for machine learning training data infrastructure.**

![CI](https://github.com/shinekkky/ml-training-data-infrastructure/actions/workflows/ci.yml/badge.svg?branch=main)
![Lint](https://github.com/shinekkky/ml-training-data-infrastructure/actions/workflows/lint.yml/badge.svg?branch=main)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## Project Overview

This project incrementally builds data infrastructure for machine learning training.
**v0.1.0 is the engineering foundation only**: an installable, testable,
cross-platform Python package that later data-management, storage, loading, and
training modules can build on. It provides configuration loading, logging, path
handling, environment diagnostics, and a small CLI — nothing more.

It is **not** a complete training-data platform. It does not manage datasets, read
images, load batches, train models, or run distributed jobs. Those capabilities are
future work, described in the [roadmap](#roadmap) and explicitly out of scope for
this release.

## Current Features

| Module | Implementation |
| --- | --- |
| Python Package | `src/` layout, Hatchling build backend, `mlinfra` console script |
| Configuration | YAML loaded with `yaml.safe_load`; non-empty mapping required; explicit errors |
| Logging | Configurable console logging plus optional UTF-8 file logging; idempotent setup |
| Path Management | Cross-platform project-root detection, relative/absolute resolution, directory creation |
| CLI | `--help`, `--version`, `env`, `config validate` with meaningful exit codes |
| Environment Detection | Python, OS, executable, CPU count, available memory, Git, NVIDIA GPU |
| Testing | pytest, including an installed-CLI smoke test |
| Coverage | pytest-cov; statement coverage reported for every run |
| Code Quality | Ruff lint (`E, F, I, UP`) and format check, line length 100 |
| CI | GitHub Actions on Ubuntu and Windows, Python 3.11 and 3.12 |
| Container | `Dockerfile` provided (Python 3.11 slim, non-root). **Build/run not verified** — no Docker engine was available. |

## Architecture

```mermaid
flowchart TB
    user([User / shell]) --> cli["cli.py<br/>argparse, exit codes"]

    subgraph pkg["mlinfra package (src layout)"]
        cli --> config["config.py<br/>safe YAML loading"]
        cli --> env["environment.py<br/>diagnostics"]
        config --> paths["utils/paths.py<br/>root + path resolution"]
        log["logging.py<br/>handler management"] --> paths
    end

    config --> yamlcfg[("configs/default.yaml<br/>checkout")]
    config -.->|wheel install| pkgres[("mlinfra/default.yaml<br/>package resource")]
    env --> stdlib["platform / os / ctypes"]
    env --> procs["git --version<br/>nvidia-smi<br/>(5 s timeout)"]
    log --> handlers["StreamHandler<br/>FileHandler"]

    subgraph quality["Testing & quality"]
        tests["pytest + pytest-cov"] --> pkg
        ruff["Ruff E,F,I,UP<br/>line length 100"]
    end

    subgraph ci["GitHub Actions"]
        matrix["Ubuntu + Windows<br/>Python 3.11 + 3.12"] --> tests
    end
```

The diagram reflects the actual v0.1.0 call graph. There are no registry, storage,
DataLoader, or training-engine components because none exist yet. See
[docs/architecture.md](docs/architecture.md) for module responsibilities, design
decisions, and boundaries.

## Technology Stack

- **Language:** Python 3.11 / 3.12
- **Packaging:** Hatchling, pip (`pyproject.toml`, PEP 517/621)
- **Configuration:** PyYAML (the only runtime dependency)
- **Quality:** pytest, pytest-cov, Ruff
- **Automation:** GitHub Actions
- **Container:** Dockerfile (provided; execution not verified)

PyTorch, CUDA, LMDB, WebDataset, Arrow, and Lance are **not** dependencies of this
release.

## Installation

```bash
git clone https://github.com/shinekkky/ml-training-data-infrastructure.git
cd ml-training-data-infrastructure

python -m venv .venv
```

Activate the environment:

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Windows Git Bash:

```bash
source .venv/Scripts/activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Install the package with development tools:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

For runtime use only, `python -m pip install .` installs the wheel-style package
without pytest or Ruff.

## CLI Usage

```bash
mlinfra --help
mlinfra --version
mlinfra env
mlinfra config validate
mlinfra config validate --config configs/default.yaml
```

- `--help` — list commands and options.
- `--version` — print the installed package version.
- `env` — print local environment diagnostics (does not require a GPU).
- `config validate` — load and validate a YAML mapping; without `--config`, validates
  the default configuration (checkout copy, or the packaged copy for wheel installs).

Example output (hardware-dependent values vary by machine; the executable path is
abridged):

```text
$ mlinfra --version
mlinfra 0.1.0

$ mlinfra config validate
Valid configuration: <project-root>/configs/default.yaml

$ mlinfra env
Python: 3.11.7
OS: Windows 10.0.22621
Executable: <venv>/Scripts/python.exe
CPU count: 20
Available memory: 785,514,496 bytes
Git: available
git version 2.55.0.windows.3
NVIDIA GPU: available
<full nvidia-smi output>
```

When a probe is unavailable, the report labels it instead of failing:

```text
Git: command missing (git executable not found)
NVIDIA GPU: command missing (nvidia-smi executable not found; GPU presence unknown)
```

`env` exits `0` whenever a report is produced, even if optional probes fail.
Configuration failures exit `1`; invalid CLI syntax exits `2`.

## Testing

Re-verified on 2026-12-08 in a clean Python 3.11.7 virtual environment (Windows):

```bash
python -m pytest -q
# 49 passed

python -m pytest --cov=mlinfra --cov-report=term-missing
# 49 passed, 99% statement coverage (212 statements, 3 missed)

ruff check .
# All checks passed!

ruff format --check .
# 23 files already formatted
```

Statement coverage is a line-execution metric: it does not prove that every behavior
or platform path is correct. The suite uses temporary directories and simulated
probe results; it does not require a GPU, a dataset, or network access. Coverage
artifacts from CI are uploaded per matrix job.

## CI

GitHub Actions runs two workflows on every push and pull request:

| OS | Python | Status |
| --- | --- | --- |
| Ubuntu | 3.11 | ✅ Passed (`main`, `6a9a6c7`) |
| Ubuntu | 3.12 | ✅ Passed (`main`, `6a9a6c7`) |
| Windows | 3.11 | ✅ Passed (`main`, `6a9a6c7`) |
| Windows | 3.12 | ✅ Passed (`main`, `6a9a6c7`) |

- [CI run on `main`](https://github.com/shinekkky/ml-training-data-infrastructure/actions/runs/47784856305)
- [Lint run on `main`](https://github.com/shinekkky/ml-training-data-infrastructure/actions/runs/47784856450)

`ci.yml` installs the package with dev extras, runs Ruff, runs the full pytest suite
with coverage, and uploads `coverage.xml`. `lint.yml` additionally enforces
`ruff format --check`. CI downloads no datasets and requires no GPU.

## Docker

A minimal image is provided (`python:3.11-slim`, non-root user, no datasets or CUDA):

```bash
docker build -t mlinfra:0.1.0 .
docker run --rm mlinfra:0.1.0 --help
docker run --rm mlinfra:0.1.0 env
```

**Status: NOT VERIFIED.** No Docker engine was reachable on the development machine
during v0.1.0 verification, so no build or run result is claimed. See
[docs/release-validation.md](docs/release-validation.md) for the recorded error and
the exact commands to rerun.

## Project Scope and Limitations

Not implemented in v0.1.0:

- Dataset Registry, Manifest, Versioning, or Diff
- Dataset Quality Gates or validation of dataset contents
- LMDB, WebDataset, Arrow, or Lance storage backends
- PyTorch `Dataset` / `DataLoader`
- Training pipeline, AMP, checkpoints, or schedulers
- Distributed training (DDP) or communication
- Training monitoring or dashboards

Additional limitations:

- Configuration validation is structural (safely loadable mapping); there is no
  schema for specific keys.
- Environment diagnostics are informational, not a readiness gate. A missing
  `nvidia-smi` means "unknown", not "no GPU".
- Docker build/run is unverified.
- No benchmarks or performance claims are made.

## Roadmap

Future directions, **not started**:

1. **Dataset Management** — manifests, versioning, and diffs.
2. **Data Quality and Storage** — validation gates and storage backends.
3. **High-performance Data Loading** — efficient batch pipelines.
4. **Training Execution and Monitoring** — training integration and observability.

These are plans only; no module for them exists in this repository.

## Documentation

- [Architecture and design decisions](docs/architecture.md)
- [Development guide](docs/development-guide.md)
- [Release acceptance checklist](docs/release-acceptance-checklist.md)
- [Release readiness audit](docs/release-readiness-audit.md)
- [Release validation record](docs/release-validation.md)
- [Release notes v0.1.0](docs/release-notes-v0.1.0.md)
- [Interview preparation notes](docs/interview-preparation.md)

## License

MIT — see [LICENSE](LICENSE).
