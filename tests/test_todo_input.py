import json
from pathlib import Path

import pytest
from test_quickshell_runtime import run_quickshell

from qsgen.generator import generate
from qsgen.model import Project, Widget


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(), reason="QtTest QML module needed")
@pytest.mark.parametrize("embedded", [True, False])
@pytest.mark.parametrize("add_mode", ["enter", "button"])
@pytest.mark.parametrize("task_style", ["classic", "compact", "board"])
def test_todos_real_pointer_keyboard_add_complete_remove_save(tmp_path, embedded, add_mode, task_style):
    output = generate(Project(widgets=[Widget("todos", "left")]), preview=True)
    output["WidgetTodos.qml"] = output["WidgetTodos.qml"].replace(
        "import QtQuick\n", "import QtQuick\nimport QtTest\n", 1,
    ).replace("    panelContent: [", """
    function testInput() {
        return keyboard.mouseClick(input, input.width / 2, input.height / 2, Qt.LeftButton, Qt.NoModifier, 10)
            && keyboard.keyClickChar("a", Qt.NoModifier, 10)
            && ADD_ACTION;
    }
    function testToggle() {
        const row = taskList.itemAtIndex(0);
        const control = row.children.find(c => c.objectName === "todoToggle");
        return keyboard.mouseClick(control, control.width / 2, control.height / 2, Qt.LeftButton, Qt.NoModifier, 10);
    }
    function testRemove() {
        const row = taskList.itemAtIndex(0);
        const control = row.children.find(c => c.objectName === "todoRemove");
        return keyboard.mouseClick(control, control.width / 2, control.height / 2, Qt.LeftButton, Qt.NoModifier, 10);
    }
    function testSave() {
        return keyboard.mouseClick(save, save.width / 2, save.height / 2, Qt.LeftButton, Qt.NoModifier, 10);
    }
    panelContent: [
""", 1).replace("id: input", "id: input\n            TestEvent { id: keyboard }", 1).replace(
        "id: toggle", 'id: toggle\n                    objectName: "todoToggle"', 1,
    ).replace("                WidgetIconButton {", '                WidgetIconButton {\n                    objectName: "todoRemove"', 1)
    output["WidgetTodos.qml"] = output["WidgetTodos.qml"].replace(
        'property string taskStyle: "classic"', f'property string taskStyle: "{task_style}"', 1,
    ).replace(
        "    id: root", '    id: root\n    appearanceName: ' + json.dumps(
            {"classic": "glass", "compact": "square-outline", "board": "accent"}[task_style]), 1,
    ).replace(
        "ADD_ACTION",
        "keyboard.keyClick(Qt.Key_Return, Qt.NoModifier, 10)" if add_mode == "enter" else
        "keyboard.mouseClick(addButton, addButton.width / 2, addButton.height / 2, Qt.LeftButton, Qt.NoModifier, 10)",
    )
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 400; implicitHeight: EMBEDDED ? 420 : 40
        WidgetTodos {
            id: todos; x: 24; y: EMBEDDED ? 64 : 0
            width: EMBEDDED ? 352 : 60; height: EMBEDDED ? 332 : 40
            embedded: EMBEDDED
        }
        Timer {
            property int stage: 0
            interval: 400; running: true; repeat: true
            onTriggered: {
                if (stage === 0 && !todos.embedded) todos.activate();
                if (stage === 1 && !todos.testInput()) throw new Error("Keyboard or pointer event failed");
                if (stage === 2) {
                    if (todos.tasks.length !== 1 || todos.tasks[0].text !== "a") throw new Error("Typed task was not added");
                    if (!todos.testToggle()) throw new Error("Task toggle click failed");
                }
                if (stage === 3) {
                    if (!todos.tasks[0].done) throw new Error("Task was not completed");
                    if (!todos.testSave()) throw new Error("Save click failed");
                }
                if (stage === 4 && !todos.testRemove()) throw new Error("Remove click failed");
                if (stage === 5) {
                    if (todos.tasks.length !== 0) throw new Error("Task was not removed");
                    console.log("TODO_POINTER_KEYBOARD_OK");
                    stop();
                }
                stage++;
            }
        }
    }
}
""".replace("EMBEDDED", "true" if embedded else "false")
    log = run_quickshell(tmp_path, output)
    assert "TODO_POINTER_KEYBOARD_OK" in log, log
    assert json.loads((tmp_path / "todos.json").read_text()) == [{"text": "a", "done": True}]
