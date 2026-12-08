# Release Notes — v0.1.0

**ML Training Data Infrastructure — Engineering Foundation v0.1.0**

- **Release date (candidate):** 2026-12-08
- **Baseline:** `main` at `6a9a6c784edca3debf8800ea24c5bd8fa3b5556d`
- **Status:** release candidate. The repository contents are finalized for review;
  no Git tag or GitHub Release has been created and this branch has not been merged.

## Release scope

This release packages the Batch 0 engineering foundation as a stable, demonstrable
v0.1.0. It is intentionally small: a Python package, four utility areas, a CLI, tests,
CI, and container configuration. No dataset-management or training functionality is
included.

## Included capabilities

- **Packaging:** `src/` layout, Hatchling backend, PEP 621 metadata, `mlinfra` console
  script, Python `>=3.11,<3.13`, PyYAML as the only runtime dependency.
- **Configuration:** UTF-8 YAML loaded with `yaml.safe_load`; non-empty mapping
  required; distinct handling of missing files, invalid/unsafe YAML, and wrong root
  type; default configuration available from the checkout or the installed package.
- **Logging:** timestamped console logging, optional UTF-8 file logging, configurable
  level, automatic directory creation, and idempotent handler replacement.
- **Paths:** project-root resolution, relative/absolute path handling, Windows partial
  anchor rejection, and idempotent directory creation.
- **Diagnostics:** Python, OS, executable, CPU count, available memory, Git, and
  NVIDIA GPU probing with bounded timeouts and explicit status labels.
- **CLI:** `--help`, `--version`, `env`, and `config validate` with documented exit
  codes.
- **Quality:** 49 pytest tests (unit + installed-CLI smoke), pytest-cov, Ruff lint and
  format check.
- **CI:** GitHub Actions matrix on Ubuntu and Windows with Python 3.11 and 3.12,
  coverage artifacts, and a separate lint workflow.
- **Container:** minimal Python 3.11 slim Dockerfile running as a non-root user.

## Verification summary

Verified in a clean Python 3.11.7 environment on 2026-12-08:

- editable install and `pip check` succeeded;
- all CLI commands exited `0` with meaningful output; a missing configuration file
  exited `1` without a traceback;
- **49 tests passed**, **99% statement coverage** (212 statements, 3 missed);
- `ruff check .` and `ruff format --check .` passed;
- wheel `mlinfra-0.1.0-py3-none-any.whl` built and installed into an isolated
  environment; all commands worked outside the repository checkout using the packaged
  default configuration;
- GitHub Actions on `main` (`6a9a6c7`): CI 4/4 matrix jobs successful, Lint successful.

Full command-by-command evidence: [release-validation.md](release-validation.md).

## Not included

- Dataset registry, manifest, versioning, or diff
- Dataset quality gates
- LMDB, WebDataset, Arrow, or Lance storage
- PyTorch `Dataset` / `DataLoader`
- Training loops, AMP, checkpoints, schedulers
- Distributed training (DDP)
- Monitoring dashboards or profiling

## Known limitations

- **Docker build/run is NOT VERIFIED.** The local Docker engine was unavailable; no
  build or container result is claimed. Exact commands are provided in the README and
  validation record.
- Configuration validation is structural only; no schema enforcement for specific keys.
- Environment diagnostics are informational. A missing `nvidia-smi` means "unknown",
  not "no GPU"; container memory may reflect the host.
- Coverage is statement coverage, not branch coverage, and does not prove platform
  completeness.
- No performance or benchmark claims are made.

## Installation

```bash
git clone https://github.com/shinekkky/ml-training-data-infrastructure.git
cd ml-training-data-infrastructure
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

## Upgrade notes

This is the first release; there are no migration steps.

## Project status

This release completes the engineering-foundation phase. The project is placed under
maintenance freeze: future capabilities (dataset management, storage, loading, and
training) remain roadmap items and are not being developed in this repository.
