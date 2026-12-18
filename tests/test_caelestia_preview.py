"""Exercise the editor-to-Settings-to-sandbox path, not just exported QML."""
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest

from qsgen.caelestia_runtime import runtime_root
from qsgen.model import Project
from qsgen.ui.scene_frames import SceneFrames
from qsgen.ui.window import MainWindow


@pytest.mark.skipif(os.environ.get("QSGEN_TEST_NESTED") != "1", reason="Opt-in Wayland integration")
def test_settings_mode_switch_starts_and_syncs_actual_appimage_preview(
    tmp_path, monkeypatch, qt_application_lifetime,
):
    root = runtime_root()
    if not root or not (root/"runtime-manifest.json").exists():
        pytest.skip("Complete private runtime required")
    # AppImage extraction and FUSE mounts commonly live under /tmp, which the
    # sandbox hides. A hard-linked private copy reproduces that exact boundary.
    def link_or_copy(src, dst):
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
        return dst

    with tempfile.TemporaryDirectory(prefix="qsgen-appimage-preview-", dir="/tmp/opencode") as bundle:
        private = Path(bundle)/"caelestia-runtime"
        shutil.copytree(root, private, copy_function=link_or_copy)
        monkeypatch.setenv("QSGEN_CAELESTIA_RUNTIME", str(private))
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path/"config"))
        monkeypatch.setenv("QT_QPA_PLATFORM", "wayland")
        # A bundled Caelestia preview must not require system Quickshell.
        original_which = shutil.which
        monkeypatch.setattr(shutil, "which", lambda name, *a, **kw:
                            None if name == "quickshell" else original_which(name, *a, **kw))
        from qsgen import settings
        original_settings = settings.project_settings

        def click_mode(*args, **kwargs):
            output = original_settings(*args, **kwargs)
            output["shell.qml"] = output["shell.qml"].replace(
                "import QtQuick\n", "import QtQuick\nimport Caelestia.Config\n", 1)
            output["shell.qml"] = output["shell.qml"].replace('    color: "transparent"', """
    Timer {
        interval: 1000; running: true
        onTriggered: win.findField(win.contentItem,"use-caelestia").clicked()
    }
    Timer {
        interval: 4500; running: true
        onTriggered: GlobalConfig.dashboard.showOnHover=false
    }
    Timer {
        interval: 1800; running: true
        onTriggered: {
            if (win.draft.preview) throw new Error("Mode selection opened preview without a request");
            win.edit("preview",true);
        }
    }
    color: "transparent"
""", 1)
            return output

        monkeypatch.setattr("qsgen.ui.settings.project_settings", click_mode)
        window = MainWindow()
        try:
            window.show()
            window.project.compositor = "generic Wayland"
            original = window.project.to_json()
            assert window.project.compositor == "generic Wayland"
            window.open_settings()
            deadline = time.monotonic()+25
            synchronized = False
            while time.monotonic() < deadline:
                QTest.qWait(100)
                directory = window.preview.directory
                if directory and window.canvas.live_frame is not None:
                    config = json.loads((directory/"caelestia-config/caelestia/shell.json").read_text())
                    synchronized = (config.get("dashboard", {}).get("showOnHover") is False
                                    and "Configuration Loaded" in window.preview.log())
                    image = window.canvas.live_frame
                    synchronized = synchronized and len({
                        image.pixel(x,y) for y in range(0,image.height(),6)
                        for x in range(0,min(image.width(),90),3)
                    }) > 8
                    if synchronized:
                        break
            log = window.preview.log()
            (tmp_path/"editor-preview.log").write_text(log)
            assert window.canvas.live_frame is not None, window.logs.toPlainText()+"\n"+log[-5000:]
            assert window.desktop_canvas.live_frame is window.canvas.live_frame
            assert (window.canvas.live_frame.width(),window.canvas.live_frame.height()) == (
                window.settings_draft.desktopWidth, window.settings_draft.desktopHeight,
            )
            sandbox_args = window.preview.process.args
            assert "/run/qsgen-parent-wayland" not in sandbox_args, "Scene still opens on the user's display"
            assert any(str(arg).endswith("/bin/labwc") for arg in sandbox_args)
            assert synchronized, "Native Nexus edits did not reach the running preview:\n"+log[-5000:]
            assert window.settings_draft.shellMode == "Caelestia"
            assert window.settings_draft.compositor == "Hyprland"
            assert window.canvas.project is window.settings_draft
            assert window.desktop_canvas.project is window.settings_draft
            assert not window.quick_bar.isEnabled() and not window.palette.isEnabled()
            assert "Caelestia" in window.summary.text()
            assert window.navigation_buttons[0].text() == "Shell"
            assert window.project.to_json() == original, "Live draft must not become an implicit Keep"
            assert "Configuration Loaded" in log
            assert window.canvas.live_frame.save(str(tmp_path/"editor-live-frame.png"))
            compositor_pid = window.preview.process.pid
            from qsgen import preview
            real_generate = preview.generate

            def widget_probe(*args, **kwargs):
                output = real_generate(*args, **kwargs)
                if "DesktopFrame.qml" in output:
                    output["DesktopFrame.qml"] = output["DesktopFrame.qml"].rsplit("}", 1)[0]+"""
    Timer {
        interval: 1200; running: true; repeat: true
        onTriggered: {
            frame.savePlacement();
            content.item.grabToImage(result => result.saveToFile(
                Quickshell.shellPath(frame.instanceKey+"-live.png")));
        }
    }
}
"""
                return output

            monkeypatch.setattr(preview, "generate", widget_probe)
            window.workspace.setCurrentIndex(1)
            assert window.desktop_canvas.isEnabled()
            window.choose_desktop_style("notes", "square", 100, 120)
            window.add_copy("notes", "soft-square")
            window.set_desktop_geometry("notes_2", 460, 120, 280, 280)
            deadline = time.monotonic()+15
            while time.monotonic() < deadline:
                QTest.qWait(100)
                if (window.preview.directory/"notes_2-live.png").is_file():
                    break
            assert window.preview.process.pid == compositor_pid, "Desktop editing reopened the compositor window"
            assert (window.preview.directory/"notes-live.png").is_file(), window.preview.log()
            assert (window.preview.directory/"notes_2-live.png").is_file(), window.preview.log()
            placement = json.loads((window.preview.directory/"desktop-layout-notes_2.json").read_text())
            assert (placement["width"],placement["height"]) == (280,280)
            canvas = window.desktop_canvas
            canvas.snap = False
            QTest.qWait(100)
            rect = next(rect for rect,key in canvas.regions if key == "notes_2")
            start = rect.center()
            end = start+QPointF(120*canvas.scale,80*canvas.scale)
            QTest.mousePress(canvas, Qt.LeftButton, pos=start.toPoint())
            QTest.mouseMove(canvas, end.toPoint())
            QTest.mouseRelease(canvas, Qt.LeftButton, pos=end.toPoint())
            moved = window.project.desktopWidgets[1]
            assert abs(moved.x-580) <= 2 and abs(moved.y-200) <= 2
            expected = (moved.x,moved.y)
            generated_before = (window.preview.directory/"Desktop.qml").stat().st_mtime_ns
            window.restart_preview()
            assert (window.preview.directory/"Desktop.qml").stat().st_mtime_ns == generated_before
            deadline = time.monotonic()+12
            while time.monotonic() < deadline:
                QTest.qWait(100)
                placement = json.loads((window.preview.directory/"desktop-layout-notes_2.json").read_text())
                if (placement["x"],placement["y"]) == expected:
                    break
            assert (placement["x"],placement["y"]) == expected
            assert window.preview.process.pid == compositor_pid
            assert "Failed to load configuration" not in window.preview.log()
            QTest.qWait(400)
            assert not window.desktop_canvas.grab().isNull()
            window.desktop_canvas.grab().save(str(tmp_path/"actual-placement-canvas.png"))
            editor_widgets = window.project.to_json()
            # Discard restores both the canvas and its preview session.
            window.settings_window.stop()
            assert window.settings_draft is None
            assert window.project.to_json() == editor_widgets
            assert window.project.shellMode == "QSGen"
            assert len(window.project.desktopWidgets) == 2
            assert not window.preview_wanted and window.preview.process is None
            assert window.navigation_buttons[0].text() == "Bar"
        finally:
            window.settings_window.stop()
            window.stop_preview()
            window.saved_snapshot = window.project.to_json()
            window.close()


