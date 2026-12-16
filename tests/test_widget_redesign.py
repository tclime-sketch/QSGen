import hashlib
import json
from pathlib import Path

import pytest
from PySide6.QtGui import QImage
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate
from qsgen.model import DESKTOP, Project


@pytest.mark.parametrize("role",["calendar","notes","todos","media"])
def test_document_architectures_have_distinct_geometry_without_color_or_typography(role):
    signatures=set()
    modes=set()
    for face in WIDGET_FACES[role].values():
        signatures.add(json.dumps([(n["type"],n["x"],n["y"],n["w"],n["h"]) for n in face["layers"]]))
        modes.update(n.get("mode") for n in face["layers"] if n["type"]=="slot")
        for node in face["layers"]:
            assert 0<=node["x"]<1 and 0<=node["y"]<1
            assert 0<node["w"]<=1-node["x"]+.001 and 0<node["h"]<=1-node["y"]+.001
    assert len(signatures)==len(DESKTOP_APPEARANCES)
    if role!="media":
        assert len(modes)>=10


@pytest.mark.parametrize("role",["calendar","notes","todos","media"])
@pytest.mark.parametrize("tone",["Light","Dark"])
@pytest.mark.parametrize("size",["normal","minimum"])
def test_all_complete_document_compositions_render_distinctly(tmp_path,role,tone,size):
    project=Project(widgets=[],motion="Off",materialTone=tone)
    card=place_widget(project,role)
    if role=="notes":
        card.props["initialText"]="An original sample.\n\nRoom for another thought."
    elif role=="todos":
        card.props["initialTasks"]="First original task\nSecond original task\nA little room to focus"
    width=DESKTOP[role]["minWidth"] if size=="minimum" else card.width
    height=DESKTOP[role]["minHeight"] if size=="minimum" else card.height
    output=generate(project,preview=True)
    component="Desktop"+role[0].upper()+role[1:]
    output["shell.qml"]="import QtQuick\nimport Quickshell\nShellRoot {\n"+"".join(f"""
    DesktopFrame {{
        widgetId: {json.dumps(role)}; cardTitle: {json.dumps(role)}
        appearanceName: {json.dumps(appearance)}
        initialWidth: {width}; initialHeight: {height}
        bodyComponent: Component {{ {component} {{}} }}
    }}
""" for appearance in DESKTOP_APPEARANCES)+"\n}"
    output=floating_desktop(output,"""
    Timer {
        interval: 1100; running: true
        onTriggered: surface.grabToImage(result=>{
            if(result.saveToFile(PREFIX+frame.appearanceName+".png"))console.log("COMPOSED:"+frame.appearanceName);
        })
    }
""".replace("PREFIX",json.dumps(str(tmp_path)+"/")))
    log=run_quickshell(tmp_path,output,timeout=10 if role=="calendar" else 4)
    assert "Error:" not in log and "Unable to assign" not in log,log
    if role=="notes":
        assert 'Binding loop detected for property "values"' not in log,log
    fingerprints=set()
    for appearance in DESKTOP_APPEARANCES:
        assert "COMPOSED:"+appearance in log,log
        image=QImage(str(tmp_path/(appearance+".png")))
        assert not image.isNull()
        fingerprints.add(hashlib.sha256(bytes(image.constBits())).hexdigest())
    assert len(fingerprints)==len(DESKTOP_APPEARANCES)


def test_ambient_loop_is_saved_validated_and_motion_off_is_authoritative():
    project=Project(materialAmbientMotion=False)
    assert Project.from_json(project.to_json()).materialAmbientMotion is False
    assert Project.from_json(Project().to_json()).materialAmbientMotion is True
    assert "ambientMotion: expressiveMotion && false" in generate(project)["Theme.qml"]
    project.materialAmbientMotion="yes"
    with pytest.raises(ValueError,match="Ambient motion"):
        project.validate()


