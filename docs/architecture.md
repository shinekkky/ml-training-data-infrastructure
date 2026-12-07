# Batch 0 architecture

## Package boundaries

| Component | Responsibility |
| --- | --- |
| `mlinfra.cli` | `argparse` entry point; dispatches environment and configuration commands. |
| `mlinfra.config` | Reads UTF-8 YAML via `yaml.safe_load`; rejects empty documents, empty mappings, and non-mapping roots. |
| `mlinfra.utils.paths` | Discovers the project root, normalizes paths, and creates directories. |
| `mlinfra.logging` | Configures timestamped console and optional UTF-8 file logs using the standard library. |
| `mlinfra.environment` | Reports platform information and probes optional Git and NVIDIA tools without requiring either. |

The `src/` layout requires installation before running the CLI or the standalone
script. Hatchling uses an import hook for editable installs so that non-ASCII checkout
paths are not read from a `.pth` file using the Windows locale encoding. PyYAML is the
only regular-install dependency; Hatchling adds `editables` for editable installs.
The wheel ships `src/mlinfra/default.yaml` so the CLI works outside a checkout. When
changing `configs/default.yaml`, update the packaged copy too; a test compares the
parsed defaults.

## Paths and configuration

1. `get_project_root()` checks the working directory and its ancestors for both
   `pyproject.toml` and `src/mlinfra/__init__.py`. The closest match wins.
2. Otherwise, running from an editable install uses the checkout containing the source
   module, identified by the same markers and a module located under its `src/`.
3. An installed wheel outside a checkout falls back to the current working directory.

Relative arguments to the file helpers are anchored at that root, not at the caller's
source file. Absolute paths are normalized without rebasing. `~` is expanded, but
Windows drive-relative and rooted-without-drive inputs are rejected. Paths are not
sandboxed; explicit absolute paths and parent traversals are allowed. Configuration
values are returned as YAML data; no path-valued keys are inferred or rewritten.

`load_config(path)` preserves filesystem errors such as `FileNotFoundError` and raises
`ConfigError` for content errors. `load_default_config()` prefers `configs/default.yaml`
under the resolved root when present and otherwise uses the packaged resource. An
explicit `--config` never falls back to a different file if the input is missing.

## Logging and CLI behavior

Applications call `setup_logging()` at startup. Reconfiguration replaces and closes
only `mlinfra`-managed handlers; other handlers remain registered. Relative log paths
use the same path resolution rules, and missing parent directories are created. Use
`logger.exception(...)` or `exc_info=True` to include tracebacks.

| Exit code | Meaning |
| --- | --- |
| `0` | Help/version shown, YAML validated, or environment report delivered. |
| `1` | Configuration file could not be read or validated. |
| `2` | Invalid CLI syntax (reported by `argparse`). |

Environment reporting is informational, not a readiness gate. It distinguishes a
missing NVIDIA tool, an explicit report of no devices, and a failed probe. Available
system memory is reported when detectable; container diagnostics may reflect the
host rather than container quotas.

## Deferred work

Dataset metadata, storage adapters, high-performance loading, profiling, PyTorch
training, and distributed execution are future work. No placeholder business modules
or dependencies for those capabilities are included in Batch 0.
