"""Own exactly one temporary preview process group; never manage the user's shell."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from .generator import generate, write_files
from .model import Project
from .services import clean_process_environment


class Preview:
    def __init__(self):
        self.process: subprocess.Popen | None = None
        self.directory: Path | None = None
        self._temp = None
        self._log = None

    def start(self, project: Project):
        contents = generate(project, preview=True)
        executable = shutil.which("quickshell")
        if executable is None:
            raise RuntimeError("Quickshell is not installed. Install quickshell to use real preview.")
        if not os.environ.get("WAYLAND_DISPLAY"):
            raise RuntimeError("Real preview needs a Wayland session (WAYLAND_DISPLAY is not set).")
        self.stop()
        self._temp = tempfile.TemporaryDirectory(prefix="qsgen-preview-")
        self.directory = Path(self._temp.name)
        try:
            write_files(self.directory, contents)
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
