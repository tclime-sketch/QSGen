"""Own exactly one temporary preview process group; never manage the user's shell."""

from __future__ import annotations

import json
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
        self._contents = None
        self._mode = None
        self._scene_size = None
        self._structure = None
        self._placement_token = None

    def update_geometry(self, project, override=None):
        if (self._mode != "Caelestia" or self.directory is None
                or self.process is None or self.process.poll() is not None):
            return False
        from .caelestia_live import geometry
        cards = geometry(project)
        if override:
            key, x,y,w,h = override
            if key not in cards:
                return False
            cards[key].update(x=x,y=y,width=w,height=h)
            card = next(c for c in project.desktopWidgets if c.key == key)
            if "scale" in cards[key]:
                from .shadow import natural_size
                nw,nh = natural_size(card)
                cards[key]["scale"] = min(w/nw,h/nh)
        packet = json.dumps(dict(token=self._placement_token,cards=cards))
        path = self.directory/"editor-placement.tmp"
        path.write_text(packet)
        path.replace(self.directory/"editor-placement.json")
        return True

    def start(self, project: Project):
        project.validate()
        from .caelestia_live import adapters, structure
        state = (structure(project),self.playback)
        if self._structure == state and self.update_geometry(project):
            return
        contents = generate(project, preview=True, preview_playback=self.playback)
        if project.shellMode == "Caelestia":
            token = adapters(contents,project)
        else:
            token = None
        if (project.shellMode == "Caelestia" and self._mode == "Caelestia"
                and self.process is not None and self.process.poll() is None
                and self.directory is not None and self._project_name == project.name
                and self._scene_size == (project.desktopWidth, project.desktopHeight)):
            # Keep the owned compositor, bus and widget stores alive. Quickshell
            # reloads the generated QML; unchanged upstream files stay untouched.
            for name, value in contents.items():
                if self._contents.get(name) == value:
                    continue
                path = self.directory/name
                path.parent.mkdir(parents=True, exist_ok=True)
                temporary = path.with_name(path.name+".qsgen-tmp")
                temporary.write_bytes(value if isinstance(value, bytes) else value.encode())
                temporary.replace(path)
            self._contents = contents
            self._structure = state
            self._placement_token = token
            return
        executable = shutil.which("quickshell")
        if executable is None and project.shellMode != "Caelestia":
            raise RuntimeError("Quickshell is not installed. Install quickshell to use real preview.")
        if not os.environ.get("WAYLAND_DISPLAY") and project.shellMode != "Caelestia":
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
            self._contents = contents
            self._mode = project.shellMode
            self._scene_size = (project.desktopWidth, project.desktopHeight)
            self._structure = state
            self._placement_token = token
            self._log = (self.directory / "preview.log").open("w+")
            args, env = [executable, "-p", str(self.directory)], clean_process_environment()
            if project.shellMode == "Caelestia":
                from .caelestia_preview import command
                args, env = command(self.directory, project, capture=True, frame_format="shared")
            self.process = subprocess.Popen(
                args,
                stdout=self._log, stderr=subprocess.STDOUT,
                start_new_session=True, env=env,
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
            output = stream.read()
        shell_log = self.directory/"preview-shell.log"
        if shell_log.is_file():
            with shell_log.open() as stream:
                stream.seek(0, 2)
                stream.seek(max(0, stream.tell()-20000))
                output += "\n"+stream.read()
        return output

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
        self._contents = None
        self._mode = None
        self._scene_size = None
        self._structure = self._placement_token = None
