"""QSGen-only preview, editor and shortcut integration."""
import copy
import json

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from test_quickshell_runtime import run_quickshell

from qsgen.generator import generate
from qsgen.material import apply_material_bar
from qsgen.model import DESKTOP_SPECS, WIDGETS, DesktopWidget, Project, Widget
from qsgen.preferences import DEFAULTS, load_preferences, preferences
from qsgen.settings import KEYS, merge_settings, project_settings
from qsgen.settings_fields import presets, widget_catalog
from qsgen.ui.window import MainWindow


@pytest.fixture
def editor(tmp_path, monkeypatch, qt_application_lifetime):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    window = MainWindow()
    try:
        yield window
    finally:
        window.saved_snapshot = window.project.to_json()
        window.close()
        qt_application_lifetime.processEvents()


def test_settings_edit_draft_discard_and_keep_in_one_step(editor, tmp_path):
    original = copy.deepcopy(editor.project)
    patch = {"height": 76, "barWidthPercent": 71, "bar.clock.prop.format": "HH:mm:ss",
             "desktop.notes_2.enabled": True, "desktop.notes_2.prop.initialText": "Draft",
             "desktop.notes_2.appearance": "square", "key.desktop": "Ctrl+J", "playback": True}
    editor.use_settings(original, patch, keep=False)
    assert editor.project == original and not editor.history.can_undo
    assert editor.canvas.project.height == 76
    assert editor.desktop_canvas.project.desktopWidgets[0].key == "notes_2"
    assert editor.preview.playback and not list(tmp_path.rglob("editor.json"))
    editor.discard_settings()
    assert editor.canvas.project is editor.desktop_canvas.project is editor.project
    assert editor.project == original and not editor.preview.playback
    editor.use_settings(original, patch, keep=False)
    editor.use_settings(original, patch)
    assert editor.canvas.project is editor.project and editor.project.height == 76
    assert load_preferences()["key.desktop"] == "Ctrl+J"
    assert "Ctrl+J" not in editor.project.to_json()
    editor.undo_project()
    assert editor.project == original and not editor.history.can_undo
    editor.redo_project()
    assert editor.project.desktopWidgets[0].props["initialText"] == "Draft"
    assert editor.project.desktopWidgets[0].appearance == "square"
    assert not (tmp_path/"rice").exists() and not (tmp_path/"quickshell").exists()


def test_live_preview_receives_draft_and_original_on_cancel(editor, monkeypatch):
    received = []
    monkeypatch.setattr(editor.preview, "start", lambda p: received.append((p.height, editor.preview.playback)))
    editor.start_preview()
    editor.use_settings(copy.deepcopy(editor.project), {"height": 62, "playback": True}, keep=False)
    assert editor.debounce.isActive()
    editor.restart_preview()
    editor.discard_settings()
    editor.restart_preview()
    assert received == [(56,False), (62,True), (56,False)]


def test_shortcuts_take_effect_and_persist(editor, qt_application_lifetime):
    editor.show()
    editor.activateWindow()
    qt_application_lifetime.processEvents()
    editor.use_settings(editor.project, {"key.desktop":"Ctrl+J", "key.themes":"", "previewDelay":350, "snap":False})
    assert editor.debounce.interval() == 350 and not editor.desktop_canvas.snap
    assert not editor.history.can_undo
    QTest.keyClick(editor, Qt.Key_2, Qt.ControlModifier)
    QTest.keyClick(editor, Qt.Key_3, Qt.ControlModifier)
    assert editor.workspace.currentIndex() == 0
    QTest.keyClick(editor, Qt.Key_J, Qt.ControlModifier)
    assert editor.workspace.currentIndex() == 1
    second = MainWindow()
    try:
        assert second.actions_by_key["desktop"].shortcut().toString() == "Ctrl+J"
        assert second.actions_by_key["themes"].shortcut().isEmpty()
        assert not second.desktop_canvas.snap
    finally:
        second.close()


@pytest.mark.parametrize("bad", [
    {"key.save":"ctrl+o"}, {"key.open":"K"}, {"key.redo":"Ctrl+Y"}, {"key.dark":"Ctrl+S, Ctrl+D"},
    {"key.apply":"Ctrl+P"}, {"previewDelay":True}, {"snap":1}, {"key.save":False},
])
def test_reject_invalid_or_colliding_shortcuts(bad):
    with pytest.raises(ValueError):
        preferences(bad)


def test_invalid_preference_rolls_back_project(editor, tmp_path):
    with pytest.raises(ValueError, match="assigned to both"):
        editor.use_settings(editor.project, {"height": 81, "key.save":"Ctrl+O"})
    assert not editor.history.can_undo and editor.project.height == 56
    assert load_preferences() == DEFAULTS
    assert not (tmp_path/"qsgen/editor.json").exists()


def test_detached_export_is_not_an_editor_save_target(editor, tmp_path):
    path = tmp_path/"shell export/qsgen-project.json"
    path.parent.mkdir()
    original = Project(name="OfflineCopy", height=49).to_json()
    path.write_text(original)
    assert editor.load_project(path, detached=True)
    editor.use_settings(editor.project, {"height": 80})
    assert editor.project_path is None and editor.project.height == 80
    assert path.read_text() == original


def test_all_project_controls_and_bar_presets():
    project = Project()
    assert vars(project).keys() - KEYS == {"colors", "widgets", "desktopWidgets", "desktopDesignLanguage"}
    for name, changes in presets()["bars"].items():
        expected = Project()
        apply_material_bar(expected, name)
        assert merge_settings(project, project, changes) == expected


