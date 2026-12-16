import json
import math
from importlib.resources import files
from pathlib import Path

import pytest
from PySide6.QtQml import QJSEngine
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate
from qsgen.intrinsic_motion import LEGACY_PATTERNS, MOTION_PATTERNS, body_pose, shape_pose
from qsgen.model import Project


@pytest.mark.parametrize("pattern",MOTION_PATTERNS)
def test_native_and_editor_pose_math_match_and_form_a_seamless_loop(qt_application_lifetime,pattern):
    engine=QJSEngine()
    script=files("qsgen").joinpath("templates/WidgetMotion.js.j2").read_text()
    assert not engine.evaluate(script.replace(".pragma library","")).isError()
    poses=[]
    for i in range(41):
        phase=i/40*math.tau
        expected=body_pose(phase,pattern,.9)
        actual=json.loads(engine.evaluate(f"JSON.stringify(pose({phase},{json.dumps(pattern)},.9))").toString())
        assert actual==pytest.approx(expected,abs=1e-10)
        poses.append(expected)
    assert poses[0]==pytest.approx(poses[-1],abs=1e-10)
    assert all(p["scale"]==1 and p["x"]==p["y"]==p["rotation"]==0 for p in poses)
    assert max(p["morph"] for p in poses)>.8
    assert body_pose(1,pattern,0)==dict(scale=1,x=0,y=0,rotation=0,morph=0)


@pytest.mark.parametrize("legacy,current",LEGACY_PATTERNS.items())
def test_old_motion_settings_load_but_never_restore_the_removed_trails(legacy,current):
    project=Project(materialAmbientPattern=legacy)
    assert Project.from_json(project.to_json())==project
    output=generate(project)
    assert f'ambientPattern: "{current}"' in output["Theme.qml"]
    assert "ExpressiveAmbient.qml" not in output and "MotionGeometry.js" not in output
    assert "WidgetMotion.js" in output


def test_clock_dot_on_track_strips_and_motion_overlays_are_gone():
    assert not any(n.get("kind")=="seconds" for face in WIDGET_FACES["clock"].values() for n in face["layers"])
    output=generate(Project())
    assert "ExpressiveAmbient" not in output["FaceComposition.qml"]+output["Bar.qml"]
    assert "shapeMotion" in output["FaceDrawing.qml"]
    assert 'k==="seconds"' not in output["FaceDrawing.qml"]
    assert "WidgetSlider.qml" in output  # Real media/volume controls were not removed.


