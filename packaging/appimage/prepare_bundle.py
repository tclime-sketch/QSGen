"""Prune an unused TIFF importer, then verify the required bundled resources."""
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
# Qt's optional TIFF importer can depend on libtiff.so.5, which is not present
# on newer hosts. QSGen never opens TIFF images; do not ship a broken importer
# or bundle an obsolete TIFF ABI solely for an unused format.
for plugin in root.rglob("libqtiff.so"):
    if "caelestia-runtime" not in plugin.parts:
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
    "desktop-appearances.json",
    "shell.qml.j2",
    "ShadowBridge.qml.j2",
    "ShadowWidgets.qml.j2",
    "ProjectSettings.qml.j2",
    "qsgen.svg",
    "chevron.svg",
    "RobotoFlex.ttf",
    "RobotoFlex-OFL.txt",
):
    if not list(root.rglob(pattern)):
        raise SystemExit(f"Missing bundled dependency: {pattern}")
print("Python, schema, templates, Qt Widgets, XCB and Wayland plugins present.")
catalogs = list(root.rglob("desktop-styles.json"))
if not catalogs:
    raise SystemExit("Missing desktop style catalog")
for catalog in catalogs:
    package = catalog.parent.parent
    upstream = package / "DarkShadowShell"
    for folder in (upstream, package / "ShadowSettings"):
        for path, digest in json.loads((folder / "source.json").read_text())["sha256"].items():
            if hashlib.sha256((folder / path).read_bytes()).hexdigest() != digest:
                raise SystemExit(f"DarkShadowShell file differs from upstream: {path}")
    if len(list((upstream / "previews").glob("*.png"))) != 45:
        raise SystemExit("Missing DarkShadowShell preview captures")
    caelestia = json.loads((package/"caelestia-source.json").read_text())
    for path, info in caelestia["files"].items():
        if hashlib.sha256((package/"Caelestia"/path).read_bytes()).hexdigest() != info["sha256"]:
            raise SystemExit("Caelestia source differs from upstream: "+path)
    runtime = package/"caelestia-runtime"
    if runtime.exists():
        manifest = json.loads((runtime/"runtime-manifest.json").read_text())
        for path, digest in manifest["files"].items():
            if hashlib.sha256((runtime/path).read_bytes()).hexdigest() != digest:
                raise SystemExit("Private Caelestia runtime file differs from its manifest: "+path)
        helper = runtime/"offscreen"
        if not (helper/"bin/labwc").is_file():
            raise SystemExit("Missing offscreen Caelestia rendering parent")
        if not (helper/"bin/qsgen-capture").is_file():
            raise SystemExit("Missing persistent scene-capture helper")
        for path, digest in json.loads((helper/"offscreen-manifest.json").read_text())["files"].items():
            if hashlib.sha256((helper/path).read_bytes()).hexdigest() != digest:
                raise SystemExit("Offscreen renderer file differs from its manifest: "+path)
    for key, styles in json.loads(catalog.read_text()).items():
        for style in styles:
            path = package / "templates/desktop" / key / (style["id"] + ".qml.j2")
            if not path.is_file():
                raise SystemExit(f"Missing desktop style template: {path}")
print("All desktop style folders and templates are bundled.")