def test_catalog_adds_and_styles_all_three_slots_on_each_surface():
    project = Project(widgets=[])
    initial = {}
    catalog = widget_catalog(project, initial)
    assert set(catalog["bar"]) == WIDGETS.keys() and set(catalog["desktop"]) == DESKTOP_SPECS.keys()
    edits = {k:True for k in initial if k.endswith(".enabled")}
    edits.update({"bar.clock_2.itemStyle":"Filled", "bar.clock_2.zone":"right",
                  "desktop.clock_3.appearance":"square", "desktop.dssClock_2.prop.variant":"analog"})
    result = merge_settings(project, project, edits)
    assert len(result.widgets) == 3*len(WIDGETS)
    assert len(result.desktopWidgets) == 3*len(DESKTOP_SPECS)
    bar = {w.key:w for w in result.widgets}
    cards = {w.key:w for w in result.desktopWidgets}
    assert bar["clock_2"].itemStyle == "Filled" and bar["clock_2"].zone == "right"
    assert bar["clock"].itemStyle == "Inherit" and bar["clock"].zone == "center"
    assert cards["clock_3"].appearance == "square" and cards["clock"].appearance == "nocturne"
    assert cards["dssClock_2"].props["variant"] == "analog"
    assert cards["dssClock"].props["variant"] == "expressive"
    assert Project.from_json(result.to_json()) == result


def test_reorder_locks_independent_edits_and_stale_fields():
    original = Project(desktopWidgets=[DesktopWidget("notes", locked=True)])
    project = copy.deepcopy(original)
    project.desktopWidgets[0].props["initialText"] = "Other edit"
    data = {}
    widget_catalog(project, data)
    order = data["barOrder"]
    order[:2] = order[1::-1]
    edited = merge_settings(project, original, {"barOrder":order, "desktop.notes.locked":False,
                                               "desktop.notes.x":230, "desktop.notes.cardOpacity":70})
    assert edited.widgets[0].id == "workspaces" and edited.desktopWidgets[0].x == 230
    assert edited.desktopWidgets[0].props["initialText"] == "Other edit"
    for patch in ({"desktop.notes.x":0}, {"desktop.notes.prop.initialText":"stale"},
                  {"barOrder":["clock"]}, {"bar.clock_4.enabled":True}, {"bar.launcher.prop.arguments":"bad"},
                  {"desktop.notes.__dict__":{}}, {"desktop.dssMusic.appearance":"nocturne"}):
        with pytest.raises(ValueError):
            merge_settings(project, original, patch)
    assert project.desktopWidgets[0].locked and project.desktopWidgets[0].x == 64


def test_preview_control_center_requests_the_owning_editor(tmp_path):
    output = generate(Project(widgets=[Widget("controlcenter","right")]), preview=True)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        id: host
        implicitWidth: 520; implicitHeight: 780
        WidgetControlcenter { id: center; anchors.fill: parent; embedded: true; panelOpen: true }
        function find(item) {
            if (item.objectName === "center-settings") return item
            for (const child of item.children || []) { const button = find(child); if (button) return button }
            return null
        }
        Timer {
            interval: 600; running: true
            onTriggered: { const button = host.find(center); button.clicked() }
        }
        Timer { interval: 1000; running: true; onTriggered: Qt.quit() }
    }
}
"""
    log = run_quickshell(tmp_path, output)
    assert "Error:" not in log, log
    assert int((tmp_path/"open-settings.json").read_text()) > 0
    assert not (tmp_path/"home/.config/rice").exists()


def test_real_settings_search_edits_copies_and_shortcuts(tmp_path):
    files = project_settings(Project())
    files["shell.qml"] = files["shell.qml"].replace("    id: win", """
    id: win
    Timer {
        running: true; interval: 350; repeat: true; property int n: 0
        onTriggered: {
            if (n === 0) win.runSearch("desktop weather location")
            if (n === 4) {
                if (!win.results.length) throw new Error("Missing widget search")
                win.openResult(win.results.find(hit => hit.widget === "weather"))
            }
            if (n === 6) {
                if (win.page !== 10 || win.desktopWidget !== "weather") throw new Error("Wrong widget page")
                win.pick(10,"weather_2")
            }
            if (n === 7) {
                const row = win.findField(pagesHolder,"setting-desktop.weather_2.prop.location")
                if (!row) throw new Error("Missing widget fields")
                win.edit(row.path,"London")
                win.edit("desktop.weather_2.enabled",true)
                win.layout("Deep work")
                win.edit("key.open",win.capture({key:Qt.Key_J,modifiers:Qt.ControlModifier}))
                win.submit()
            }
            if (n === 8) Qt.quit()
            n++
        }
    }""", 1)
    log = run_quickshell(tmp_path, files, timeout=6)
    assert "Error:" not in log and "Unable to assign" not in log, log
    patch = json.loads((tmp_path/"changes.json").read_text())["changes"]
    assert patch.pop("key.open") == "Ctrl+J"
    project = merge_settings(Project(), Project(), patch)
    assert project.desktopWidgets[0].key == "weather_2" and project.desktopWidgets[0].props["location"] == "London"
    assert [w.id for w in project.widgets if w.enabled] == ["launcher","workspaces","focus","clock","todos","notes","volume","battery"]
