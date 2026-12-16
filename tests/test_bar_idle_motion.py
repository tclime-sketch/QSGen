import json
import math
import re
from importlib.resources import files
from pathlib import Path

import pytest
from PySide6.QtGui import QImage
from PySide6.QtQml import QJSEngine
from test_quickshell_runtime import run_quickshell

from qsgen.bar_design import MATERIAL_BAR_PRESETS
from qsgen.generator import generate
from qsgen.intrinsic_motion import bar_pose
from qsgen.material import apply_material_bar
from qsgen.model import Project, Widget


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest needed")
@pytest.mark.parametrize("preset",["Flower market","Lagoon","Sea foam","Lanterns"])
def test_lyrics_and_media_reader_stop_petals_but_not_adjacent_controls(tmp_path,preset):
    project=Project(widgets=[Widget("lyrics","left",props={"source":"Off"}),
                            Widget("media","center",props={"lyricsSource":"Local LRC"}),
                            Widget("notes","right")],pulseBar=True,pulseDesktop=True)
    apply_material_bar(project,preset)
    output=generate(project,preview=True)
    output["Pulse.qml"]=output["Pulse.qml"].replace("running: bus.listeners>0\n","running: false\n")
    bar=re.sub(r"    anchors \{[^}]*\}\n","",output["Bar.qml"],count=1)
    bar=re.sub(r"    margins\.\w+:.*\n","",bar)
    bar=bar.replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 1400",1)
    output["Bar.qml"]="import QtTest\n"+bar.rsplit("}",1)[0]+"""
    TestEvent { id: pointer }
    FloatingWindow {
        implicitWidth: 360; implicitHeight: 240
        FaceComposition {
            id: player; anchors.fill: parent; role: "media"; appearance: "nocturne"
            dataModel: mediaItem; values: ({track:"Title",artist:"Artist"})
        }
    }
    Timer {
        interval: 700; running: true; repeat: true
        property int step: 0
        property real neighbor: 0
        function grab(suffix) {
            lyricsContainer.grabToImage(r=>r.saveToFile(PREFIX+"lyrics"+suffix+".png"));
            mediaContainer.grabToImage(r=>r.saveToFile(PREFIX+"media"+suffix+".png"));
            player.grabToImage(r=>r.saveToFile(PREFIX+"desktop"+suffix+".png"));
        }
        onTriggered: {
            step++;
            if(step===1){
                if(!lyricsContainer.blossom || !mediaContainer.blossom || !player.ambientEnabled ||
                   !mediaContainer.ambientEnabled || Pulse.listeners!==3)throw new Error("Missing animated neighbors");
                mediaItem.toggleLyrics();
                neighbor=notesContainer.idlePhase;
                pointer.mouseMove(lyricsItem,12,12,10,Qt.NoButton,Qt.NoModifier);
            }
            if(step===2){
                if(!lyricsItem.interactionHovered || Pulse.listeners!==1 || player.motionBlend ||
                   mediaContainer.ambientEnabled || lyricsContainer.ambientEnabled)throw new Error("Reader still moving");
                grab("a");
            }
            if(step===3){
                lyricsItem.actionPressed=true;
                if(lyricsContainer.scale!==1)throw new Error("Pressed reader scaled");
                lyricsItem.actionPressed=false;
                Pulse.acceptFrame(Array(24).fill(96).join(";"));
            }
            if(step===4){
                if(player.hoverProgress || player.ambientPhase || notesContainer.idlePhase===neighbor)
                    throw new Error("Unexpected motion while reading");
                grab("b");
            }
            if(step===5)mediaItem.toggleLyrics();
            if(step===6){
                if(!player.ambientPhase || !mediaContainer.ambientEnabled || Pulse.listeners!==3)
                    throw new Error("Media did not resume");
                console.log("READER_MOTION_OK");Qt.quit();
            }
        }
    }
}
""".replace("PREFIX",json.dumps(str(tmp_path)+"/"))
    log=run_quickshell(tmp_path,output,timeout=8)
    assert "READER_MOTION_OK" in log and "Error:" not in log and "Binding loop" not in log,log
    for surface in ("lyrics","media","desktop"):
        a,b=(QImage(str(tmp_path/f"{surface}{suffix}.png")) for suffix in "ab")
        assert not a.isNull() and a==b,surface


