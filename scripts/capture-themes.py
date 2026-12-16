"""Assemble actual Quickshell theme-test captures; never touches user config.

First run:
  pytest -q tests/test_quickshell_runtime.py -k theme_renders_real_symbols \
      --basetemp=/tmp/opencode/qsgen-theme-renders
Then:
  python scripts/capture-themes.py --renders /tmp/opencode/qsgen-theme-renders --new-only
"""
import argparse
import json
import math
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

from qsgen.themes import THEMES

parser = argparse.ArgumentParser()
parser.add_argument("--renders", type=Path, required=True, help="Completed theme runtime-test directory")
parser.add_argument("--output", type=Path, default=Path("docs/screenshots"))
parser.add_argument("--new-only", action="store_true", help="Only the 24 themes added in 0.12")
parser.add_argument("--wallhaven", action="store_true", help="Only the eight Wallhaven-inspired palettes")
args = parser.parse_args()
app = QGuiApplication(["qsgen-theme-capture", "-platform", "offscreen"])
selected = {key: theme for key, theme in THEMES.items() if key.startswith("wallhaven-")} if args.wallhaven else dict(list(THEMES.items())[14:38]) if args.new_only else THEMES
captures = {}
for path in args.renders.rglob("bar.png"):
    project = path.parent / "qsgen-project.json"
    if project.is_file():
        theme_id = json.loads(project.read_text()).get("theme")
        if theme_id in selected:
            captures[theme_id] = path.parent
missing = selected.keys() - captures.keys()
if missing:
    raise SystemExit("Missing real theme renders: " + ", ".join(sorted(missing)))
args.output.mkdir(parents=True, exist_ok=True)
for tone in ("dark", "light"):
    themes = [(key, theme) for key, theme in selected.items()
              if (QColor(theme["colors"]["background"]).lightnessF() > .6) == (tone == "light")]
    sheet = QImage(1808, math.ceil(len(themes)/3)*414+20, QImage.Format_ARGB32)
    sheet.fill(QColor("#121717"))
    painter = QPainter(sheet)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    try:
        for index, (key, theme) in enumerate(themes):
            x, y = 20 + index % 3 * 596, 20 + index // 3 * 414
            colors = theme["colors"]
            painter.fillRect(QRectF(x, y, 576, 394), QColor(colors["background"]))
            painter.setPen(QColor(colors["foreground"]))
            font = QFont("Sans Serif")
            font.setPixelSize(18)
            font.setWeight(QFont.DemiBold)
            painter.setFont(font)
            painter.drawText(QRectF(x+16, y+10, 544, 28), Qt.AlignLeft | Qt.AlignVCenter, theme["label"])
            font.setPixelSize(11)
            font.setWeight(QFont.Normal)
            painter.setFont(font)
            painter.setPen(QColor(colors["muted"]))
            painter.drawText(QRectF(x+16, y+39, 544, 20), Qt.AlignLeft, f'{tone.title()} · {theme["barStyle"]} · actual Quickshell rendering')
            for name, rect in (
                ("bar.png", QRectF(x+16, y+70, 544, theme["height"]*544/1280)),
                ("desktop-clock.png", QRectF(x+16, y+112, 240, 150)),
                ("desktop-notes.png", QRectF(x+16, y+274, 104, 104)),
                ("desktop-todos.png", QRectF(x+290, y+108, 240, 270)),
            ):
                image = QImage(str(captures[key] / name))
                if image.isNull():
                    raise SystemExit(f"Missing theme capture: {key}/{name}")
                painter.drawImage(rect, image)
            for i, role in enumerate(("background", "foreground", "accent", "muted")):
                painter.fillRect(QRectF(x+140+i*27, y+290, 22, 22), QColor(colors[role]))
    finally:
        painter.end()
    filename = ("theme-wallhaven" if args.wallhaven else "theme-expansion" if args.new_only else "theme-palettes") + f"-{tone}.png"
    if not sheet.save(str(args.output / filename)):
        raise SystemExit("Could not save " + filename)
print(f"Assembled {len(selected)} actual bar/desktop theme renders into dark and light contact sheets.")
