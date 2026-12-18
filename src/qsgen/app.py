from __future__ import annotations

import argparse
import os
import signal
import sys
from pathlib import Path

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(description="QSGen — visual Quickshell configuration generator")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--settings", type=Path, metavar="PROJECT", help="Edit a private copy of a QSGen project in Settings")
    parser.add_argument("--run-caelestia", type=Path, metavar="DIRECTORY",
                        help="Manually start an exported combined shell (never stops an existing shell)")
    parser.add_argument("--smoke-test", action="store_true", help="Exercise the GUI and generator, then exit (no shell spawned)")
    args = parser.parse_args(argv)
    if args.run_caelestia:
        from .caelestia_runtime import environment, executable, preflight
        from .model import Project
        directory = args.run_caelestia.absolute()
        try:
            project = Project.from_json((directory/"qsgen-project.json").read_text())
            if project.shellMode != "Caelestia":
                raise ValueError("This project does not use Caelestia.")
            preflight(project)
            if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
                raise ValueError("Caelestia requires a running Hyprland session.")
            command = executable()
            os.execve(command, [command, "-n", "-p", str(directory)], environment(directory))
        except (OSError, ValueError, RuntimeError) as error:
            parser.exit(1, str(error)+"\n")
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from .generator import generate
    from .model import DESKTOP, WIDGETS
    from .ui.window import MainWindow

    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    app.setApplicationName("QSGen")
    app.setOrganizationName("QSGen")
    app.setDesktopFileName("qsgen")
    window = MainWindow()
    app.aboutToQuit.connect(window.preview.stop)
    app.aboutToQuit.connect(window.settings_window.stop)
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    # Keep Python signal delivery responsive while the Qt event loop is idle.
    heartbeat = QTimer()
    heartbeat.timeout.connect(lambda: None)
    heartbeat.start(250)
    window.show()
    if args.settings and not args.smoke_test:
        if window.load_project(args.settings, detached=True):
            QTimer.singleShot(0, window.open_settings)
    if args.smoke_test:
        def smoke():
            try:
                for widget_id, schema in WIDGETS.items():
                    window.move_widget(widget_id, schema["zone"], 999)
                    window.select(widget_id)
                window.workspace.setCurrentIndex(1)
                for widget_id in DESKTOP:
                    window.place_desktop(widget_id)
                from .desktop_styles import DESKTOP_APPEARANCES, DESKTOP_STYLES
                # Exercise every packaged catalog entry/template, including files
                # in nested style folders (easy to omit from a wheel/AppImage).
                for index in range(3):
                    for card in window.project.desktopWidgets:
                        card.style = list(DESKTOP_STYLES[card.id])[index]
                    generate(window.project)
                for appearance in DESKTOP_APPEARANCES:
                    for card in window.project.desktopWidgets:
                        card.appearance = appearance
                    generate(window.project)
                from .shadow import SHADOW
                for key in SHADOW:
                    window.place_desktop(key)
                    assert not window.desktop_library.preview.pixmap().isNull()
                result = generate(window.project)
                assert result["DarkShadowShell/Widgets.qml"].count("    WidgetWindow {") == len(SHADOW)
                assert "shadowww-dev" in result["DarkShadowShell/LICENSE"]
                assert "shell.qml" in result and len(result) >= 16
                assert "Desktop.qml" in result and "DesktopFrame.qml" in result
                from .caelestia import verify_upstream
                from .model import Project
                combined = Project.from_json(window.project.to_json())
                combined.shellMode, combined.compositor = "Caelestia", "Hyprland"
                output = generate(combined)
                assert "Drawers {}" in output["shell.qml"] and "    Bar {}" not in output["shell.qml"]
                assert verify_upstream() == 491
                assert isinstance(result["RobotoFlex.ttf"],bytes) and len(result["RobotoFlex.ttf"])>100_000
                assert "SIL OPEN FONT LICENSE" in result["RobotoFlex-OFL.txt"]
                assert not window.grab().isNull()
                print("QSGen GUI / schema / generator smoke test passed", flush=True)
                window.saved_snapshot = window.project.to_json()
                window.close()
                app.exit(0)
            except Exception:
                import traceback
                traceback.print_exc()
                app.exit(1)
        QTimer.singleShot(100, smoke)
    return app.exec()
