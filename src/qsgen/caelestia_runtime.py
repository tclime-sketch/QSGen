"""Locate the private upstream runtime; never install packages or replace a shell."""
from __future__ import annotations

import os
from pathlib import Path

from .caelestia import TAG
from .services import clean_process_environment


def runtime_root():
    package = Path(__file__).parent
    candidates = [
        Path(os.environ["QSGEN_CAELESTIA_RUNTIME"]) if os.environ.get("QSGEN_CAELESTIA_RUNTIME") else None,
        package/"caelestia-runtime",
        Path(os.environ.get("XDG_DATA_HOME", Path.home()/".local/share"))/"qsgen/runtimes"/("caelestia-"+TAG),
        package.parent.parent/"build/caelestia-private/runtime611",
        package.parent.parent/"build/caelestia-private/runtime",
    ]
    for candidate in candidates:
        if candidate and all((candidate/"qml"/name/"qmldir").is_file()
                             for name in ("Caelestia/Config", "Caelestia/Services", "M3Shapes")):
            return candidate.resolve()
    return None


def executable(root=None):
    root = root or runtime_root()
    if root and (root/"bin/qs").is_file():
        return str(root/"bin/qs")
    raise RuntimeError(
        "Caelestia's private runtime is not ready. Build the pinned native plugins, "
        "Quickshell and CLI first; QSGen will not substitute a recreated shell."
    )


def ready():
    root = runtime_root()
    return bool(root and all((root/name).is_file() for name in (
        "bin/qs", "bin/caelestia", "share/fonts/MaterialSymbolsRounded.ttf",
        "share/fonts/Rubik.ttf", "share/fonts/CaskaydiaCove-Regular.ttf",
        "runtime-manifest.json",
    )))


def environment(directory, *, preview=False, settings=False):
    root = runtime_root()
    if root is None:
        raise RuntimeError("Caelestia v2.5.0 native QML modules are missing from the private runtime.")
    directory = Path(directory).absolute()
    env = clean_process_environment()
    libraries = [root/"lib", root/"qml/Caelestia/lib", root/"deps/lib"]
    # Development builds use extracted, checksum-verified packages, never /usr installs.
    development = root.parent/"sysroot/usr/lib"
    if development.is_dir():
        libraries.append(development)
    pinned_qt = root.parent/"qt611/usr"
    if root.name == "runtime611" and pinned_qt.is_dir():
        libraries.insert(0, pinned_qt/"lib")
        env["QT_PLUGIN_PATH"] = str(pinned_qt/"lib/qt6/plugins")
        env["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(pinned_qt/"lib/qt6/plugins/platforms")
    elif (root/"qt/plugins").is_dir():
        env["QT_PLUGIN_PATH"] = str(root/"qt/plugins")
        env["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(root/"qt/plugins/platforms")
    if env.get("LD_LIBRARY_PATH"):
        libraries.append(Path(env["LD_LIBRARY_PATH"]))
    env.update(
        QML_IMPORT_PATH=os.pathsep.join(map(str, (
            root/"qml", pinned_qt/"lib/qt6/qml" if root.name == "runtime611" else root/"qt/qml"
        ))),
        LD_LIBRARY_PATH=":".join(map(str, libraries)),
        PATH=str(root/"bin")+os.pathsep+env.get("PATH", "/usr/bin:/bin"),
        QSGEN_CAELESTIA_CONFIG_DIR=str(directory/"caelestia-config/caelestia"),
        CAELESTIA_LIB_DIR=str(root/"lib/caelestia"),
        QSGEN_CAELESTIA_SETTINGS="1" if settings else "0",
        QSGEN_CAELESTIA_FONTS_DIR=str(root/"share/fonts"),
    )
    development_bin = root.parent/"sysroot/usr/bin"
    if development_bin.is_dir():
        env["PATH"] = str(root/"bin")+os.pathsep+str(development_bin)+os.pathsep+env.get("PATH", "")
    storage = directory/"caelestia-storage"
    for kind in ("data", "state", "cache"):
        (storage/kind).mkdir(parents=True, exist_ok=True)
        env["QSGEN_CAELESTIA_"+kind.upper()+"_DIR"] = str(storage/kind)
    if preview:
        # A separate compositor/session bus is also required by the preview owner.
        # These prevent system services and audio access through inherited sockets.
        env.update(
            DBUS_SYSTEM_BUS_ADDRESS="unix:path=/nonexistent",
            PIPEWIRE_REMOTE="qsgen-preview-no-system-audio",
            PULSE_SERVER="unix:/nonexistent",
        )
    return env


def preflight(project):
    if project.shellMode != "Caelestia":
        return
    if project.compositor != "Hyprland":
        raise ValueError("Caelestia mode is Hyprland-only. Choose Hyprland in project Settings.")
    try:
        executable()
    except RuntimeError as error:
        raise ValueError(str(error)) from error
    if not ready():
        raise ValueError("Caelestia's pinned private runtime is incomplete (CLI, fonts or runtime manifest is missing).")