def test_native_and_editor_bar_item_pose_math_match(qt_application_lifetime):
    engine=QJSEngine()
    script=files("qsgen").joinpath("templates/WidgetMotion.js.j2").read_text().replace(".pragma library","")
    assert not engine.evaluate(script).isError()
    for i in range(41):
        phase=i/40*math.tau
        actual=json.loads(engine.evaluate(f"JSON.stringify(barPose({phase},.9))").toString())
        assert actual==pytest.approx(bar_pose(phase,.9),abs=1e-10)
    assert bar_pose(0)==bar_pose(math.tau)


@pytest.mark.parametrize("preset",[None,"Stair rail","Lagoon","Sea foam","Bookends"])
def test_actual_native_bar_items_move_and_hold_for_open_popovers(tmp_path,preset):
    project=Project(materialAmbientMotion=False,widgets=[Widget("notes","left"),Widget("clock","center"),Widget("todos","right")])
    if preset:
        apply_material_bar(project,preset)
    output=generate(project,preview=True)
    output["Theme.qml"]=output["Theme.qml"].replace("readonly property string motion:","property string motion:")
    output["WidgetClock.qml"]=output["WidgetClock.qml"].replace(
        "text: Qt.formatDateTime(clock.date, format)",'text: "12:48"')
    source=re.sub(r"    anchors \{[^}]*\}\n","",output["Bar.qml"],count=1)
    source=re.sub(r"    margins\.\w+:.*\n","",source)
    source=source.replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 900",1)
    source=source.replace("    BarSurface {","    Item { id: captureRoot; anchors.fill: parent\n    BarSurface {",1)
    body,tail=source.rsplit("}",1)
    output["Bar.qml"]=body+"\n    }\n"+"""
    property real priorRadius: 1
    property real priorTide: 0
    property real heldPhase: 0
    Timer {
        interval: 700; running: true
        onTriggered: {
            priorRadius=notesContainer.radius;
            priorTide=notesContainer.idlePose.tide;
            notesContainer.grabToImage(r=>r.saveToFile(PREFIX+"a.png"));
        }
    }
    Timer {
        interval: 1200; running: true
        onTriggered: {
            if(notesContainer.radius!==priorRadius)throw new Error("Bar corners changed");
            if(Math.abs(notesContainer.idlePose.tide-priorTide)<.035)throw new Error("Bar fill stopped");
            if(notesContainer.scale!==1 || notesContainer.rotation!==0)throw new Error("Bar text is wobbling");
            notesContainer.grabToImage(r=>{
                r.saveToFile(PREFIX+"b.png");
                notesItem.activate();
                heldPhase=notesContainer.idlePhase;
            });
        }
    }
    Timer {
        interval: 1700; running: true
        onTriggered: {
            if(!notesItem.panelExpanded || notesContainer.idlePhase!==heldPhase)
                throw new Error("Popover anchor kept moving");
            notesItem.activate();
        }
    }
    Timer {
        interval: 2200; running: true
        onTriggered: {
            if(notesContainer.idlePhase<=heldPhase)throw new Error("Bar idle motion did not resume");
            Theme.motion="Off";
        }
    }
    Timer {
        interval: 2600; running: true
        onTriggered: {
            if(notesContainer.idlePose.scale!==1 || notesContainer.idlePose.y!==0 || notesContainer.rotation!==0)
                throw new Error("Reduced motion failed for bar items");
            console.log("BAR_ITEM_IDLE_AND_POPOVER_HOLD_OK");
        }
    }
}
""".replace("PREFIX",json.dumps(str(tmp_path)+"/"))+tail
    log=run_quickshell(tmp_path,output,timeout=6)
    assert "Error:" not in log and "BAR_ITEM_IDLE_AND_POPOVER_HOLD_OK" in log,log
    a,b=(QImage(str(tmp_path/(name+".png"))) for name in ("a","b"))
    assert not a.isNull() and not b.isNull()
    before,after=(bytes(im.convertToFormat(QImage.Format_RGBA8888).constBits()) for im in (a,b))
    assert sum(abs(x-y)>10 for x,y in zip(before,after))>120


