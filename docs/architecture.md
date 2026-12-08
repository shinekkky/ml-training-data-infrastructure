# Architecture

> Applies to **v0.1.0**. This release is an engineering foundation, not a complete
> training-data platform. Dataset management, storage, data loading, and training
> execution are explicitly out of scope (see [System boundaries](#system-boundaries)).

## Overview

`mlinfra` is a small, installable Python package with one public entry point (the
`mlinfra` CLI) and four internal capabilities: configuration loading, logging setup,
path handling, and environment diagnostics. Everything is built on the standard
library plus PyYAML. There is no service, database, background process, or network
dependency.

```mermaid
flowchart TB
    user([User / shell]) --> cli["cli.py<br/>argparse, exit codes"]

    subgraph pkg["mlinfra package (src layout)"]
        cli --> config["config.py<br/>safe YAML loading"]
        cli --> env["environment.py<br/>diagnostics"]
        config --> paths["utils/paths.py<br/>root + path resolution"]
        log["logging.py<br/>handler management"] --> paths
        init["__init__.py<br/>version metadata"] --> cli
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

The diagram shows only what exists in v0.1.0. There are no registry, storage,
DataLoader, or training-engine boxes because those modules do not exist.

## Module responsibilities

| File | Responsibility | Key behavior |
| --- | --- | --- |
| `src/mlinfra/__init__.py` | Package metadata | Reads the installed version through `importlib.metadata.version("mlinfra")`; no hardcoded version string. |
| `src/mlinfra/cli.py` | Command-line surface | `argparse` with `env` and `config validate` subcommands; `--version`; returns `0`, `1`, or `2`. |
| `src/mlinfra/config.py` | Configuration loading | `load_config(path)` and `load_default_config()`; UTF-8 read, `yaml.safe_load`, non-empty mapping required. |
| `src/mlinfra/logging.py` | Logging setup | `setup_logging(level, log_file)`; console always, optional UTF-8 file; idempotent re-initialization. |
| `src/mlinfra/utils/paths.py` | Filesystem resolution | `get_project_root()`, `resolve_project_path()`, `ensure_directory()`. |
| `src/mlinfra/environment.py` | Environment report | Python/OS/executable/CPU/memory, Git version, NVIDIA probe with bounded timeouts. |
| `src/mlinfra/default.yaml` | Packaged default | Byte-identical copy of `configs/default.yaml`, shipped inside the wheel. |

### CLI layer

`cli.main(argv)` builds an `argparse` parser with a required subcommand. `env`
delegates to `environment.main()`; `config validate` optionally accepts `--config`
and otherwise validates the default configuration. Output goes to stdout on success
and stderr on failure.

| Exit code | Meaning |
| --- | --- |
| `0` | Help/version shown, configuration valid, or report produced. |
| `1` | Configuration missing, unreadable, invalid YAML, or not a non-empty mapping. |
| `2` | Invalid CLI syntax (emitted by `argparse`). |

`--help` and `--version` raise `SystemExit(0)` from `argparse`; the console-script
entry point in `pyproject.toml` (`mlinfra = "mlinfra.cli:main"`) lets Python convert
the returned integer into the process exit code.

### Configuration layer

`load_config` resolves the argument with `resolve_project_path`, reads the file as
UTF-8, and calls `yaml.safe_load`. Three failure classes stay distinct:

- **Missing or unreadable file** — `OSError`/`FileNotFoundError` propagates from
  `Path.read_text`; the CLI prints a readable message and exits `1`.
- **Invalid YAML or unsafe tags** — wrapped in `ConfigError` (a `ValueError`
  subclass) with the original `yaml.YAMLError` chained as `__cause__`.
- **Wrong root type** — a document that is not a non-empty mapping (list, scalar,
  `null`, `{}`) raises `ConfigError`.

`load_default_config` prefers `<project-root>/configs/default.yaml` when running
from a checkout and otherwise reads the packaged `mlinfra/default.yaml` through
`importlib.resources.as_file`. The two files are kept byte-identical; a unit test
compares the parsed result so drift is caught.

### Logging layer

`setup_logging` builds a formatter (`timestamp level module: message`), creates a
`StreamHandler`, and optionally creates a `FileHandler` after ensuring the parent
directory exists. Each handler is tagged with a private attribute
(`_mlinfra_handler`); on re-initialization only handlers carrying that tag are
removed and closed. Handlers installed by other libraries or by a test harness are
preserved. File paths follow the same project-root rules as configuration.

### Path layer

`get_project_root` resolves the working directory and walks its parents for a
directory containing **both** `pyproject.toml` and `src/mlinfra/__init__.py`. If
none is found, it scans the source file's parents for an editable checkout (same
markers, with the module located under `src/`). A regular wheel install outside a
checkout falls back to the working directory.

`resolve_project_path` expands `~`, returns absolute paths unchanged (normalized),
and joins relative paths to the project root. It rejects Windows drive-relative
(`C:file`) and root-relative-without-drive (`\file`) inputs with `ValueError`
because their meaning depends on per-drive process state.

`ensure_directory` resolves the path and calls `mkdir(parents=True, exist_ok=True)`,
so repeated calls are safe and an existing file is never replaced.

### Environment layer

`environment.main()` prints a fixed sequence of fields and always returns `0`. The
report is informational: an unavailable optional tool does not make the command
fail. Probes use `subprocess.run` without a shell, UTF-8 decoding with replacement,
and a 5-second timeout. Statuses distinguish:

- `available` — command ran and produced output;
- `command missing` — executable not found; NVIDIA presence remains unknown;
- `no devices` — `nvidia-smi` explicitly reported no devices;
- `failed` — non-zero exit, missing output, or OS error;
- `timeout` — exceeded the 5-second budget.

Available memory comes from `GlobalMemoryStatusEx` on Windows and `MemAvailable` in
`/proc/meminfo` on Linux; unsupported platforms report `unknown`. In containers the
figure may describe the host rather than the container limit.

## Key design decisions

### 1. `src/` layout

Source lives under `src/mlinfra`, so the repository root cannot shadow the installed
package during tests. Tests import the distribution that pip installed (editable or
wheel), which is what users actually run. This is also why the smoke test invokes the
installed `mlinfra` executable rather than calling `cli.main` in-process.

### 2. Hatchling as the build backend

Hatchling implements PEP 517/621 with almost no configuration and no generated
files. It produces a single wheel containing `mlinfra` and its default YAML.
`[tool.hatch.build] dev-mode-exact = true` makes editable installs use an import
hook instead of writing a literal source path into a `.pth` file. That choice was
forced by a real defect: on Windows with a non-ASCII checkout path, Python 3.11
decoded the `.pth` file with the legacy locale codec and failed at interpreter
startup (`UnicodeDecodeError: 'gbk' codec ...`). The import hook avoids decoding
the path from `.pth` entirely.

### 3. `yaml.safe_load` instead of `yaml.load`

Configuration is data, not code. `safe_load` rejects Python object constructors
(`!!python/name:...`, `!!python/object:...`), so a malicious or accidental tag cannot
execute code. A unit test feeds a `!!python/name` tag and asserts `ConfigError`.

### 4. Default configuration ships in the wheel

An installed CLI must be able to validate a default without the repository. Hence
`src/mlinfra/default.yaml` is a package resource and `configs/default.yaml` remains
the developer-facing copy at the project root. The duplication is intentional and
bounded: the files are identical, and `test_default_falls_back_to_package_resource`
asserts that the packaged fallback parses to the same data as the checkout copy.

### 5. Optional GPU probes never abort the report

Diagnostics run on laptops, CI runners, and containers where `nvidia-smi` may be
absent. Treating "tool missing" as "no GPU" would be false; treating it as fatal
would make the command useless. Hence statuses are separated and the process exits
`0` once a report is delivered. The timeout prevents a hung driver from blocking
the command.

### 6. Handler ownership instead of clearing the root logger

Repeated `setup_logging` calls are common (CLI startup, tests, future library use).
Simply clearing `root.handlers` would silently remove handlers owned by pytest or an
embedding application. Tagging mlinfra-created handlers and replacing only those
keeps repeated calls idempotent without side effects, and closes old file handles to
avoid descriptor leaks.

### 7. Paths are resolved, not guessed

Hardcoded separators, `os.getcwd()` assumptions, and `/tmp`-style paths break on
Windows or WSL. `pathlib` plus explicit root resolution keeps behavior identical
across platforms. Windows-specific partial anchors are rejected because their
semantics are surprising; explicit absolute paths and parent traversals remain
allowed (the helpers are not a sandbox).

### 8. CI covers Windows and Ubuntu

Path handling, locale/encoding, subprocess discovery, and `ctypes` memory probing all
differ by OS. Testing only Linux would miss the failure that motivated
`dev-mode-exact`. Python 3.11 is the baseline and 3.12 confirms compatibility with
the declared `>=3.11,<3.13` range. CI installs the package, runs Ruff, and executes
the full suite with coverage; no GPU or dataset download is required.

## Runtime flow examples

**`mlinfra config validate --config configs/default.yaml`**

1. `argparse` parses the subcommand and stores a `Path`.
2. `cli._validate_config` resolves it against the project root.
3. `load_config` reads UTF-8 text and calls `yaml.safe_load`.
4. The root must be a non-empty `dict`; otherwise `ConfigError` → message on stderr,
   exit `1`.
5. Success prints `Valid configuration: <resolved path>` and exits `0`.

**`mlinfra env`**

1. `cli.main` dispatches to `environment.main()`.
2. Platform, CPU count, and memory are read in-process.
3. Git and `nvidia-smi` probes run with 5-second timeouts and captured output.
4. The report prints fields and statuses; exit code is `0` regardless of optional
   probe outcomes.

**Application logging**

1. Call `setup_logging(level=..., log_file=...)` once at startup.
2. Console and optional file handlers receive the same formatter and level.
3. Calling it again replaces only mlinfra-owned handlers.
4. `logger.exception(...)` preserves the traceback because the formatter includes
   the exception text appended by the logging framework.

## Quality architecture

| Layer | Tool | Configuration |
| --- | --- | --- |
| Unit tests | pytest | `tests/unit`, discovery from `tests/`, strict markers/config |
| Integration smoke | pytest | Invokes the installed `mlinfra` executable from a temporary directory |
| Coverage | pytest-cov | `--cov=mlinfra --cov-report=term-missing`; CI also uploads XML |
| Lint/format | Ruff | `E,F,I,UP`, line length 100, target `py311` |
| CI | GitHub Actions | `ci.yml` matrix Ubuntu/Windows × Python 3.11/3.12; `lint.yml` check + format |
| Container | Dockerfile | Python 3.11 slim, non-root user, package install only. **Build/run not verified in v0.1.0** because no Docker engine was available. |

## System boundaries

v0.1.0 deliberately does **not** implement:

- dataset registry, manifests, versioning, or diffs;
- image/annotation readers or storage backends (LMDB, WebDataset, Arrow, Lance);
- PyTorch `Dataset`/`DataLoader` or any PyTorch dependency;
- training loops, AMP, checkpoints, DDP, or schedulers;
- profiling, dashboards, or monitoring.

The package exposes only the four utility areas above. Future work is described as
a roadmap in the README, not as implemented functionality.