def test_native_ambient_loop_runs_without_hover_and_stops_when_hidden_or_reduced(tmp_path):
    project=Project(widgets=[],motion="Lively")
    place_widget(project,"clock").appearance="outline"
    output=generate(project,preview=True)
    # Make the generated constant mutable solely to exercise live preference changes.
    output["Theme.qml"]=output["Theme.qml"].replace("readonly property string motion:","property string motion:")
    output=floating_desktop(output,"""
    function find(item) {
        if(item.ambientPhase!==undefined)return item;
        for(const child of item.children || []){const match=find(child);if(match)return match;}
        return null;
    }
    property real prior: 0
    Timer {
        interval: 700; running: true
        onTriggered: {
            const face=find(content.item);
            if(!face.ambientEnabled || face.ambientPhase<=0)throw new Error("No continuous idle motion");
            prior=face.ambientPhase;
        }
    }
    Timer {
        interval: 1100; running: true
        onTriggered: {
            const face=find(content.item);
            if(face.ambientPhase<=prior)throw new Error("Loop stopped after entry");
            face.visible=false;
        }
    }
    Timer {
        interval: 1400; running: true
        onTriggered: {
            const face=find(content.item);
            if(face.ambientEnabled || face.ambientPhase!==0)throw new Error("Hidden loop kept running");
            face.visible=true;
        }
    }
    Timer {
        interval: 1800; running: true
        onTriggered: {
            if(find(content.item).ambientPhase<=0)throw new Error("Visible loop failed to resume");
            Theme.motion="Off";
        }
    }
    Timer {
        interval: 2000; running: true
        onTriggered: {
            const face=find(content.item);
            if(face.ambientEnabled || face.ambientPhase!==0)throw new Error("Motion Off did not stop the loop");
            console.log("AMBIENT_LOOP_LIFECYCLE_OK");
        }
    }
""")
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "AMBIENT_LOOP_LIFECYCLE_OK" in log,log


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest needed")
def test_calendar_pointer_selection_is_shared_between_poster_and_month_and_today_resets_it(tmp_path):
    project=Project(widgets=[],motion="Off")
    place_widget(project,"calendar").appearance="soft-square"
    output=generate(project,preview=True)
    output["FaceComposition.qml"]=output["FaceComposition.qml"].replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1).replace("    id: face","""
    id: face
    TestEvent { id: pointer }
    function readers(item,result) {
        if(item.selectDay!==undefined)result.push(item);
        for(const child of item.children || [])readers(child,result);
        return result;
    }
    function find(name,item) {
        if(item.objectName===name)return item;
        for(const child of item.children || []){const found=find(name,child);if(found)return found;}
        return null;
    }
    function selectLeapDay() {
        const reader=readers(face,[]).find(r=>r.mode==="month");
        const target=find("calendar-day-29",reader);
        return pointer.mouseClick(target,target.width/2,target.height/2,Qt.LeftButton,Qt.NoModifier,10);
    }
""",1)
    output=floating_desktop(output,"""
    function findFace(item) {
        if(item.selectLeapDay!==undefined)return item;
        for(const child of item.children || []){const found=findFace(child);if(found)return found;}
        return null;
    }
    Timer {
        interval: 700; running: true
        onTriggered: {const face=findFace(content.item);face.dataModel.year=2028;face.dataModel.month=1;}
    }
    Timer {
        interval: 1000; running: true
        onTriggered: {
            const face=findFace(content.item);
            if(!face.selectLeapDay())throw new Error("Cannot click leap day");
            if(!face.readers(face,[]).every(r=>r.selected===29 && r.count===29))throw new Error("Calendar views lost shared selection");
            face.dispatch("today");
        }
    }
    Timer {
        interval: 1400; running: true
        onTriggered: {
            const face=findFace(content.item),now=new Date();
            if(face.dataModel.month!==now.getMonth() || face.dataModel.year!==now.getFullYear())throw new Error("Today did not restore real month");
            if(!face.readers(face,[]).every(r=>r.selected===now.getDate()))throw new Error("Today retained stale selected date");
            console.log("SHARED_CALENDAR_SELECTION_OK");
        }
    }
""")
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "SHARED_CALENDAR_SELECTION_OK" in log,log