def test_keyboard_editing_settles_and_holds_the_actual_widget(tmp_path):
    project=Project(widgets=[])
    place_widget(project,"notes").appearance="expressive-soft"
    output=generate(project,preview=True)
    output=floating_desktop(output,"""
    function find(item,name) {
        if(item.objectName===name)return item;
        for(const child of item.children || []){const found=find(child,name);if(found)return found;}
        return null;
    }
    property real heldPhase: 0
    property string heldPose: ""
    Timer {
        interval: 800; running: true
        onTriggered: {
            const face=find(content.item,"widget-composition");
            if(face.shapeMorph<=0)throw new Error("Shape motion never started");
            find(content.item,"face-note-editor").forceActiveFocus();
            heldPhase=face.ambientPhase;
            heldPose=JSON.stringify(face.bodyPose);
        }
    }
    Timer {
        interval: 1300; running: true
        onTriggered: {
            const face=find(content.item,"widget-composition");
            if(!face.interactionHeld || face.ambientPhase!==heldPhase || JSON.stringify(face.bodyPose)!==heldPose)
                throw new Error("Focused editing target kept drifting");
            face.forceActiveFocus();
        }
    }
    Timer {
        interval: 1800; running: true
        onTriggered: {
            const face=find(content.item,"widget-composition");
            if(face.interactionHeld || face.ambientPhase<=heldPhase)
                throw new Error("Ordinary focus still suppresses idle motion");
            console.log("INTRINSIC_MOTION_EDITING_HOLD_OK");
        }
    }
""")
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "INTRINSIC_MOTION_EDITING_HOLD_OK" in log,log


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest needed")
def test_real_pointer_hover_and_ordinary_focus_do_not_suppress_intrinsic_motion(tmp_path):
    output=generate(Project(widgets=[]),preview=True)
    output["shell.qml"]="""
import QtQuick
import QtTest
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 600; implicitHeight: 420
        Item {
            id: scene; anchors.fill: parent
            TestEvent { id: pointer }
            property real phaseBeforeHover: 0
            FaceComposition {
                id: body; x: 40; y: 40; width: 360; height: 240
                role: "clock"; appearance: "expressive-soft"; values: ({time:"12:48",date:"Original sample"})
            }
            Timer { interval: 400; running: true; onTriggered: pointer.mouseMove(scene,550,370,10,Qt.NoButton,Qt.NoModifier) }
            Timer {
                interval: 1000; running: true
                onTriggered: {
                    if(body.interactionHeld || body.motionBlend<.99 || body.shapeMorph<=0)
                        throw new Error("Unhovered shape did not animate");
                    scene.phaseBeforeHover=body.ambientPhase;
                    pointer.mouseMove(body,body.width/2,body.height/2,10,Qt.NoButton,Qt.NoModifier);
                }
            }
            Timer {
                interval: 1400; running: true
                onTriggered: {
                    if(!(body.hoverProgress>0) || body.interactionHeld || body.ambientPhase<=scene.phaseBeforeHover)
                        throw new Error("Hover still suppresses the actual widget");
                    scene.phaseBeforeHover=body.ambientPhase;
                    body.forceActiveFocus();
                }
            }
            Timer {
                interval: 2200; running: true
                onTriggered: {
                    if(body.interactionHeld || body.ambientPhase<=scene.phaseBeforeHover)
                        throw new Error("Ordinary keyboard focus suppresses idle movement");
                    console.log("POINTER_INSPECTION_CONTINUES_OK");
                }
            }
        }
    }
}
"""
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "POINTER_INSPECTION_CONTINUES_OK" in log,log


def test_shape_families_use_different_motion_without_moving_readouts(qt_application_lifetime):
    engine=QJSEngine()
    script=files("qsgen").joinpath("templates/WidgetMotion.js.j2").read_text().replace(".pragma library","")
    engine.evaluate(script)
    for node in (dict(type="form",shape="flower"),dict(type="squircle"),dict(type="form",shape="leaf")):
        for phase in (0,.5,1.3,math.tau):
            actual=json.loads(engine.evaluate(f"JSON.stringify(shapePose({json.dumps(node)},{phase},.9))").toString())
            expected=shape_pose(node,phase,.9)
            for axis in ("glideX","glideY"):
                assert actual[axis]==pytest.approx(expected[axis])
            assert actual["spin"]==pytest.approx(expected["spin"])
            assert actual["morph"]==pytest.approx(expected["morph"])
            assert actual["rotating"]==expected["rotating"]
    flower=shape_pose(dict(type="form",shape="flower"),1,.9)
    square=shape_pose(dict(type="squircle"),1,.9)
    assert flower["rotating"] and flower["spin"]==.25 and flower["morph"]==0
    assert not square["rotating"] and square["spin"]==0 and "corners" not in square
    assert math.hypot(square["glideX"],square["glideY"])==pytest.approx(.9)
    assert body_pose(1)==dict(scale=1,x=0,y=0,rotation=0,morph=(1-math.cos(1))/2)


def test_slow_rotation_phase_is_separate_from_corner_and_morph_cycle():
    output=generate(Project())
    composition=output["FaceComposition.qml"]
    assert 'property: "rotationPhase"' in composition
    assert 'duration: Theme.ambientDuration*4*' in composition
    assert 'property: "ambientPhase"' in composition
    assert 'duration: Theme.ambientDuration*(' in composition
    assert Project().materialAmbientDuration*4==24000
    for phase in (0,1,2,4,8):
        state=shape_pose(dict(type="form",shape="bloom"),phase,1)
        assert state["spin"]==phase/4
        assert state["morph"]==0


