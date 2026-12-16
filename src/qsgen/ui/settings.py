"""Own a single external Settings window for this editor, separate from preview."""
import json
import os
import shutil
import tempfile
from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QProcess, QProcessEnvironment, Signal

from ..generator import write_files
from ..model import Project
from ..services import clean_process_environment
from ..settings import project_settings


class SettingsWindow(QObject):
    discarded = Signal()
    failed = Signal(str)

    def __init__(self, parent):
        super().__init__(parent)
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.error)
        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self.receive)
        self.temp = None

    def open(self, project, **options):
        if self.temp:
            return
        exe = shutil.which("quickshell")
        if not exe or not os.environ.get("WAYLAND_DISPLAY"):
            self.failed.emit("Settings needs Quickshell in a Wayland session.")
            return
        try:
            self.original = Project.from_json(project.to_json())
            self.revision = 0
            self.kept = False
            self.temp = tempfile.TemporaryDirectory(prefix="qsgen-settings-")
            contents = project_settings(self.original, **options)
            contents["response.json"] = '{"seq":-1}'
            write_files(Path(self.temp.name), contents)
            if not self.watcher.addPath(self.temp.name):
                raise OSError("Could not watch the private Settings directory")
            env = QProcessEnvironment()
            for name, value in clean_process_environment().items():
                env.insert(name, value)
            self.process.setProcessEnvironment(env)
            self.process.start(exe, ["-n", "-p", self.temp.name])
        except (OSError, ValueError) as error:
            self.stop()
            self.failed.emit(str(error))

    def receive(self, directory):
        # FileView uses atomic replacement. Watch its parent, not an inode
        # that is gone after the first change. Each message is a full draft.
        if not self.temp or directory != self.temp.name or self.kept:
            return
        path = Path(directory)/"changes.json"
        if not path.is_file() or path.is_symlink():
            return
        try:
            packet = json.loads(path.read_text())
            if not isinstance(packet, dict) or type(packet.get("seq")) is not int:
                raise ValueError("Invalid Settings message")
            if packet["seq"] <= self.revision:
                return
            self.revision = packet["seq"]
            error = ""
            geometry = {}
            try:
                if type(packet.get("keep")) is not bool or not isinstance(packet.get("changes"), dict):
                    raise ValueError("Invalid Settings changes")
                geometry = self.parent().use_settings(self.original, packet["changes"], keep=packet["keep"])
                self.kept = packet["keep"]
            except (ValueError, OSError, TypeError) as exc:
                error = str(exc)
            response = path.with_name("response.tmp")
            response.write_text(json.dumps(dict(seq=self.revision, kept=self.kept, error=error, geometry=geometry)))
            response.replace(path.with_name("response.json"))
        except (ValueError, OSError) as exc:
            self.failed.emit(str(exc))

    def error(self, reason):
        if reason == QProcess.FailedToStart:
            self.stop()
            self.failed.emit(self.process.errorString())

    def finished(self, code, status):
        if not self.temp:
            return
        log = bytes(self.process.readAll()).decode(errors="replace")
        self.stop()
        if code or status == QProcess.CrashExit:
            self.failed.emit("Settings closed unexpectedly.\n" + log[-1500:])

    def stop(self):
        temp, self.temp = self.temp, None
        if self.process.state() != QProcess.NotRunning:
            self.process.terminate()
            if not self.process.waitForFinished(1500):
                self.process.kill()
                self.process.waitForFinished(1500)
        if temp:
            self.watcher.removePath(temp.name)
            temp.cleanup()
            if not self.kept:
                self.discarded.emit()
