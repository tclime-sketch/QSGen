"""Send real pointer events through generated bar hit areas, not direct signals."""
import json
import re
from pathlib import Path

import pytest
from test_quickshell_runtime import run_quickshell

from qsgen.generator import generate
from qsgen.model import Project, Widget
from qsgen.themes import BAR_STYLES


def pointer_module_available():
    return Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file()


@pytest.mark.skipif(not pointer_module_available(), reason="Qt 6 QtTest QML module needed")
@pytest.mark.parametrize("style", BAR_STYLES)
@pytest.mark.parametrize("click_y", [2, "center"])
def test_apps_bar_click_opens_and_closes_launcher(tmp_path, style, click_y):
    log = click_bar_popup(tmp_path, style, "launcher", "WidgetLauncher", click_y)
    assert "APPS_CLICK_OPEN_OK" in log, log
    assert "APPS_CLICK_CLOSE_OK" in log, log


@pytest.mark.skipif(not pointer_module_available(), reason="Qt 6 QtTest QML module needed")
@pytest.mark.parametrize("widget_id,component", [
    ("notes", "WidgetNotes"), ("todos", "WidgetTodos"),
    ("calendar", "WidgetCalendar"), ("session", "WidgetSession"),
    ("controlcenter", "WidgetControlcenter"),
])
def test_other_bar_popups_still_toggle_once(tmp_path, widget_id, component):
    log = click_bar_popup(tmp_path, "floating", widget_id, component, 2)
    assert "APPS_CLICK_OPEN_OK" in log, log
    assert "APPS_CLICK_CLOSE_OK" in log, log


def click_bar_popup(tmp_path, style, widget_id, component, click_y,preset=None):
    project = Project(barStyle=style, widgets=[Widget(widget_id, "left")])
    if preset:
        from qsgen.material import apply_material_bar
        apply_material_bar(project,preset)
    output = generate(project)
    # Keep every generated bar item/MouseArea/Flickable. Only swap the surface.
    bar = output["Bar.qml"]
    bar = re.sub(r"    anchors \{[^}]*\}\n", "", bar, count=1)
    bar = re.sub(r"    margins\.\w+:.*\n", "", bar)
    bar = bar.replace("PanelWindow {", "FloatingWindow {\n    implicitWidth: 800", 1)
    bar = bar.replace("import QtQuick\n", "import QtQuick\nimport QtTest\n", 1)
    bar = bar.replace(component + " {", component + ' {\n    objectName: "testedLauncher"', 1)
    body, tail = bar.rsplit("}", 1)
    output["Bar.qml"] = body + """
    Item {
        TestEvent { id: pointer }
        property var launcher: null
        property int stage: 0
        function findLauncher(item) {
            if (item.objectName === "testedLauncher") return item;
            for (const child of item.children || []) {
                const found = findLauncher(child);
                if (found) return found;
            }
            return null;
        }
        Timer {
            interval: 400
            running: true
            repeat: true
            onTriggered: {
                const owner = parent;
                if (owner.stage === 0) {
                    owner.launcher = owner.findLauncher(bar.contentItem);
                    if (!owner.launcher) throw new Error("Launcher not found");
                    if (owner.launcher.panelOpen) throw new Error("Launcher opened before a click");
                    if (!pointer.mouseClick(owner.launcher, owner.launcher.width / 2,
                        CLICK_Y, Qt.LeftButton, Qt.NoModifier, 10))
                        throw new Error("Pointer click failed");
                } else if (owner.stage === 1) {
                    if (!owner.launcher.panelOpen || !owner.launcher.panelVisible)
                        throw new Error("Apps click did not open launcher");
                    if (owner.launcher.popupWindow.anchor.item !== owner.launcher)
                        throw new Error("Popover is not attached to its button");
                    if (!owner.launcher.popupWindow.grabFocus
                        || owner.launcher.popupWindow.width > owner.launcher.panelWidth
                        || owner.launcher.popupWindow.height > owner.launcher.panelHeight)
                        throw new Error("Popover is not compact/dismissable");
                    console.log("APPS_CLICK_OPEN_OK");
                    pointer.mouseClick(owner.launcher, owner.launcher.width / 2,
                        CLICK_Y, Qt.LeftButton, Qt.NoModifier, 10);
                } else if (owner.stage === 2) {
                    if (owner.launcher.panelOpen || owner.launcher.panelVisible)
                        throw new Error("Second click did not close launcher");
                    console.log("APPS_CLICK_CLOSE_OK");
                    stop();
                }
                owner.stage++;
            }
        }
    }
}
""".replace("CLICK_Y", "owner.launcher.height / 2" if click_y == "center" else str(click_y)) + tail
    return run_quickshell(tmp_path, output)


