import ctypes
import subprocess
from types import SimpleNamespace

import pytest

from mlinfra import environment

_SMI_OUTPUT = "NVIDIA-SMI 555.55\n\n| GPU  Name |\n|   0  Test GPU |\n"


@pytest.mark.parametrize(
    ("outcome", "status", "output", "detail"),
    [
        ((0, _SMI_OUTPUT), "available", _SMI_OUTPUT, ""),
        ((0, "No devices were found\n"), "no devices", "No devices were found\n", ""),
        (
            (6, "  No devices found.\n"),
            "no devices",
            "  No devices found.\n",
            "",
        ),
        (FileNotFoundError(), "command missing", "", "GPU presence unknown"),
        (PermissionError("permission denied"), "failed", "", "permission denied"),
        (
            (9, "Failed to initialize NVML: Driver/library version mismatch\n"),
            "failed",
            "Failed to initialize NVML: Driver/library version mismatch\n",
            "exit code 9",
        ),
        ((0, ""), "failed", "", "no output"),
        (
            subprocess.TimeoutExpired("nvidia-smi", 5, output=b"No devices were found\n"),
            "timeout",
            "No devices were found\n",
            "exceeded",
        ),
    ],
)
def test_nvidia_probe(monkeypatch, outcome, status, output, detail):
    def run(args, **kwargs):
        assert args == ("nvidia-smi",)
        assert 0 < kwargs["timeout"] <= 10
        assert kwargs["stdout"] == subprocess.PIPE
        assert kwargs["stderr"] == subprocess.STDOUT
        assert not kwargs.get("shell", False)
        if isinstance(outcome, Exception):
            raise outcome
        return subprocess.CompletedProcess(args, *outcome)

    monkeypatch.setattr(environment.subprocess, "run", run)

    result = environment._probe_nvidia()

    assert result.status == status
    assert result.output == output
    if detail:
        assert detail in result.detail
    else:
        assert not result.detail


@pytest.mark.parametrize(
    ("meminfo", "expected"),
    [
        ("MemTotal:  8192 kB\nMemFree:  1024 kB\nMemAvailable:  2048 kB\n", 2048 * 1024),
        ("MemAvailable:  0 kB\n", 0),
        ("MemTotal:  8192 kB\nMemFree:  1024 kB\n", None),
        ("MemAvailable:  unknown kB\n", None),
        ("MemAvailable:  2048 MB\n", None),
        ("MemAvailable:  -1 kB\n", None),
        (None, None),  # Missing procfs entry.
    ],
)
def test_linux_available_memory(tmp_path, meminfo, expected):
    path = tmp_path / "meminfo"
    if meminfo is not None:
        path.write_text(meminfo, encoding="ascii")

    assert environment._linux_available_memory(path) == expected


@pytest.mark.parametrize("success", [True, False])
def test_windows_available_memory(monkeypatch, success):
    def global_memory_status(buffer):
        memory = ctypes.cast(buffer, ctypes.POINTER(environment._MemoryStatusEx)).contents
        assert memory.dwLength == 64
        memory.ullTotalPhys = 16 * 1024**3
        memory.ullAvailPhys = 6 * 1024**3
        return int(success)

    def load_library(name):
        assert name == "kernel32"
        return SimpleNamespace(GlobalMemoryStatusEx=global_memory_status)

    monkeypatch.setattr(environment.ctypes, "WinDLL", load_library, raising=False)

    assert environment._windows_available_memory() == (6 * 1024**3 if success else None)


def test_windows_available_memory_when_api_unavailable(monkeypatch):
    def load_library(name):
        raise OSError("cannot load kernel32")

    monkeypatch.setattr(environment.ctypes, "WinDLL", load_library, raising=False)

    assert environment._windows_available_memory() is None


def test_main_prints_full_report(monkeypatch, capsys):
    def run(args, **kwargs):
        assert 0 < kwargs["timeout"] <= 10
        outputs = {("git", "--version"): "git version 2.47.0\n", ("nvidia-smi",): _SMI_OUTPUT}
        return subprocess.CompletedProcess(args, 0, outputs[args])

    monkeypatch.setattr(environment.platform, "python_version", lambda: "3.11.9")
    monkeypatch.setattr(environment.platform, "system", lambda: "TestOS")
    monkeypatch.setattr(environment.platform, "release", lambda: "1.0")
    monkeypatch.setattr(environment.sys, "executable", "test-python")
    monkeypatch.setattr(environment.os, "cpu_count", lambda: 8)
    monkeypatch.setattr(environment, "_available_memory", lambda: 4 * 1024**3)
    monkeypatch.setattr(environment.subprocess, "run", run)

    assert environment.main() == 0
    assert capsys.readouterr().out == (
        "Python: 3.11.9\n"
        "OS: TestOS 1.0\n"
        "Executable: test-python\n"
        "CPU count: 8\n"
        "Available memory: 4,294,967,296 bytes\n"
        "Git: available\n"
        "git version 2.47.0\n"
        "NVIDIA GPU: available\n" + _SMI_OUTPUT
    )


def test_main_succeeds_when_optional_probes_fail(monkeypatch, capsys):
    def run(args, **kwargs):
        if args == ("git", "--version"):
            raise FileNotFoundError
        assert args == ("nvidia-smi",)
        return subprocess.CompletedProcess(args, 1, "Driver not loaded")

    monkeypatch.setattr(environment.platform, "system", lambda: "OtherOS")
    monkeypatch.setattr(environment.platform, "release", lambda: "1.0")
    monkeypatch.setattr(environment.sys, "platform", "unsupported")
    monkeypatch.setattr(environment.os, "cpu_count", lambda: None)
    monkeypatch.setattr(environment.subprocess, "run", run)

    assert environment.main() == 0
    report = capsys.readouterr().out
    assert "CPU count: unknown\n" in report
    assert "Available memory: unknown\n" in report
    assert "Git: command missing (git executable not found)\n" in report
    assert "NVIDIA GPU: failed (exit code 1)\nDriver not loaded\n" in report
