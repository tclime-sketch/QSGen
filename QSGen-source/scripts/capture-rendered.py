"""Capture real generated QML offscreen without touching a desktop/session config."""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

from qsgen.desktop import place_widget
from qsgen.generator import generate, write_files
from qsgen.model import Project
from qsgen.services import clean_process_environment

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=Path("docs/screenshots"))
args = parser.parse_args()
app = QGuiApplication(["qsgen-render-capture", "-platform", "offscreen"])
args.output.mkdir(parents=True, exist_ok=True)
executable = shutil.which("quickshell")
if not executable:
    raise SystemExit("Install Quickshell to capture its actual QML rendering.")
with tempfile.TemporaryDirectory(prefix="qsgen-render-", dir="/tmp/opencode" if Path("/tmp/opencode").is_dir() else None) as temporary:
    directory = Path(temporary)
    project = Project(widgets=[])
    for key in ("clock", "notes", "todos", "calendar", "resources", "media"):
        place_widget(project, key)
    next(w for w in project.desktopWidgets if w.id == "notes").props["initialText"] = (
        "A few things worth keeping.\n\nMake something useful.\nLeave room for a slow morning.\n"
        "Don't forget the little details."
    )
    next(w for w in project.desktopWidgets if w.id == "todos").props["initialTasks"] = (
        "Plan a focused morning\nFinish the first draft\nTake a proper break"
    )
    output = generate(project, preview=True)
    output["shell.qml"] = output["shell.qml"].replace("    Bar {}\n", "")
    frame = output["DesktopFrame.qml"].replace("PanelWindow {", "FloatingWindow {", 1)
    frame = re.sub(r"    anchors \{[^}]*\}\n", "", frame, count=1)
    frame = re.sub(r"    (?:margins\.\w+|exclusionMode|WlrLayershell\.\w+):.*\n", "", frame)
    before, after = frame.rsplit("}", 1)
    output["DesktopFrame.qml"] = before + """
    Timer {
        interval: 4500; running: true
        onTriggered: surface.grabToImage(result => result.saveToFile(
            OUTPUT + frame.widgetId + ".png"))
    }
}
""".replace("OUTPUT", json.dumps(str(directory) + "/")) + after
    write_files(directory, output)
    runtime = directory / "runtime"
    runtime.mkdir(mode=0o700)
    env = clean_process_environment() | {
        "QT_QPA_PLATFORM": "offscreen", "QSG_RHI_BACKEND": "software",
        "XDG_RUNTIME_DIR": str(runtime), "XDG_CONFIG_HOME": str(directory / "config"),
        "XDG_CACHE_HOME": str(directory / "cache"), "XDG_DATA_HOME": str(directory / "data"),
        "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
    }
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("DISPLAY", None)
    process = subprocess.Popen([executable, "-p", str(directory)], env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        try:
            log, _ = process.communicate(timeout=6)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            log, _ = process.communicate(timeout=3)
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    if "Failed to load" in log or "TypeError:" in log:
        raise SystemExit(log)
    sheet = QImage(1220, 900, QImage.Format_ARGB32)
    sheet.fill(QColor("#111817"))
    painter = QPainter(sheet)
    painter.setRenderHint(QPainter.Antialiasing)
    for key, x, y in (("clock", 30, 30), ("notes", 30, 270), ("todos", 430, 30),
                       ("resources", 430, 480), ("calendar", 830, 30), ("media", 810, 480)):
        image = QImage(str(directory / (key + ".png")))
        if image.isNull():
            painter.end()
            raise SystemExit(f"No real render was captured for {key}.\n{log}")
        painter.drawImage(x, y, image)
    painter.setPen(QColor("#8b9b93"))
    font = QFont("Sans Serif")
    font.setPixelSize(13)
    painter.setFont(font)
    painter.drawText(QRectF(30, 840, 1160, 25), Qt.AlignLeft, "QSGen · actual Quickshell rendering · sample notes/tasks · live clock/system data")
    painter.end()
    if not sheet.save(str(args.output / "rendered-cards.png")):
        raise SystemExit("Failed to save rendered contact sheet")
print("Captured actual Quickshell card rendering.")