@pytest.mark.parametrize("preset",MATERIAL_BAR_PRESETS)
def test_editor_bar_fills_move_with_fixed_hit_regions_and_respect_switches(qt_application_lifetime,preset):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QPainter

    from qsgen.ui.preview import draw_bar

    project=Project(materialAmbientMotion=False,widgets=[Widget("notes","left"),Widget("clock","center"),Widget("todos","right")])
    apply_material_bar(project,preset)
    assert Project.from_json(project.to_json())==project
    def frame(seconds):
        image=QImage(980,project.height,QImage.Format_RGBA8888)
        image.fill(0)
        with QPainter(image) as p:
            regions,overflow=draw_bar(p,QRectF(image.rect()),project,phase=seconds)
        assert not overflow
        return regions,image.copy(regions[0][0].toRect())
    first,a=frame(.3)
    second,b=frame(2.6)
    assert first==second and a!=b
    for switch,value in (("barAmbientMotion",False),("barMotion",False),("motion","Off"),("materialMotion",0)):
        before=getattr(project,switch)
        setattr(project,switch,value)
        assert frame(.3)==frame(2.6)
        setattr(project,switch,before)


@pytest.mark.parametrize("shape,corners", [
    ("Square", (True, True, True, True)),
    ("Chamfer", (False, False, False, False)),
    ("Pointed", (False, False, False, False)),
    ("Slanted", (False, True, False, True)),
])
def test_angular_item_accent_and_pressed_feedback_stay_inside_cut(tmp_path,qt_application_lifetime,shape,corners):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QPainter

    from qsgen.ui.preview import draw_bar

    project = Project(widgets=[Widget("notes","center",props={"width":126},itemStyle="Tonal")],motion="Off")
    apply_material_bar(project,"Keyline")
    project.barMaterialShape = shape
    project.barAccentEdge = "Top"
    project.barAccentThickness = 4
    project.borderWidth = 2
    project.barWidthPercent = 100
    image = QImage(400,project.height,QImage.Format_RGBA8888)
    image.fill(0)
    with QPainter(image) as painter:
        painter.setRenderHint(QPainter.Antialiasing)
        regions,overflow = draw_bar(painter,QRectF(image.rect()),project)
    assert not overflow
    editor = image.copy(regions[0][0].toRect())
    output = generate(project,preview=True)
    bar = re.sub(r"    anchors \{[^}]*\}\n","",output["Bar.qml"],count=1)
    bar = re.sub(r"    margins\.\w+:.*\n","",bar)
    bar = bar.replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 400",1)
    output["Bar.qml"] = bar.rsplit("}",1)[0]+"""
    Timer {
        running:true;repeat:true;interval:300;property int step:0
        onTriggered: {
            if(step++===0)notesItem.actionPressed=true;
            else {
                if(notesSlot.width!==126 || notesItem.width!==126 || notesItem.scale!==1 || notesContainer.scale>=1)
                    throw new Error("Press moved a hit target");
                notesContainer.grabToImage(r=>{r.saveToFile(OUT);Qt.quit();});
            }
        }
    }
}
""".replace("OUT",json.dumps(str(tmp_path/"pressed.png")))
    log = run_quickshell(tmp_path,output)
    assert "Error:" not in log and "Binding loop" not in log, log
    native = QImage(str(tmp_path/"pressed.png"))
    assert editor.size()==native.size()
    for frame in (editor,native):
        x,y = frame.width()-2,frame.height()-2
        assert tuple(frame.pixelColor(a,b).alpha()>128 for a,b in [(1,1),(x,1),(x,y),(1,y)])==corners
        assert frame.pixelColor(x//2,1).alpha()>220
        if shape in ("Pointed","Chamfer"):
            assert (frame.pixelColor(1,8).alpha()>128)==(shape=="Chamfer")


def test_narrow_bar_shrinks_media_text_before_scrolling_and_centers_mixed_heights(tmp_path):
    project = Project(widgets=[Widget("clock","left"),Widget("media","left"),Widget("clock","center",instance=2),
                               Widget("battery","right",props={"width":100})])
    apply_material_bar(project,"Observatory")
    output = generate(project,preview=True)
    bar = re.sub(r"    anchors \{[^}]*\}\n","",output["Bar.qml"],count=1)
    bar = re.sub(r"    margins\.\w+:.*\n","",bar)
    bar = bar.replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 1000",1)
    output["Bar.qml"] = bar.rsplit("}",1)[0]+"""
    Timer {
        running:true;interval:600
        onTriggered: {
            if(leftScroll.interactive || mediaItem.width>=mediaItem.implicitWidth ||
               mediaItem.width-mediaItem.symbolWidth-2*mediaItem.barInset-mediaItem.trailingWidth<32)
                throw new Error("Media did not adapt to the available space");
            if(clockSlot.height<=mediaSlot.height ||
               Math.abs(clockSlot.y+clockSlot.height/2-mediaSlot.y-mediaSlot.height/2)>.5)
                throw new Error("Mismatched control center lines");
            if(batteryItem.width!==100 || Math.abs(centerZone.x+centerZone.width/2-bar.width/2)>.5)
                throw new Error("Lost fixed width or middle alignment");
            console.log("ADAPTIVE_WIDTH_OK");Qt.quit();
        }
    }
}
"""
    log = run_quickshell(tmp_path,output)
    assert "ADAPTIVE_WIDTH_OK" in log and "Binding loop" not in log,log


def test_tight_zone_keeps_transport_visible_and_restores_labels_when_widened(tmp_path):
    project = Project(widgets=[Widget("launcher","left"),Widget("workspaces","left"),Widget("media","left"),
                               Widget("clock","center"),Widget("controlcenter","right",props={"label":"Mixer"})])
    apply_material_bar(project,"Arrowhead")
    output = generate(project,preview=True)
    bar = re.sub(r"    anchors \{[^}]*\}\n","",output["Bar.qml"],count=1)
    bar = re.sub(r"    margins\.\w+:.*\n","",bar)
    bar = bar.replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 800",1)
    output["Bar.qml"] = bar.rsplit("}",1)[0]+"""
    Timer {
        running: true; interval: 450; repeat: true; property int step: 0
        onTriggered: {
            if(leftScroll.interactive || mediaSlot.x+mediaSlot.width>leftScroll.width+.5 ||
               mediaItem.width<mediaItem.trailingWidth+2*mediaItem.barInset+mediaItem.symbolWidth+32)
                throw new Error("Transport needs scrolling");
            if(controlcenterItem.compactIcon)throw new Error("Custom label was lost");
            if(!step++){
                if(!launcherItem.compactIcon || !workspacesItem.compactIcon)
                    throw new Error("Default buttons failed to compact");
                leftZone.Window.window.width=1440;
            } else {
                if(launcherItem.compactIcon || workspacesItem.compactIcon ||
                   mediaItem.width!==mediaItem.implicitWidth)throw new Error("Labels did not return");
                console.log("COMPACT_OK");Qt.quit();
            }
        }
    }
}
"""
    log = run_quickshell(tmp_path,output)
    assert "COMPACT_OK" in log and "Binding loop" not in log and "Error:" not in log,log
