"""Placement uses the actual scene, not separately restyled widget artwork."""
import os
import signal
import subprocess

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest

from qsgen.desktop import place_widget
from qsgen.generator import generate, write_files
from qsgen.model import Project
from qsgen.ui.desktop import DesktopCanvas


def test_caelestia_does_not_restyle_generated_desktop_widgets():
    project = Project()
    for role in ("clock", "notes", "todos", "lyrics", "visualizer", "dssClock", "dssNotes"):
        place_widget(project, role)
    normal = generate(project, preview=True)
    project.shellMode = "Caelestia"
    combined = generate(project, preview=True)
    for name in normal:
        if (name.startswith(("Desktop", "Widget", "Face", "DarkShadowShell/"))
                or name in ("Theme.qml", "Playback.js", "PulseTap.qml")):
            assert combined[name] == normal[name], name


def test_real_scene_pixels_and_exact_coordinate_mapping(qt_application_lifetime, monkeypatch):
    project = Project(shellMode="Caelestia", desktopWidth=1280, desktopHeight=720, motion="Off")
    place_widget(project, "notes", 180, 160)
    canvas = DesktopCanvas(project)
    canvas.resize(960, 600)
    frame = QImage(1280, 720, QImage.Format_RGB32)
    frame.fill(QColor("#24486c"))
    # A stand-in frame with a deterministic "bar" region. The canvas must show
    # these exact supplied pixels rather than drawing an illustrated widget.
    for x in range(60):
        for y in range(frame.height()):
            frame.setPixelColor(x, y, QColor("#c84c28"))
    canvas.live_frame = frame
    def forbidden(*args):
        raise AssertionError("Caelestia canvas painted a fake widget over the real scene")
    monkeypatch.setattr(canvas, "paint_card", forbidden)
    try:
        canvas.show()
        QTest.qWait(30)
        painted = canvas.grab().toImage()
        for x,y in ((30,300), (240,240), (1100,600)):
            point = canvas.map_point(x,y).toPoint()
            assert painted.pixelColor(point) == frame.pixelColor(x,y)
        for point in (QPointF(0,0), QPointF(180,160), QPointF(1280,720)):
            roundtrip = canvas.world_point(canvas.map_point(point.x(),point.y()))
            assert abs(roundtrip.x()-point.x()) < .0001
            assert abs(roundtrip.y()-point.y()) < .0001
        canvas.snap = False
        rect, key = canvas.regions[0]
        start = rect.center()
        end = start+QPointF(100*canvas.scale, 60*canvas.scale)
        changes = []
        canvas.geometryChanged.connect(lambda *args: changes.append(args))
        QTest.mousePress(canvas, Qt.LeftButton, pos=start.toPoint())
        QTest.mouseMove(canvas, end.toPoint())
        QTest.mouseRelease(canvas, Qt.LeftButton, pos=end.toPoint())
        assert changes[0][0] == key
        assert abs(changes[0][1]-280) <= 2 and abs(changes[0][2]-220) <= 2
        assert changes[0][3:] == (project.desktopWidgets[0].width,project.desktopWidgets[0].height)
    finally:
        canvas.close()


def test_mismatched_scene_is_not_stretched_into_false_placement(qt_application_lifetime):
    canvas = DesktopCanvas(Project(shellMode="Caelestia", desktopWidth=1280, desktopHeight=720))
    canvas.resize(960, 600)
    frame = QImage(700, 900, QImage.Format_RGB32)
    frame.fill(QColor("#ff0000"))
    canvas.live_frame = frame
    try:
        canvas.show()
        QTest.qWait(20)
        image = canvas.grab().toImage()
        assert image.pixelColor(canvas.map_point(100,100).toPoint()) != QColor("#ff0000")
    finally:
        canvas.close()


def test_native_scene_does_not_run_redundant_illustration_timer(qt_application_lifetime):
    canvas = DesktopCanvas(Project(shellMode="Caelestia", motion="Lively"))
    try:
        canvas.show()
        QTest.qWait(20)
        canvas.animate()
        assert not canvas.motion_timer.isActive()
        canvas.project.shellMode = "QSGen"
        canvas.animate()
        assert canvas.motion_timer.isActive()
    finally:
        canvas.close()


@pytest.mark.skipif(os.environ.get("QSGEN_TEST_NESTED") != "1", reason="Opt-in private EGL scene")
@pytest.mark.parametrize("size", [(1280,720), (1600,900), (2560,1440)])
def test_offscreen_resolution_without_any_host_display(tmp_path, monkeypatch, size):
    from qsgen.caelestia_preview import command

    project = Project(shellMode="Caelestia", compositor="Hyprland",
                      desktopWidth=size[0], desktopHeight=size[1])
    place_widget(project, "notes", 180, 160)
    output = generate(project, preview=True)
    output["shell.qml"] = output["shell.qml"].replace("ShellRoot {", """ShellRoot {
    Timer { interval: 4500; running: true; onTriggered: Qt.quit() }
""", 1)
    write_files(tmp_path, output)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.delenv("DISPLAY", raising=False)
    args, env = command(tmp_path, project, capture=True)
    assert "/run/qsgen-parent-wayland" not in args
    with (tmp_path/"scene.log").open("w") as stream:
        process = subprocess.Popen(args, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                   start_new_session=True)
    try:
        process.wait(timeout=15)
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    image = QImage(str(tmp_path/"preview-frame.png"))
    assert not image.isNull(), (tmp_path/"scene.log").read_text()[-3000:]
    assert (image.width(), image.height()) == size
    assert len({image.pixel(x,y) for y in range(0,image.height(),8)
                for x in range(0,image.width(),8)}) > 100, "The scene did not render"
    assert "Configuration Loaded" in (tmp_path/"preview-shell.log").read_text()