def test_native_shape_pixels_change_but_centered_text_does_not(tmp_path):
    from PySide6.QtGui import QImage

    from qsgen.material_shapes import form

    output=generate(Project(widgets=[]),preview=True)
    definitions=[form("flower",0,0,1,1),dict(type="squircle",radius=36),form("pillow",0,0,1,1)]
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 760; implicitHeight: 260
        property real phase: 0
        NumberAnimation on phase { from: 0; to: Math.PI*2; duration: 6000; loops: Animation.Infinite; running: true }
        Row {
            spacing: 10
            Repeater {
                model: DEFINITIONS
                delegate: Item {
                    id: tile
                    required property var modelData
                    required property int index
                    width: 240; height: 240
                    FaceDrawing {
                        anchors.fill: parent; expressive: true; definition: tile.modelData
                        paper: Theme.material.primaryContainer
                        motionStrength: 1; motionPhase: window.phase; rotationPhase: window.phase/4
                        morph: (1-Math.cos(window.phase))*.5
                    }
                    Text {
                        anchors.centerIn: parent; text: "12:48"
                        font.pixelSize: 28; color: Theme.material.onPrimaryContainer
                    }
                    Timer { interval: 800; running: true; onTriggered: tile.grabToImage(r=>r.saveToFile(PREFIX+tile.index+"-a.png")) }
                    Timer { interval: 2200; running: true; onTriggered: tile.grabToImage(r=>r.saveToFile(PREFIX+tile.index+"-b.png")) }
                }
            }
        }
        id: window
    }
}
""".replace("DEFINITIONS",json.dumps(definitions)).replace("PREFIX",json.dumps(str(tmp_path)+"/"))
    log=run_quickshell(tmp_path,output,timeout=6)
    assert "Error:" not in log,log
    for index in range(3):
        a,b=(QImage(str(tmp_path/f"{index}-{frame}.png")) for frame in ("a","b"))
        assert not a.isNull() and not b.isNull()
        assert bytes(a.constBits())!=bytes(b.constBits()),index
        center_a,center_b=a.copy(70,98,100,44),b.copy(70,98,100,44)
        assert bytes(center_a.constBits())==bytes(center_b.constBits()),index


def test_actual_editor_selected_hovered_widget_keeps_moving_after_arrival(qt_application_lifetime):
    from PySide6.QtTest import QTest

    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        window.resize(1440,900)
        window.show()
        window.workspace.setCurrentIndex(1)
        window.place_desktop("clock")
        window.choose_desktop_appearance("clock","expressive-soft")
        window.select("clock")
        canvas=window.desktop_canvas
        QTest.qWait(500)
        rect=next(rect for rect,key in canvas.regions if key=="clock")
        QTest.mouseMove(canvas,rect.center().toPoint())
        canvas.setFocus()
        QTest.qWait(1800)  # Arrival and hover response must not make this pass.
        assert canvas.selection=="clock" and canvas.hover_key=="clock"
        assert canvas.motion_timer.isActive()
        snapshot=window.project.to_json()
        first=canvas.grab(rect.toRect()).toImage()
        phase=canvas.motion_phase
        QTest.qWait(1000)
        second=canvas.grab(rect.toRect()).toImage()
        assert canvas.motion_phase>phase
        assert bytes(first.constBits())!=bytes(second.constBits())
        assert window.project.to_json()==snapshot
        from qsgen import __version__
        assert window.version_label.text()==__version__ and __version__ in window.windowTitle()
        window.set_project("motion","Off")
        QTest.qWait(300)
        first=canvas.grab(rect.toRect()).toImage()
        QTest.qWait(500)
        second=canvas.grab(rect.toRect()).toImage()
        assert bytes(first.constBits())==bytes(second.constBits())
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()


def test_actual_gallery_keeps_animating_while_pointer_is_over_preview(qt_application_lifetime):
    from PySide6.QtTest import QTest

    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        window.resize(1440,900)
        window.show()
        window.workspace.setCurrentIndex(1)
        gallery=window.desktop_library
        gallery.tree.setCurrentItem(gallery.styles["clock","expressive-soft"])
        QTest.qWait(900)
        from PySide6.QtCore import QPoint
        QTest.mouseMove(gallery.preview,QPoint(gallery.preview.width()//2,8))
        QTest.qWait(2400)
        assert gallery.preview.underMouse() and gallery.renderer.hover_key=="clock"
        snapshot=window.project.to_json()
        first=gallery.preview.pixmap().toImage()
        QTest.qWait(1000)
        second=gallery.preview.pixmap().toImage()
        assert bytes(first.constBits())!=bytes(second.constBits())
        assert window.project.to_json()==snapshot
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()
