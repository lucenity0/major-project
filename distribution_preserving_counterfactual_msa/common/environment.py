"""Capture the hardware and software state a run executed under (stored in each run's meta.json)."""
from __future__ import annotations

import platform
import re
import subprocess
import sys
from collections.abc import Iterable
from importlib import metadata
from pathlib import Path
from typing import Any

import torch

from .paths import ENVIRONMENT_FILE, OUTPUT_KINDS, PROJECT_ROOT, REPO_ROOT

FINGERPRINT_SCRIPT = REPO_ROOT / "scripts" / "machine_fingerprint.py"
KEY_PACKAGES = ("numpy", "scipy", "pandas", "scikit-learn", "torch", "PyYAML", "matplotlib", "tqdm")
_FINGERPRINT_LINE = re.compile(r"^Machine fingerprint:\s*([0-9a-f]{16})\s*$", re.MULTILINE)


def _run(cmd: list[str]) -> str | None:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=REPO_ROOT)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def machine_fingerprint() -> str | None:
    """This machine's fingerprint, from the repo's scripts/machine_fingerprint.py (the single source,
    the same call /run-prompt makes)."""
    return _run([sys.executable, str(FINGERPRINT_SCRIPT), "--short"])


def recorded_fingerprint(path: Path = ENVIRONMENT_FILE) -> str | None:
    """The fingerprint P00 recorded in ENVIRONMENT.md, or None if the file or line is missing."""
    try:
        match = _FINGERPRINT_LINE.search(path.read_text(encoding="utf-8"))
    except OSError:
        return None
    return match.group(1) if match else None


def git_state() -> dict[str, Any]:
    """Commit, branch and uncommitted changes to the project's code, configs and docs.

    Run outputs (logs/, results/, figures/) are excluded, so a run that follows another run is not
    reported as dirty just because the earlier run wrote its outputs.
    """
    commit = _run(["git", "rev-parse", "HEAD"])
    status = None
    if commit is not None:
        excludes = [f":(exclude){PROJECT_ROOT.name}/{kind}" for kind in OUTPUT_KINDS]
        status = _run(["git", "status", "--porcelain", "--untracked-files=all", "--", PROJECT_ROOT.name, *excludes])
    changed = [line.strip() for line in status.splitlines()] if status else []
    return {
        "commit": commit,
        "branch": _run(["git", "branch", "--show-current"]) if commit else None,
        "dirty": None if status is None else bool(changed),
        "changed_files": changed[:50],
    }


def package_versions(names: Iterable[str] = KEY_PACKAGES) -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for name in names:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def resolve_device(name: str) -> torch.device:
    """'auto' -> cuda if available, else cpu. Asking for cuda without a GPU is an error, not a fallback."""
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError(f"config asks for device {name!r} but torch.cuda.is_available() is False")
    return device


def torch_info() -> dict[str, Any]:
    info: dict[str, Any] = {
        "version": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
        "cuda_runtime": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version() if torch.backends.cudnn.is_available() else None,
    }
    if info["cuda_available"]:
        info["gpu"] = torch.cuda.get_device_name(0)
        info["gpu_capability"] = ".".join(map(str, torch.cuda.get_device_capability(0)))
    return info


def snapshot(
    fingerprint: str | None = None,
    recorded: str | None = None,
    git: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Everything needed to say where and with what a run executed."""
    return {
        "python": platform.python_version(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "machine_fingerprint": fingerprint if fingerprint is not None else machine_fingerprint(),
        "recorded_fingerprint": recorded if recorded is not None else recorded_fingerprint(),
        "git": git if git is not None else git_state(),
        "torch": torch_info(),
        "packages": package_versions(),
        "argv": sys.argv,
    }