@pytest.mark.parametrize("position", ["top", "bottom"])
def test_popovers_anchor_to_button_and_close_each_other(tmp_path, position):
    output = generate(Project(position=position, widgets=[Widget("notes", "left"), Widget("todos", "right")]))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 800
        implicitHeight: 40
        WidgetNotes { id: notes; x: 8; width: 60; height: 40 }
        WidgetTodos { id: todos; x: 720; width: 60; height: 40 }
        Timer {
            id: steps
            property int stage: 0
            interval: 400; running: true; repeat: true
            onTriggered: {
                if (stage === 0) notes.activate();
                if (stage === 1) {
                    if (!notes.panelVisible) throw new Error("Notes popover did not open");
                    if (notes.popupWindow.anchor.item !== notes) throw new Error("Wrong anchor");
                    if (notes.popupWindow.anchor.edges !== EXPECTED_EDGE)
                        throw new Error("Wrong side of bar");
                    todos.activate();
                }
                if (stage === 2) {
                    if (notes.panelOpen || !todos.panelVisible) throw new Error("Popover coordination failed");
                    todos.panelOpen = false;
                }
                if (stage === 3) {
                    if (Theme.activePopover !== null) throw new Error("Popover owner was not cleared");
                    console.log("ANCHORED_POPOVERS_OK");
                    stop();
                }
                stage++;
            }
        }
    }
}
""".replace("EXPECTED_EDGE", "(Edges.Top | Edges.Left)" if position == "bottom" else "(Edges.Bottom | Edges.Left)")
    log = run_quickshell(tmp_path, output)
    assert "ANCHORED_POPOVERS_OK" in log, log


@pytest.mark.skipif(not pointer_module_available(), reason="Qt 6 QtTest QML module needed")
def test_popover_escape_closes_from_focused_search_field(tmp_path):
    output = generate(Project(widgets=[Widget("launcher", "left")]))
    output["WidgetLauncher.qml"] = output["WidgetLauncher.qml"].replace(
        "import QtQuick\n", "import QtQuick\nimport QtTest\n", 1,
    ).replace("    panelContent: [", """
    function testEscape() {
        search.forceActiveFocus();
        return keyboard.keyClick(Qt.Key_Escape, Qt.NoModifier, 10);
    }
    panelContent: [
""", 1).replace("        TextField {", "        TextField {\n            TestEvent { id: keyboard }", 1)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 800; implicitHeight: 40
        WidgetLauncher { id: launcher; width: 70; height: 40 }
        Timer {
            property int stage: 0
            interval: 400; running: true; repeat: true
            onTriggered: {
                if (stage === 0) launcher.activate();
                if (stage === 1) {
                    if (!launcher.panelVisible) throw new Error("Launcher did not open");
                    if (!launcher.testEscape()) throw new Error("Escape event not delivered");
                }
                if (stage === 2) {
                    if (launcher.panelOpen || launcher.panelVisible) throw new Error("Escape did not close the popup");
                    console.log("ESCAPE_CLOSED_POPOVER");
                    stop();
                }
                stage++;
            }
        }
    }
}
"""
    assert "ESCAPE_CLOSED_POPOVER" in run_quickshell(tmp_path, output)


def test_clock_calendar_anchors_to_clock_not_hidden_calendar_item(tmp_path):
    output = generate(Project(widgets=[Widget("clock", "center")]))
    output["WidgetClock.qml"] = output["WidgetClock.qml"].replace(
        "id: calendar;", 'id: calendar; objectName: "calendarPopover";', 1,
    )
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 800; implicitHeight: 40
        WidgetClock { id: clock; x: 360; width: 80; height: 40 }
        Timer {
            property int stage: 0
            interval: 400; running: true; repeat: true
            onTriggered: {
                if (stage === 0) clock.openCalendar();
                if (stage === 1) {
                    const calendar = clock.children.find(c => c.objectName === "calendarPopover");
                    if (!calendar || !calendar.panelVisible) throw new Error("Calendar did not open");
                    if (calendar.popupWindow.anchor.item !== clock) throw new Error("Calendar anchored to hidden item");
                    console.log("CLOCK_ANCHOR_OK");
                    stop();
                }
                stage++;
            }
        }
    }
}
"""
    assert "CLOCK_ANCHOR_OK" in run_quickshell(tmp_path, output)


def test_popover_capture_is_compact_and_not_a_normal_window(tmp_path):
    from PySide6.QtGui import QImage

    output = generate(Project(widgets=[Widget("notes", "left")]))
    assert "FloatingWindow" not in output["WidgetPanel.qml"]
    assert "PopupWindow {" in output["WidgetPanel.qml"]
    image = tmp_path / "popover.png"
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 800; implicitHeight: 40
        WidgetNotes { id: notes; x: 20; width: 70; height: 40; initialText: "A small note, attached to its button." }
        Timer { interval: 300; running: true; onTriggered: notes.activate() }
        Timer {
            interval: 1000; running: true
            onTriggered: notes.panelSurface.grabToImage(result => {
                if (result.saveToFile(OUTPUT_FILE)) console.log("POPOVER_CAPTURED");
            })
        }
    }
}
""".replace("OUTPUT_FILE", json.dumps(str(image)))
    assert "POPOVER_CAPTURED" in run_quickshell(tmp_path, output)
    capture = QImage(str(image))
    assert 200 <= capture.width() <= 360
    assert 100 <= capture.height() <= 380


@pytest.mark.parametrize("widget_id", ["launcher", "clipboard"])
def test_external_activation_runs_once_without_opening_builtin_popup(tmp_path, widget_id):
    flag = tmp_path / "external-launches"
    script = tmp_path / "external-launcher.sh"
    script.write_text(f"#!/bin/sh\nprintf 'launched\\n' >> '{flag}'\n")
    script.chmod(0o755)
    props = {"command": str(script), "arguments": []}
    if widget_id == "launcher":
        props["mode"] = "External"
    component = "WidgetLauncher" if widget_id == "launcher" else "WidgetClipboard"
    output = generate(Project(widgets=[Widget(widget_id, "left", props=props)]))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    COMPONENT {
        id: launcher
        command: PROGRAM
        mode: "External"
        arguments: []
    }
    Timer {
        interval: 400; running: true
        onTriggered: launcher.activated()
    }
    Timer {
        interval: 900; running: true
        onTriggered: {
            if (launcher.panelOpen || launcher.panelVisible)
                throw new Error("External action opened the built-in popup");
            console.log("EXTERNAL_ACTION_OK");
        }
    }
}
""".replace("COMPONENT", component).replace("PROGRAM", json.dumps(str(script)))
    log = run_quickshell(tmp_path, output)
    assert "EXTERNAL_ACTION_OK" in log, log
    assert flag.read_text() == "launched\n"
