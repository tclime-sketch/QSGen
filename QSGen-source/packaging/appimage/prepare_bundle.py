"""Prune an unused TIFF importer, then verify the required bundled resources."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
# Qt's optional TIFF importer can depend on libtiff.so.5, which is not present
# on newer hosts. QSGen never opens TIFF images; do not ship a broken importer
# or bundle an obsolete TIFF ABI solely for an unused format.
for plugin in root.rglob("libqtiff.so"):
    plugin.unlink()
for pattern in (
    "libpython*.so*",
    "libQt6Core.so*",
    "libQt6Gui.so*",
    "libQt6Widgets.so*",
    "libqxcb.so",
    "libqwayland*.so",
    "widgets.json",
    "themes.json",
    "desktop.json",
    "shell.qml.j2",
    "chevron.svg",
):
    if not list(root.rglob(pattern)):
        raise SystemExit(f"Missing bundled dependency: {pattern}")
print("Python, schema, templates, Qt Widgets, XCB and Wayland plugins present.")
