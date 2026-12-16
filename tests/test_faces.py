import json
from pathlib import Path

import pytest
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.expressive_pack import EXTRA_STYLES
from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate
from qsgen.model import DESKTOP, Project


@pytest.mark.parametrize("role", DESKTOP)
def test_faces_are_complete_compositions_not_color_or_font_permutations(role):
    faces = WIDGET_FACES[role]
    assert faces.keys() == DESKTOP_APPEARANCES.keys()
    assert len({face["name"] for face in faces.values()}) == len(DESKTOP_APPEARANCES)
    # Strip all colors/fonts/wording: each style must still have different
    # geometry or a different instrument/editor/visualization architecture.
    signatures = set()
    for face in faces.values():
        if role=="visualizer":
            signatures.add(face["wave"])
            continue
        layers = [{key: value for key, value in node.items()
                   if key not in ("color", "font", "size", "weight", "value", "label")}
                  for node in face["layers"]]
        signatures.add(json.dumps(layers,sort_keys=True))
        assert all(-.1<=node["x"]<=1 and -.1<=node["y"]<=1 and node["w"]>0 and node["h"]>0 for node in layers)
    assert len(signatures) == len(DESKTOP_APPEARANCES)


def test_new_faces_have_no_common_titlebar_and_keep_legacy_global_choice():
    project = Project(widgets=[])
    card = place_widget(project,"clock")
    material = generate(project)
    assert "FaceComposition {" in material["DesktopClock.qml"]
    assert card.appearance=="global"  # Rendering changes, not the saved choice.
    project.desktopDesignLanguage="Original"
    legacy = generate(project)
    assert "FaceComposition {" in legacy["DesktopClock.qml"]  # Old flags no longer bypass Material.
    card.appearance="glass"
    output = generate(project)
    assert "FaceComposition {" in output["DesktopClock.qml"]
    assert "DesktopScene {" not in output["DesktopClock.qml"]
    assert "frame.noChrome" in output["DesktopFrame.qml"]
    assert "Complete widget" not in output["DesktopClock.qml"]  # no fake title label
    assert '"clock"' in output["Theme.qml"]
    restored=Project.from_json(project.to_json())
    assert restored.desktopDesignLanguage=="Material 3 Expressive"
    assert restored.desktopWidgets==project.desktopWidgets


POINTER = not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file()


@pytest.mark.skipif(POINTER, reason="QtTest QML module needed")
@pytest.mark.parametrize("appearance", ["soft-square","extra-rounded","terminal","brutalist","split-panel",*EXTRA_STYLES])
def test_actual_task_faces_add_toggle_remove_and_save_with_pointer(tmp_path,appearance):
    project = Project(widgets=[])
    card = place_widget(project,"todos")
    card.appearance=appearance
    output = generate(project,preview=True)
    output["FaceTasks.qml"] = output["FaceTasks.qml"].replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1).replace("    id: root", """
    id: root
    TestEvent { id: pointer }
    function find(name,item) {
        if(item.objectName===name)return item;
        for(const child of item.children || []){const found=find(name,child);if(found)return found;}
        return null;
    }
    function click(name) {
        const item=find(name,root);
        return item && pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton,Qt.NoModifier,10);
    }
    function typeTask() {
        return pointer.mouseClick(input,input.width/2,input.height/2,Qt.LeftButton,Qt.NoModifier,10)
            && pointer.keyClickChar("a",Qt.NoModifier,10) && click("face-task-add");
    }
""",1)
    output = floating_desktop(output, """
    function frontend(item) {
        if(item.typeTask!==undefined)return item;
        for(const child of item.children || []){const found=frontend(child);if(found)return found;}
        return null;
    }
    Timer {
        property int stage: 0
        interval: 450; running: true; repeat: true
        onTriggered: {
            const view=frontend(content.item);
            if(!view || !view.model.canSave)return;
            if(stage===0 && !view.typeTask())throw new Error("Cannot type/add in actual face");
            if(stage===1){
                if(view.model.tasks.length!==1 || view.model.tasks[0].text!=="a")throw new Error("Task was not added");
                if(!view.click("face-task-check-0"))throw new Error("Cannot check task");
            }
            if(stage===2){
                if(!view.model.tasks[0].done)throw new Error("Task did not complete");
                if(!view.click("face-task-remove-0"))throw new Error("Cannot remove task");
            }
            if(stage===3){
                if(view.model.tasks.length)throw new Error("Task was not removed");
                if(!view.typeTask())throw new Error("Cannot add second task");
            }
            if(stage===4){
                if(!view.click("face-task-save"))throw new Error("Cannot save");
                console.log("FACE_TASKS_OK");stop();
            }
            stage++;
        }
    }
""")
    log = run_quickshell(tmp_path,output)
    assert "FACE_TASKS_OK" in log, log
    assert json.loads((tmp_path/"desktop-todos.json").read_text()) == [{"text":"a","done":False}]


@pytest.mark.skipif(POINTER, reason="QtTest QML module needed")
@pytest.mark.parametrize("appearance", ["glass","extra-rounded","terminal","postage",*EXTRA_STYLES])
def test_actual_note_faces_type_save_without_changing_the_storage_key(tmp_path,appearance):
    project = Project(widgets=[])
    card = place_widget(project,"notes")
    card.appearance=appearance
    output = generate(project,preview=True)
    output["FaceNotes.qml"] = output["FaceNotes.qml"].replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1).replace("    id: root", """
    id: root
    TestEvent { id: pointer }
    function typeNote() {
        return pointer.mouseClick(editor,editor.width/2,20,Qt.LeftButton,Qt.NoModifier,10)
            && pointer.keyClickChar("x",Qt.NoModifier,10);
    }
""",1)
    output = floating_desktop(output, """
    function frontend(item) {
        if(item.typeNote!==undefined)return item;
        for(const child of item.children || []){const found=frontend(child);if(found)return found;}
        return null;
    }
    Timer {
        property int stage: 0
        interval: 600; running: true; repeat: true
        onTriggered: {
            const view=frontend(content.item);
            if(!view || !view.model.canSave)return;
            if(stage===0 && !view.typeNote())throw new Error("Face blocks note typing");
            if(stage===1){
                if(view.model.noteText!=="x")throw new Error("Note editor detached from data");
                view.model.saveNote(); console.log("FACE_NOTE_OK");stop();
            }
            stage++;
        }
    }
""")
    assert "FACE_NOTE_OK" in run_quickshell(tmp_path,output)
    assert json.loads((tmp_path/"desktop-notes.json").read_text()) == "x"


@pytest.mark.parametrize("appearance", ["glass","frosted","extra-rounded","postage"])
def test_editor_uses_new_face_materials_and_no_shared_header(qt_application_lifetime,appearance):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QImage, QPainter

    from qsgen.ui.desktop import DesktopCanvas

    project = Project(widgets=[])
    card = place_widget(project,"clock")
    card.appearance=appearance
    canvas = DesktopCanvas(project)
    image = QImage(360,210,QImage.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    try:
        canvas.paint_card(painter,card,QRectF(0,0,360,210))
    finally:
        painter.end()
        canvas.close()
    assert image.pixelColor(0,0).alpha()==0
