#!/usr/bin/env bash
# Run from the repository root with its Python environment activated.
set -euo pipefail
test "$(uname -m)" = x86_64
python -m PyInstaller --noconfirm --clean --onedir --name qsgen \
    --collect-data qsgen --exclude-module PySide6.QtQml \
    --exclude-module PySide6.QtQuick --exclude-module tkinter \
    packaging/appimage/entry.py

# PyInstaller's official PySide6 hooks deploy the matching Python interpreter,
# Qt libraries, platform plugins (xcb + Wayland), image plugins and their ELF
# dependencies. Do NOT layer linuxdeploy's system Qt over the wheel's Qt.
python packaging/appimage/prepare_bundle.py dist/qsgen

# A fresh, uniquely named AppDir avoids stale plugins from a previous build.
APPDIR="$(mktemp -d "$PWD/build/AppDir.XXXXXX")"
chmod 755 "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/scalable/apps"
cp -a dist/qsgen/. "$APPDIR/usr/bin/"
install -m755 packaging/appimage/AppRun "$APPDIR/AppRun"
install -m644 packaging/qsgen.desktop "$APPDIR/qsgen.desktop"
install -m644 packaging/qsgen.svg "$APPDIR/qsgen.svg"
QT_QPA_PLATFORM=offscreen python packaging/appimage/icon.py "$APPDIR/qsgen.png"
ln -sfn qsgen.png "$APPDIR/.DirIcon"
install -m644 packaging/qsgen.desktop "$APPDIR/usr/share/applications/qsgen.desktop"
install -m644 packaging/qsgen.svg "$APPDIR/usr/share/icons/hicolor/scalable/apps/qsgen.svg"
mkdir -p "$APPDIR/usr/share/licenses/qsgen"
cp LICENSE "$APPDIR/usr/share/licenses/qsgen/"
cp src/qsgen/assets/RobotoFlex-OFL.txt "$APPDIR/usr/share/licenses/qsgen/"
cp src/qsgen/DarkShadowShell/LICENSE "$APPDIR/usr/share/licenses/qsgen/DarkShadowShell-MIT.txt"
# Preserve upstream LGPL and Python license notices collected from installed wheels.
python packaging/appimage/licenses.py "$APPDIR/usr/share/licenses/qsgen"

mkdir -p build/tools
TOOL=build/tools/appimagetool-x86_64.AppImage
if [ ! -f "$TOOL" ]; then
    curl --fail --location --retry 3 \
        https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage \
        -o "$TOOL"
fi
# Pin the tool itself; fail closed if upstream moves the continuous release.
echo "e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03  $TOOL" | sha256sum --check
chmod +x "$TOOL"
VERSION="$(python -c 'from qsgen import __version__; print(__version__)')"
ARCH=x86_64 "$TOOL" --appimage-extract-and-run "$APPDIR" "dist/QSGen-${VERSION}-x86_64.AppImage"
sha256sum "dist/QSGen-${VERSION}-x86_64.AppImage" > "dist/QSGen-${VERSION}-x86_64.AppImage.sha256"
