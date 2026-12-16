#!/usr/bin/env bash
# Run INSIDE a fresh Ubuntu container, not the build environment.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    xvfb xauth fonts-dejavu-core libgl1 libegl1 libdbus-1-3 \
    libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 \
    libxcb-keysyms1 libxcb-render-util0 libxcb-xinerama0 libxcb-xkb1 \
    libwayland-client0 libwayland-cursor0 libwayland-egl1
# No Python, PySide or Qt packages are installed. Display/driver libraries are
# the host ABI and intentionally remain outside the AppImage.
if dpkg-query -W -f='${binary:Package}\n' | grep -Eq '^(libqt[56]|python3-pyside)'; then
    echo "Test environment unexpectedly contains Qt" >&2
    exit 1
fi
chmod +x /artifacts/QSGen-*-x86_64.AppImage
for image in /artifacts/QSGen-*-x86_64.AppImage; do
    # Extraction mode exercises the exact image without requiring FUSE in Docker.
    QT_QPA_PLATFORM=xcb timeout 40s xvfb-run -a "$image" --appimage-extract-and-run --smoke-test
done
