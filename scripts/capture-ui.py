"""Reproduce the README screenshots without launching or applying a shell."""
import argparse
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QAbstractItemView, QApplication  # noqa: E402

from qsgen.ui.window import MainWindow  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=Path("docs/screenshots"))
parser.add_argument("--tone",choices=("Light","Dark"),default="Light")
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
app = QApplication([])
window = MainWindow()
window.set_project("materialTone",args.tone)
window.resize(1440, 900)
window.show()
app.processEvents()
QTest.qWait(900)
suffix="-dark" if args.tone=="Dark" else ""
if not window.grab().save(str(args.output / ("layout"+suffix+".png"))):
    raise SystemExit("Layout screenshot failed")
window.workspace.setCurrentIndex(2)
window.tabs.setCurrentIndex(2)
app.processEvents()
QTest.qWait(900)
if not window.grab().save(str(args.output / ("themes"+suffix+".png"))):
    raise SystemExit("Theme screenshot failed")
window.workspace.setCurrentIndex(1)
window.tabs.setCurrentIndex(0)
window.add_starter_desktop()
window.project.desktopWidgets[1].props["initialText"] = "One place for your thoughts."
window.project.desktopWidgets[2].props["initialTasks"] = "Plan the day\nMake something useful\nTake a break"
window.select("clock")
window.choose_desktop_appearance("clock", "sidebar")
window.choose_desktop_appearance("notes", "stacked")
window.choose_desktop_appearance("todos", "terminal")
window.select("clock")
app.processEvents()
QTest.qWait(1100)
if not window.grab().save(str(args.output / ("desktop"+suffix+".png"))):
    raise SystemExit("Desktop screenshot failed")
# A separate, explicitly illustrated lyric-editing scene; no user project is loaded.
window.project.desktopWidgets.clear()
window.project.desktopWidth=1280
window.project.desktopHeight=720
window.place_desktop("lyrics")
window.choose_desktop_appearance("lyrics","ledger")
window.set_desktop_geometry("lyrics",230,125,820,470)
window.refresh()
app.processEvents()
window.desktop_library.tree.scrollToItem(window.desktop_library.tree.currentItem(),QAbstractItemView.PositionAtCenter)
QTest.qWait(1100)
if not window.grab().save(str(args.output / ("lyrics-editor"+suffix+".png"))):
    raise SystemExit("Lyric editor screenshot failed")
window.saved_snapshot = window.project.to_json()
window.close()
from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402

QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
