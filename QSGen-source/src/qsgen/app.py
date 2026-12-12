from __future__ import annotations

import argparse
import signal
import sys

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(description="QSGen — visual Quickshell configuration generator")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--smoke-test", action="store_true", help="Exercise the GUI and generator, then exit (no shell spawned)")
    args = parser.parse_args(argv)
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication

    from .generator import generate
    from .model import DESKTOP, WIDGETS
    from .ui.window import MainWindow

    app = QApplication(sys.argv[:1])
    app.setApplicationName("QSGen")
    app.setOrganizationName("QSGen")
    app.setDesktopFileName("qsgen")
    window = MainWindow()
    app.aboutToQuit.connect(window.preview.stop)
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    # Keep Python signal delivery responsive while the Qt event loop is idle.
    heartbeat = QTimer()
    heartbeat.timeout.connect(lambda: None)
    heartbeat.start(250)
    window.show()
    if args.smoke_test:
        def smoke():
            try:
                for widget_id, schema in WIDGETS.items():
                    window.move_widget(widget_id, schema["zone"], 999)
                    window.select(widget_id)
                window.workspace.setCurrentIndex(1)
                for widget_id in DESKTOP:
                    window.place_desktop(widget_id)
                result = generate(window.project)
                assert "shell.qml" in result and len(result) >= 16
                assert "Desktop.qml" in result and "DesktopFrame.qml" in result
                assert not window.grab().isNull()
                print("QSGen GUI / schema / generator smoke test passed", flush=True)
                app.exit(0)
            except Exception:
                import traceback
                traceback.print_exc()
                app.exit(1)
        QTimer.singleShot(100, smoke)
    return app.exec()