@pytest.mark.skipif(not os.environ.get("QSGEN_TEST_APPIMAGE"), reason="Opt-in packaged Wayland preview")
def test_packaged_editor_preview_survives_appimage_tmpfs_boundary(tmp_path):
    artifact = Path(os.environ["QSGEN_TEST_APPIMAGE"]).absolute()
    project = tmp_path/"project.json"
    original = Project(compositor="generic Wayland").to_json()
    project.write_text(original)
    with tempfile.TemporaryDirectory(prefix="qsgen-packaged-test-", dir="/tmp/opencode") as temp:
        base = Path(temp)
        env = os.environ | {
            "TMPDIR": temp, "QT_QPA_PLATFORM": "wayland",
            "HOME": str(base/"home"), "XDG_CONFIG_HOME": str(base/"config"),
            "XDG_CACHE_HOME": str(base/"cache"), "XDG_DATA_HOME": str(base/"data"),
            "XDG_STATE_HOME": str(base/"state"),
        }
        env.pop("QSGEN_CAELESTIA_RUNTIME", None)
        env.pop("QSGEN_CAELESTIA_PARENT", None)
        log_path = tmp_path/"packaged-editor.log"
        with log_path.open("w") as stream:
            process = subprocess.Popen(
                [str(artifact), "--appimage-extract-and-run", "--settings", str(project)],
                env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True,
            )
        reader = SceneFrames()
        try:
            deadline = time.monotonic()+35
            sent, rendered = False, False
            while time.monotonic() < deadline and process.poll() is None:
                QTest.qWait(100)
                settings = list(base.glob("qsgen-settings-*"))
                if not sent and settings and (settings[0]/"response.json").exists():
                    packet = settings[0]/"changes.tmp"
                    packet.write_text(json.dumps({
                        "seq": 1, "keep": False,
                        "changes": {"shellMode": "Caelestia", "preview": True},
                    }))
                    packet.replace(settings[0]/"changes.json")
                    sent = True
                for directory in base.glob("qsgen-preview-*"):
                    image = reader.read(directory/"preview-frame.shm")
                    frame = directory/"preview-frame.ppm"
                    if not frame.is_file():
                        frame = directory/"preview-frame.png"
                    if image is None:
                        image = QImage(str(frame))
                    if image.isNull():
                        continue
                    if len({image.pixel(x,y) for y in range(0,image.height(),6)
                            for x in range(0,min(image.width(),90),3)}) > 8:
                        if (image.width(),image.height()) != (1920,1080):
                            continue
                        shell_log = (directory/"preview-shell.log").read_text()
                        if "Configuration Loaded" not in shell_log:
                            continue
                        (tmp_path/"packaged-preview-shell.log").write_text(shell_log)
                        image.save(str(tmp_path/"packaged-preview.png"))
                        rendered = True
                        break
                if rendered:
                    break
            assert rendered, log_path.read_text()[-5000:]
            response = json.loads((settings[0]/"response.json").read_text())
            assert response["preview"] and not response["previewError"]
            assert project.read_text() == original
        finally:
            reader.close()
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            except ProcessLookupError:
                process.wait()
