"""Command-line entry point for ML training data infrastructure utilities."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__, environment
from .config import ConfigError, load_config, load_default_config
from .utils.paths import resolve_project_path


def _validate_config(args: argparse.Namespace) -> int:
    try:
        if args.config is None:
            load_default_config()
            label = "default configuration"
        else:
            path = resolve_project_path(args.config)
            load_config(path)
            label = str(path)
    except (OSError, ValueError) as exc:
        message = "" if isinstance(exc, ConfigError) else "Could not read configuration: "
        print(f"{message}{exc}", file=sys.stderr)
        return 1
    print(f"Valid configuration: {label}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Parse arguments and return the selected command's exit code."""
    parser = argparse.ArgumentParser(prog="mlinfra", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("env", help="report local environment diagnostics")
    config = commands.add_parser("config", help="work with YAML configuration")
    config_subcommands = config.add_subparsers(dest="config_command", required=True)
    validate = config_subcommands.add_parser("validate", help="validate a YAML mapping")
    validate.add_argument("--config", type=Path, help="YAML file (defaults to project config)")

    args = parser.parse_args(argv)
    if args.command == "env":
        return environment.main()
    return _validate_config(args)


if __name__ == "__main__":
    raise SystemExit(main())
