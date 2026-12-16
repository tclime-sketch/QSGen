import json

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from qsgen.desktop import clamp_geometry, place_widget, resize_desktop
from qsgen.generator import generate
from qsgen.model import DESKTOP, DesktopWidget, Project
from qsgen.ui.window import MainWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(app):
    window = MainWindow()
    window.show()
    window.workspace.setCurrentIndex(1)
    app.processEvents()
    yield window
    window.saved_snapshot = window.project.to_json()
    window.close()
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)


def test_desktop_is_separate_from_bar_and_round_trips():
    project = Project()
    card = place_widget(project, "clock", 80, 100)
    card.props["format"] = "HH:mm:ss"
    assert next(w for w in project.widgets if w.id == "clock").props["format"] == "HH:mm"
    restored = Project.from_json(project.to_json())
    assert restored.to_json() == project.to_json()
    assert json.loads(project.to_json())["version"] == 3


def test_legacy_external_launcher_is_preserved():
    data = json.loads(Project().to_json())
    data["version"] = 2
    launcher = next(w for w in data["widgets"] if w["id"] == "launcher")
    launcher["props"].pop("mode")
    launcher["props"]["command"] = "my-launcher"
    restored = Project.from_json(json.dumps(data))
    props = next(w.props for w in restored.widgets if w.id == "launcher")
    assert props["mode"] == "External"
    assert props["command"] == "my-launcher"


@pytest.mark.parametrize("data", [
    {"id": "launcher"}, {"id": "notes", "width": False},
    {"id": "clock", "x": -8193}, {"id": "notes", "height": 20},
    {"id": "notes", "locked": "true"}, {"id": "clock", "props": {"format": []}},
])
def test_desktop_validation(data):
    with pytest.raises(ValueError):
        DesktopWidget(**data)


def test_auto_placement_and_screen_resize_stay_in_bounds():
    project = Project()
    for key in DESKTOP:
        place_widget(project, key)
    assert len(project.desktopWidgets) == len(DESKTOP)
    resize_desktop(project, 1366, 768)
    project.validate()
    assert all(w.x + w.width <= 1366 and w.y + w.height <= 768 for w in project.desktopWidgets)
    before = len(project.desktopWidgets)
    place_widget(project, "clock")
    assert len(project.desktopWidgets) == before
    card = project.desktopWidgets[0]
    assert clamp_geometry(project, card, -50, 9000, 9000, 9000) == (0, 0, 1366, 768)


def test_export_contains_real_desktop_surfaces_and_needed_source_components():
    project = Project(widgets=[])
    for key in DESKTOP:
        place_widget(project, key)
    output = generate(project)
    assert "Desktop {}" in output["shell.qml"]
    assert "WlrLayer.Bottom" in output["DesktopFrame.qml"]
    assert "WlrKeyboardFocus.OnDemand" in output["DesktopFrame.qml"]
    assert "function moveCard" in output["DesktopFrame.qml"]
    assert 'storageKey: "desktop-notes"' in output["DesktopNotes.qml"]
    assert "WidgetCalendar.qml" in output  # dependency of the clickable clock
    for key in DESKTOP:
        name = "Desktop" + key[0].upper() + key[1:]
        assert name + ".qml" in output
        assert name + " 1.0" in output["qmldir"]


def test_runtime_position_revision_changes_with_authored_layout():
    project = Project()
    card = place_widget(project, "notes")
    before = generate(project)["Desktop.qml"]
    card.x += 16
    assert generate(project)["Desktop.qml"] != before
    output = generate(project, preview=True)
    assert "previewMode: true" in output["Theme.qml"]


def test_desktop_library_and_drag_resize_lock_keyboard(window, app):
    assert window.editing_desktop
    assert window.palette.count() == len(DESKTOP)
    window.place_desktop("clock", 64, 96)
    app.processEvents()
    canvas = window.desktop_canvas
    card = window.project.desktopWidgets[0]
    rect = next(rect for rect, key in canvas.regions if key == "clock")
    start = rect.center()
    delta = QPointF(canvas.scale * 64, canvas.scale * 48)
    QTest.mousePress(canvas, Qt.LeftButton, pos=start.toPoint())
    QTest.mouseMove(canvas, (start + delta).toPoint())
    QTest.mouseRelease(canvas, Qt.LeftButton, pos=(start + delta).toPoint())
    assert card.x > 64 and card.y > 96
    assert card.x % 16 == 0 and card.y % 16 == 0
    app.processEvents()
    rect = next(rect for rect, key in canvas.regions if key == "clock")
    start = rect.bottomRight() - QPointF(2, 2)
    old_width = card.width
    QTest.mousePress(canvas, Qt.LeftButton, pos=start.toPoint())
    QTest.mouseMove(canvas, (start + delta).toPoint())
    QTest.mouseRelease(canvas, Qt.LeftButton, pos=(start + delta).toPoint())
    assert card.width > old_width
    window.lock_desktop("clock", True)
    position = (card.x, card.y)
    QTest.keyClick(canvas, Qt.Key_Right)
    assert (card.x, card.y) == position
    window.lock_desktop("clock", False)
    QTest.keyClick(canvas, Qt.Key_Right)
    assert card.x == position[0] + 16
    QTest.keyClick(canvas, Qt.Key_Delete)
    assert not card.enabled
    assert next(w for w in window.project.widgets if w.id == "clock").enabled


