"""Own exactly one temporary preview process group; never manage the user's shell."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from .generator import generate, write_files
from .model import INSTANCE_SLOTS, Project
from .services import clean_process_environment


class Preview:
    def __init__(self):
        self.process: subprocess.Popen | None = None
        self.directory: Path | None = None
        self._temp = None
        self._log = None
        self._project_name = None
        self.playback = False

    def start(self, project: Project):
        contents = generate(project, preview=True, preview_playback=self.playback)
        executable = shutil.which("quickshell")
        if executable is None:
            raise RuntimeError("Quickshell is not installed. Install quickshell to use real preview.")
        if not os.environ.get("WAYLAND_DISPLAY"):
            raise RuntimeError("Real preview needs a Wayland session (WAYLAND_DISPLAY is not set).")
        # Editor edits restart the process. Keep explicitly saved scratch data
        # within this preview session, never reading the user's data directory.
        scratch = {}
        if self.directory and self._project_name == project.name:
            names = [f"{prefix}{kind}{'' if slot==1 else f'_{slot}'}.json"
                     for prefix in ("", "desktop-", "controlcenter-")
                     for kind in ("notes", "todos") for slot in INSTANCE_SLOTS]
            for slot in INSTANCE_SLOTS:
                suffix = "" if slot == 1 else f"_{slot}"
                names.extend([f"darkshadow/dssNotes{suffix}/note.txt",
                              f"darkshadow/dssTodo{suffix}/.config/rice/todo.json",
                              f"darkshadow/dssFocus{suffix}/minutes"])
            for name in names:
                path = self.directory / name
                if path.is_file() and path.resolve() == path.absolute() and path.stat().st_size <= 1024 * 1024:
                    scratch[name] = path.read_bytes()
        self.stop()
        self._temp = tempfile.TemporaryDirectory(prefix="qsgen-preview-")
        self.directory = Path(self._temp.name)
        try:
            write_files(self.directory, contents)
            write_files(self.directory, scratch)
            self._project_name = project.name
            self._log = (self.directory / "preview.log").open("w+")
            self.process = subprocess.Popen(
                [executable, "-p", str(self.directory)],
                stdout=self._log, stderr=subprocess.STDOUT,
                start_new_session=True, env=clean_process_environment(),
            )
        except Exception:
            self.stop()
            raise

    def log(self) -> str:
        if self._log is None:
            return ""
        self._log.flush()
        with (self.directory / "preview.log").open() as stream:
            stream.seek(0, 2)
            size = stream.tell()
            stream.seek(max(0, size - 20000))
            return stream.read()

    def stop(self):
        if self.process is not None:
            # Kill the group even if its leader already exited.
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
                try:
                    self.process.wait(timeout=1.5)
                except subprocess.TimeoutExpired:
                    pass
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                self.process.wait(timeout=2)
            except ProcessLookupError:
                self.process.wait()
            finally:
                self.process = None
        if self._log:
            self._log.close()
            self._log = None
        if self._temp:
            self._temp.cleanup()
            self._temp = None
        self.directory = None
        self._project_name = None
