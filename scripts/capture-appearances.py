"""Capture real surface presets over a sample backdrop; no user config."""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import QRectF
from PySide6.QtGui import QGuiApplication, QImage, QPainter

from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.generator import generate, write_files
from qsgen.model import DESKTOP, WIDGETS, DesktopWidget, Project
from qsgen.services import clean_process_environment
from qsgen.themes import use_theme
from qsgen.ui.preview import wallpaper

app = QGuiApplication(["qsgen-appearance-capture", "-platform", "offscreen"])
parser = argparse.ArgumentParser()
parser.add_argument("--widget", choices=DESKTOP, default="clock")
parser.add_argument("--light", action="store_true")
parser.add_argument("--new-only", action="store_true")
args = parser.parse_args()
executable = shutil.which("quickshell")
if not executable:
    raise SystemExit("Install Quickshell to capture actual appearance rendering.")
project = Project(widgets=[], desktopWidgets=[DesktopWidget(args.widget)])
if args.light:
    use_theme(project, "paper")
card = project.desktopWidgets[0]
if args.widget == "todos":
    card.props["initialTasks"] = "Plan the day\nMake something useful\nTake a break"
elif args.widget == "notes":
    card.props["initialText"] = "A thought worth keeping.\n\nLeave room for what matters."
component = "Desktop" + WIDGETS[args.widget]["component"][6:]
presets = dict(list(DESKTOP_APPEARANCES.items())[15:]) if args.new_only else DESKTOP_APPEARANCES
with tempfile.TemporaryDirectory(prefix="qsgen-appearance-", dir="/tmp/opencode") as temporary:
    root = Path(temporary)
    output = generate(project, preview=True)
    frame = output["DesktopFrame.qml"].replace("PanelWindow {", "FloatingWindow {", 1)
    frame = re.sub(r"    anchors \{[^}]*\}\n", "", frame, count=1)
    frame = re.sub(r"    (?:margins\.\w+|exclusionMode|WlrLayershell\.\w+):.*\n", "", frame)
    before, tail = frame.rsplit("}", 1)
    output["DesktopFrame.qml"] = before + """
    Timer {
        interval: 1200; running: true
        onTriggered: surface.grabToImage(result => result.saveToFile(OUTPUT + frame.appearanceName + ".png"))
    }
}
""".replace("OUTPUT", json.dumps(str(root) + "/")) + tail
    shell = ["import QtQuick", "import Quickshell", "ShellRoot {"]
    for key, preset in presets.items():
        shell.append(f"""
    DesktopFrame {{
        widgetId: {json.dumps(args.widget)}
        cardTitle: {json.dumps(preset["label"])}
        appearanceName: {json.dumps(key)}
        initialWidth: {card.width}; initialHeight: {card.height}
        minimumWidth: {DESKTOP[args.widget]["minWidth"]}; minimumHeight: {DESKTOP[args.widget]["minHeight"]}
        bodyComponent: Component {{ {component} {{}} }}
    }}
""")
    shell.append("}")
    output["shell.qml"] = "\n".join(shell)
    write_files(root, output)
    runtime = root / "runtime"
    runtime.mkdir(mode=0o700)
    env = clean_process_environment() | {
        "QT_QPA_PLATFORM": "offscreen", "QSG_RHI_BACKEND": "software",
        "XDG_RUNTIME_DIR": str(runtime), "XDG_CONFIG_HOME": str(root / "config"),
        "XDG_CACHE_HOME": str(root / "cache"), "XDG_DATA_HOME": str(root / "data"),
        "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
    }
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("DISPLAY", None)
    process = subprocess.Popen([executable, "-p", str(root)], env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        try:
            log, _ = process.communicate(timeout=4)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            log, _ = process.communicate(timeout=3)
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    if "Failed to load" in log or "Error:" in log:
        raise SystemExit(log)
    sheet = QImage((card.width+20)*3+20, (card.height+20)*((len(presets)+2)//3)+20, QImage.Format_ARGB32)
    painter = QPainter(sheet)
    painter.setRenderHint(QPainter.Antialiasing)
    wallpaper(painter, QRectF(0, 0, sheet.width(), sheet.height()), project.colors, 0)
    for index, key in enumerate(presets):
        image = QImage(str(root / (key + ".png")))
        if image.isNull():
            painter.end()
            raise SystemExit(f"Missing render for {key}.\n{log}")
        painter.drawImage(20 + index % 3 * (card.width+20), 20 + index // 3 * (card.height+20), image)
    painter.end()
    suffix = (f"-{args.widget}" if args.widget != "clock" else "") + ("-light" if args.light else "") + ("-new" if args.new_only else "")
    destination = Path(f"docs/screenshots/appearance-presets{suffix}.png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not sheet.save(str(destination)):
        raise SystemExit("Failed to save appearance contact sheet")
print(f"Captured {len(presets)} real appearance presets over a sample background.")
