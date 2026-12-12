"""Reproduce the README screenshots without launching or applying a shell."""
import argparse
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from qsgen.ui.window import MainWindow  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=Path("docs/screenshots"))
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
app = QApplication([])
window = MainWindow()
window.resize(1440, 900)
window.show()
app.processEvents()
if not window.grab().save(str(args.output / "layout.png")):
    raise SystemExit("Layout screenshot failed")
window.workspace.setCurrentIndex(2)
window.tabs.setCurrentIndex(2)
app.processEvents()
if not window.grab().save(str(args.output / "themes.png")):
    raise SystemExit("Theme screenshot failed")
window.workspace.setCurrentIndex(1)
window.tabs.setCurrentIndex(0)
window.add_starter_desktop()
window.project.desktopWidgets[1].props["initialText"] = "One place for your thoughts."
window.project.desktopWidgets[2].props["initialTasks"] = "Plan the day\nMake something useful\nTake a break"
window.select("clock")
app.processEvents()
if not window.grab().save(str(args.output / "desktop.png")):
    raise SystemExit("Desktop screenshot failed")
window.saved_snapshot = window.project.to_json()
window.close()
