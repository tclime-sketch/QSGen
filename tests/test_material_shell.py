import copy
import re
from pathlib import Path

import pytest
from test_quickshell_runtime import run_quickshell

from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES, DESKTOP_STYLES
from qsgen.generator import generate
from qsgen.material import apply_material_bar, resolved_face
from qsgen.model import DESKTOP, Project, Widget


@pytest.mark.parametrize("role",DESKTOP)
def test_every_global_layout_and_named_face_uses_material_path(role):
    project=Project(widgets=[])
    widget=place_widget(project,role)
    for layout in DESKTOP_STYLES[role]:
        widget.style=layout
        assert resolved_face(widget) in DESKTOP_APPEARANCES
        output=generate(project)
        name="Desktop"+role[0].upper()+role[1:]+".qml"
        if role=="visualizer":
            assert "WidgetVisualizer {" in output[name]
        else:
            assert "FaceComposition {" in output[name]
            assert 'cardAppearance==="global"' in output[name]
        assert widget.appearance=="global" and widget.style==layout
    for appearance in DESKTOP_APPEARANCES:
        widget.appearance=appearance
        assert resolved_face(widget)==appearance
    assert "Theme.expressive || appearanceName" in output["DesktopFrame.qml"]
    assert "expressive ? ({" in output["Theme.qml"]


@pytest.mark.parametrize("preset",["Pixel rail","Connected chips","Floating islands","Expressive pills"])
def test_material_bar_presets_keep_content_order_custom_overrides_and_placement(preset):
    project=Project(barBackgroundColor="#112233")
    widget=place_widget(project,"notes",-0,80)
    widget.props["initialText"]="Keep this note"
    widget.props["fontFamily"]="Monospace"
    widget.locked=True
    before=copy.deepcopy((project.widgets,project.desktopWidgets))
    apply_material_bar(project,preset)
    project.validate()
    assert (project.widgets,project.desktopWidgets)==before
    assert project.barBackgroundColor=="#112233"
    assert project.height==56 and project.barMotion
    assert Project.from_json(project.to_json()).to_json()==project.to_json()
    output=generate(project)
    assert 'objectName: "bar-container-launcher"' in output["Bar.qml"]
    assert "MaterialStateLayer {" in output["Bar.qml"]
    assert "Theme.barItemColor" in output["Bar.qml"]


@pytest.mark.parametrize("field,value",[
    ("barMaterialSurface","Red"),("barMaterialShape","Triangle"),
    ("barItemTreatment","Old"),("barEmphasis","All"),("barMotion",1),
])
def test_material_bar_validation(field,value):
    project=Project()
    setattr(project,field,value)
    with pytest.raises(ValueError):
        project.validate()


@pytest.mark.parametrize("motion,enabled",[("Calm",True),("Off",False)])
def test_real_material_ripple_and_focus_timer_controls(tmp_path,motion,enabled):
    project=Project(widgets=[],motion=motion,motionDuration=400)
    place_widget(project,"focus")
    output=generate(project,preview=True)
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 600; implicitHeight: 300
        MaterialStateLayer {
            id: state; width: 120; height: 48
        }
        WidgetFocus { id: focus; x: 180; width: 160; height: 48 }
        Timer {
            interval: 100; running: true
            onTriggered: {state.pressed=true;focus.keyboardTriggered();}
        }
        Timer {
            interval: 180; running: true
            onTriggered: {
                if(!focus.active || !focus.panelExpanded)throw new Error("Focus action/state broken");
                if(ENABLED && !(state.ripple>0 && state.ripple<1 && state.rippleAlpha>0))throw new Error("No intermediate ripple animation");
                if(!ENABLED && state.rippleAlpha!==0)throw new Error("Reduced motion rippled");
                focus.keyboardTriggered();
                if(focus.active)throw new Error("Focus did not pause");
            }
        }
        Timer {
            interval: 1300; running: true
            onTriggered: {
                if(state.rippleAlpha!==0)throw new Error("Ripple never settled");
                console.log("MATERIAL_INTERACTION_OK");
            }
        }
    }
}
""".replace("ENABLED",str(enabled).lower())
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log, log
    assert "MATERIAL_INTERACTION_OK" in log,log


def test_material_bar_editor_preset_and_fields_are_undoable(qt_application_lifetime):
    from PySide6.QtWidgets import QComboBox

    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        before=window.project.to_json()
        window.choose_material_bar("Connected chips")
        assert window.project.barItemTreatment=="Connected"
        window.undo_project()
        assert window.project.to_json()==before
        combo=window.findChild(QComboBox,"general-barMaterialSurface")
        combo.setCurrentText("Tertiary")
        assert window.project.barMaterialSurface=="Tertiary"
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest QML module needed")
@pytest.mark.parametrize("bar_motion",[True,False])
def test_real_bar_press_animates_without_stealing_action_and_popovers_transition(tmp_path,bar_motion):
    project=Project(widgets=[Widget("notes","left")],barMotion=bar_motion,motionDuration=400)
    apply_material_bar(project,"Pixel rail")
    project.barMotion=bar_motion
    output=generate(project,preview=True)
    source=output["Bar.qml"].replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 800",1)
    source=re.sub(r"    anchors \{[^}]*\}\n","",source,count=1)
    source=re.sub(r"    margins\.\w+:.*\n","",source)
    source=source.replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1)
    body,tail=source.rsplit("}",1)
    output["Bar.qml"]=body+"""
    Item {
        TestEvent { id: pointer }
        Timer {
            interval: 600; running: true
            onTriggered: {
                if(!pointer.mousePress(notesItem,notesItem.width/2,notesItem.height/2,Qt.LeftButton,Qt.NoModifier,10))
                    throw new Error("Real bar press failed");
            }
        }
        Timer {
            interval: 680; running: true
            onTriggered: {
                if(!notesItem.interactionDown)throw new Error("Passive state layer missed real press");
                if(Theme.barMotionEnabled && !(notesContainer.scale<1 && notesContainer.scale>.94))throw new Error("No intermediate spring press");
                if(notesItem.panelOpen)throw new Error("Feedback ran action before release");
                pointer.mouseRelease(notesItem,notesItem.width/2,notesItem.height/2,Qt.LeftButton,Qt.NoModifier,10);
            }
        }
        Timer {
            interval: 780; running: true
            onTriggered: {
                if(!notesItem.panelOpen || !notesItem.panelVisible)throw new Error("State layer swallowed popup action");
                if(Theme.barMotionEnabled && !(notesItem.panelReveal>0 && notesItem.panelReveal<1))throw new Error("Popover did not animate open");
                if(!Theme.barMotionEnabled && notesItem.panelReveal!==1)throw new Error("Bar reduced motion did not snap open");
            }
        }
        Timer { interval: 1400; running: true; onTriggered: notesItem.panelOpen=false }
        Timer {
            interval: 1500; running: true
            onTriggered: {
                if(Theme.barMotionEnabled && !(notesItem.panelVisible && notesItem.panelReveal>0 && notesItem.panelReveal<1))throw new Error("Popover did not animate closed");
                if(!Theme.barMotionEnabled && notesItem.panelVisible)throw new Error("Reduced motion left closing popup visible");
            }
        }
        Timer {
            interval: 2100; running: true
            onTriggered: {
                if(notesItem.panelVisible || notesItem.panelReveal!==0)throw new Error("Popover failed to finish closing");
                console.log("MATERIAL_BAR_POINTER_ANIMATION_OK");
            }
        }
    }
}
"""+tail
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log, log
    assert "MATERIAL_BAR_POINTER_ANIMATION_OK" in log,log
