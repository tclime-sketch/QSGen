"""Filesystem transactions and validation; Apply never launches a process."""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .generator import generate, write_files
from .model import Project


def _exchange(left: Path, right: Path):
    """Atomic replacement of a nonempty directory on Linux (renameat2)."""
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    if rename is None:
        raise OSError("Atomic directory replacement requires Linux renameat2")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(left), -100, os.fsencode(right), 2) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def _sync(directory: Path):
    for file in directory.iterdir():
        if file.is_dir():
            _sync(file)
            continue
        with file.open("rb") as stream:
            os.fsync(stream.fileno())
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def install(contents: dict[str, str | bytes], target: Path) -> Path | None:
    """Stage on the same filesystem, swap atomically, and retain the old folder."""
    target = target.absolute()
    if target.is_symlink() or (target.exists() and not target.is_dir()):
        raise ValueError("Destination must be a directory, not a file or symbolic link")
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{target.name}.stage-", dir=target.parent))
    backup = None
    exchanged = False
    try:
        write_files(stage, contents)
        _sync(stage)
        if target.exists():
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
            backup = target.with_name(f"{target.name}.backup-{stamp}")
            _exchange(stage, target)
            exchanged = True
            try:
                os.rename(stage, backup)
            except OSError:
                _exchange(stage, target)
                exchanged = False
                raise
        else:
            os.rename(stage, target)
        fd = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return backup
    finally:
        # Once exchanged, the stage may contain irreplaceable user files.
        if stage.exists() and not exchanged:
            shutil.rmtree(stage)


def apply(project: Project, root: Path | None = None) -> tuple[Path, Path | None]:
    if project.shellMode == "Caelestia":
        from .caelestia_runtime import preflight
        preflight(project)
    contents = generate(project)
    root = root if root is not None else Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "quickshell"
    target = root / project.name
    return target, install(contents, target)


def clean_process_environment() -> dict[str, str]:
    """Do not leak bundled Qt/Python libraries into host tools such as quickshell."""
    env = dict(os.environ)
    for key in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "QML2_IMPORT_PATH", "QML_IMPORT_PATH", "PYTHONHOME", "PYTHONPATH"):
        env.pop(key, None)
    if getattr(sys, "frozen", False) or "APPIMAGE" in env:
        original = env.pop("LD_LIBRARY_PATH_ORIG", "")
        if original:
            env["LD_LIBRARY_PATH"] = original
        else:
            env.pop("LD_LIBRARY_PATH", None)
    return env


def lint(directory: Path) -> str:
    tool = shutil.which("qmllint6") or next(
        (str(p) for p in (Path("/usr/lib/qt6/bin/qmllint"), Path("/usr/lib64/qt6/bin/qmllint")) if p.is_file()),
        shutil.which("qmllint"),
    )
    if not tool:
        return "qmllint is not installed; validation skipped."
    try:
        result = subprocess.run(
            [tool, *map(str, sorted(directory.glob("*.qml")))],
            capture_output=True, text=True, timeout=30, cwd=directory,
            env=clean_process_environment(),
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"qmllint could not finish: {error}"
    output = (result.stdout + result.stderr).strip()
    return output[:30000] or ("qmllint: no warnings." if result.returncode == 0 else f"qmllint exited {result.returncode}")