def test_property_edit_callbacks_remain_bound_to_their_surface(window):
    window.place_desktop("clock")
    field = window.inspector.findChild(QLineEdit, "prop-clock-format")
    field.setText("HH:mm:ss")
    # A focus-loss signal can arrive while switching tabs: it must not edit the bar clock.
    window.set_text_prop("format", field, "desktop:clock")
    window.workspace.setCurrentIndex(0)
    assert window.project.desktopWidgets[0].props["format"] == "HH:mm:ss"
    assert next(w for w in window.project.widgets if w.id == "clock").props["format"] == "HH:mm"


def test_starter_desktop_and_resolution_controls_preserve_user_data(window, app):
    window.place_desktop("notes", 64, 320)
    window.project.desktopWidgets[0].props["initialText"] = "Keep this"
    window.add_starter_desktop()
    assert len(window.project.desktopWidgets) == 4
    assert next(w for w in window.project.desktopWidgets if w.id == "notes").props["initialText"] == "Keep this"
    window.desktop_resolution.setCurrentIndex(1)
    app.processEvents()
    assert (window.project.desktopWidth, window.project.desktopHeight) == (1366, 768)
    window.project.validate()


def test_every_desktop_card_can_be_painted_together(window, app):
    for key in DESKTOP:
        window.place_desktop(key)
    app.processEvents()
    assert not window.desktop_canvas.grab().isNull()
    assert len(window.desktop_canvas.regions) == len(DESKTOP)


@pytest.mark.parametrize("style", ["Soft", "Glass", "Outline"])
def test_card_style_control_changes_export_and_keeps_layout(window, app, style):
    window.add_starter_desktop()
    before = [(w.id, w.x, w.y, w.width, w.height) for w in window.project.desktopWidgets]
    window.desktop_style.setCurrentText(style)
    app.processEvents()
    output = generate(window.project)
    assert f'desktopStyle: "{style}"' in output["Theme.qml"]
    assert "cardRadius: 24" in output["Theme.qml"]
    assert before == [(w.id, w.x, w.y, w.width, w.height) for w in window.project.desktopWidgets]
    assert not window.desktop_canvas.grab().isNull()


def test_output_name_roundtrips_and_targets_bar_and_cards():
    project = Project(screenName="DP-3")
    place_widget(project, "todos")
    assert Project.from_json(project.to_json()).screenName == "DP-3"
    output = generate(project)
    assert 'screenName: "DP-3"' in output["Theme.qml"]
    assert "screen: Theme.targetScreen" in output["Bar.qml"]
    assert "screen: Theme.targetScreen" in output["DesktopFrame.qml"]
    before = output["Desktop.qml"]
    project.screenName = "HDMI-A-1"
    assert generate(project)["Desktop.qml"] != before  # invalidates old output's saved placement


def test_portrait_logical_reference_size_is_supported():
    project = Project()
    place_widget(project, "todos", 64, 96)
    resize_desktop(project, 768, 1366)
    project.validate()
    assert (project.desktopWidth, project.desktopHeight) == (768, 1366)


def test_select_output_matches_logical_size_and_keeps_content(window, monkeypatch):
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QGuiApplication

    class Screen:
        def name(self):
            return "DP-3"

        def geometry(self):
            return QRect(2086, 189, 2560, 1440)

    monkeypatch.setattr(QGuiApplication, "screens", lambda: [Screen()])
    window.place_desktop("todos", 640, 320)
    window.set_prop("initialTasks", "Keep my tasks", "desktop:todos")
    window.sync_desktop_outputs()
    window.desktop_output.setCurrentIndex(window.desktop_output.findData("DP-3"))
    assert window.project.screenName == "DP-3"
    assert (window.project.desktopWidth, window.project.desktopHeight) == (2560, 1440)
    assert (window.project.desktopWidgets[0].x, window.project.desktopWidgets[0].y) == (640, 320)
    assert window.project.desktopWidgets[0].props["initialTasks"] == "Keep my tasks"
    window.undo_project()
    assert window.project.screenName == ""
    assert (window.project.desktopWidth, window.project.desktopHeight) == (1920, 1080)
