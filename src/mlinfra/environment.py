"""Report local machine and command availability without third-party dependencies."""

import ctypes
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

_COMMAND_TIMEOUT_SECONDS = 5
_MEMINFO_PATH = Path("/proc/meminfo")
_NO_GPU_MESSAGES = {"no devices were found", "no devices found"}


class _Status(StrEnum):
    AVAILABLE = "available"
    MISSING = "command missing"
    NO_DEVICES = "no devices"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass(frozen=True)
class _Probe:
    status: _Status
    output: str = ""
    detail: str = ""


class _MemoryStatusEx(ctypes.Structure):
    # MEMORYSTATUSEX uses 32-bit DWORDs followed by 64-bit DWORDLONGs.
    _fields_ = [
        ("dwLength", ctypes.c_uint32),
        ("dwMemoryLoad", ctypes.c_uint32),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("ullAvailExtendedVirtual", ctypes.c_uint64),
    ]


def _windows_available_memory() -> int | None:
    memory = _MemoryStatusEx()
    memory.dwLength = ctypes.sizeof(memory)
    try:
        query = ctypes.WinDLL("kernel32").GlobalMemoryStatusEx
        query.argtypes = [ctypes.POINTER(_MemoryStatusEx)]
        query.restype = ctypes.c_int  # Win32 BOOL
        if query(ctypes.byref(memory)):
            return memory.ullAvailPhys
    except (AttributeError, OSError):
        pass
    return None


def _linux_available_memory(path: Path) -> int | None:
    try:
        for line in path.read_text(encoding="ascii").splitlines():
            name, _, value = line.partition(":")
            if name != "MemAvailable":
                continue
            fields = value.split()
            if len(fields) != 2 or fields[1] != "kB":
                return None
            kibibytes = int(fields[0])
            return kibibytes * 1024 if kibibytes >= 0 else None
    except (OSError, ValueError):
        pass
    return None


def _available_memory() -> int | None:
    if sys.platform == "win32":
        return _windows_available_memory()
    if sys.platform == "linux":
        return _linux_available_memory(_MEMINFO_PATH)
    return None


def _run_command(*args: str) -> _Probe:
    try:
        completed = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            timeout=_COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except FileNotFoundError:
        return _Probe(_Status.MISSING, detail=f"{args[0]} executable not found")
    except subprocess.TimeoutExpired as exc:
        output = exc.output or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        return _Probe(_Status.TIMEOUT, output, f"exceeded {_COMMAND_TIMEOUT_SECONDS}s")
    except OSError as exc:
        return _Probe(_Status.FAILED, detail=str(exc))

    if completed.returncode != 0:
        return _Probe(_Status.FAILED, completed.stdout, f"exit code {completed.returncode}")
    if not completed.stdout.strip():
        return _Probe(_Status.FAILED, completed.stdout, "no output")
    return _Probe(_Status.AVAILABLE, completed.stdout)


def _probe_nvidia() -> _Probe:
    result = _run_command("nvidia-smi")
    if result.status in (_Status.AVAILABLE, _Status.FAILED) and any(
        line.strip().casefold().rstrip(".") in _NO_GPU_MESSAGES
        for line in result.output.splitlines()
    ):
        return _Probe(_Status.NO_DEVICES, result.output)
    if result.status == _Status.MISSING:
        return _Probe(_Status.MISSING, detail=f"{result.detail}; GPU presence unknown")
    return result


def _print_probe(label: str, result: _Probe) -> None:
    detail = f" ({result.detail})" if result.detail else ""
    print(f"{label}: {result.status}{detail}")
    if result.output:
        print(result.output, end="" if result.output.endswith("\n") else "\n")


def main() -> int:
    """Print a diagnostics report; optional probe failures do not fail the report."""
    print(f"Python: {platform.python_version()}")
    system = platform.system()
    # Windows 11 can still report release "10"; show the version/build instead.
    os_version = platform.version() if system == "Windows" else platform.release()
    print(f"OS: {system} {os_version}".rstrip())
    print(f"Executable: {sys.executable}")
    cpu_count = os.cpu_count()
    print(f"CPU count: {cpu_count if cpu_count is not None else 'unknown'}")
    memory = _available_memory()
    print(f"Available memory: {f'{memory:,} bytes' if memory is not None else 'unknown'}")
    _print_probe("Git", _run_command("git", "--version"))
    _print_probe("NVIDIA GPU", _probe_nvidia())
    return 0
