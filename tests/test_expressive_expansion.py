"""Visible steady-state motion and additional architectures, not phase-only checks."""
import hashlib
import json
import re

import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QImage, QPainter
from test_bar_clicks import click_bar_popup
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.bar_design import MATERIAL_BAR_PRESETS
from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.expressive_pack import EXTRA_STYLES
from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate
from qsgen.intrinsic_motion import MOTION_PATTERNS, animated_shape
from qsgen.material import apply_material_bar
from qsgen.model import DESKTOP, Project, Widget
from qsgen.ui.faces import paint_face
from qsgen.ui.preview import draw_bar

MODERN_PRESETS=tuple(k for k,v in MATERIAL_BAR_PRESETS.items() if v[0]!="Classic")


@pytest.mark.parametrize("role",[key for key in DESKTOP if key not in ("lyrics","visualizer")])
def test_every_native_appearance_has_visible_steady_state_motion_without_hover(tmp_path,role):
    project=Project(widgets=[])
    card=place_widget(project,role)
    output=generate(project,preview=True)
    component="Desktop"+role[0].upper()+role[1:]
    output["shell.qml"]="import QtQuick\nimport Quickshell\nShellRoot {\n"+"".join(f"""
    DesktopFrame {{
        widgetId: {json.dumps(role)}; cardTitle: {json.dumps(role)}
        appearanceName: {json.dumps(appearance)}
        initialWidth: {card.width}; initialHeight: {card.height}
        bodyComponent: Component {{ {component} {{}} }}
    }}
""" for appearance in DESKTOP_APPEARANCES)+"\n}"
    output=floating_desktop(output,"""
    function find(item) {
        if(item.objectName==="widget-composition")return item;
        for(const child of item.children || []){const found=find(child);if(found)return found;}
        return null;
    }
    property string firstPose: ""
    property string frozenValues: ""
    function capture(suffix) {
        const motion=find(content.item);
        if(!motion || !motion.visible || motion.ambientPhase<=0)throw new Error("Missing widget motion");
        const pose=String(motion.shapeMorph);
        if(suffix==="-a"){
            firstPose=pose;
            motion.values=JSON.parse(JSON.stringify(motion.values));
            frozenValues=JSON.stringify(motion.values);
        }else{
            if(pose===firstPose)throw new Error("Shape animation stopped");
            if(motion.rotation!==0)throw new Error("Text/readouts are wobbling");
            if(JSON.stringify(motion.values)!==frozenValues)throw new Error("Motion changed a data value");
        }
        surface.grabToImage(result=>result.saveToFile(PREFIX+frame.appearanceName+suffix+".png"));
    }
    Timer { interval: 1500; running: true; onTriggered: capture("-a") }
    Timer { interval: 2300; running: true; onTriggered: capture("-b") }
""".replace("PREFIX",json.dumps(str(tmp_path)+"/")))
    # All whole widgets repaint, not a tiny overlay. Leave the software
    # renderer enough time to finish both asynchronous captures under test load.
    log=run_quickshell(tmp_path,output,timeout=12 if role=="calendar" else 8)
    assert "Error:" not in log and "Unable to assign" not in log,log
    for appearance in DESKTOP_APPEARANCES:
        a,b=(QImage(str(tmp_path/(appearance+suffix+".png"))).convertToFormat(QImage.Format_RGBA8888) for suffix in ("-a","-b"))
        assert not a.isNull() and not b.isNull(),appearance
        x,y=bytes(a.constBits()),bytes(b.constBits())
        # Compare the actual widget, not a separately painted decorative layer.
        changed=sum(max(abs(x[i+j]-y[i+j]) for j in range(4))>24 for i in range(0,len(x),4))
        shapes=any(animated_shape(n) for n in WIDGET_FACES[role][appearance]["layers"])
        if shapes:
            assert changed>=60,(role,appearance,changed)


@pytest.mark.parametrize("pattern",MOTION_PATTERNS)
def test_editor_motion_is_visible_seamless_and_reduced_motion_is_static(pattern):
    project=Project(materialAmbientPattern=pattern,materialTone="Dark")
    card=place_widget(project,"clock")
    card.appearance="expressive-soft"
    def frame(seconds):
        image=QImage(360,240,QImage.Format_ARGB32)
        image.fill(0)
        painter=QPainter(image)
        paint_face(painter,card,QRectF(0,0,360,240),project.colors,1,project,phase=seconds)
        painter.end()
        return bytes(image.constBits())
    assert frame(1)!=frame(1.7)
    assert frame(1)==frame(7)
    project.motion="Off"
    assert frame(1)==frame(1.7)


@pytest.mark.parametrize("preset",MODERN_PRESETS)
def test_new_bar_architectures_keep_real_pointer_activation_and_popup_anchors(tmp_path,preset):
    log=click_bar_popup(tmp_path,"floating","launcher","WidgetLauncher","center",preset=preset)
    assert "APPS_CLICK_OPEN_OK" in log and "APPS_CLICK_CLOSE_OK" in log,log


@pytest.mark.parametrize("tone",["Light","Dark"])
def test_editor_bar_architectures_render_distinctly_and_preserve_centered_clock(qt_application_lifetime,tone):
    fingerprints=set()
    for preset in MODERN_PRESETS:
        project=Project(materialTone=tone,widgets=[Widget("launcher","left"),Widget("clock","center"),Widget("volume","right")])
        before=project.widgets.copy()
        apply_material_bar(project,preset)
        image=QImage(1100,100,QImage.Format_ARGB32)
        image.fill(0)
        painter=QPainter(image)
        hits,_=draw_bar(painter,QRectF(0,0,1100,project.height),project)
        painter.end()
        clock=next(rect for rect,key in hits if key=="clock")
        assert abs(clock.center().x()-550)<=1
        assert project.widgets==before
        assert not image.isNull()
        fingerprints.add(hashlib.sha256(bytes(image.constBits())).hexdigest())
    assert len(fingerprints)==len(MODERN_PRESETS)==22


def test_new_options_roundtrip_and_old_projects_keep_their_bar_architecture():
    project=Project(materialAmbientPattern="Ribbon",materialAmbientStrength=100,materialAmbientDuration=4000)
    place_widget(project,"notes").appearance="expressive-bento"
    apply_material_bar(project,"Orbit hub")
    restored=Project.from_json(project.to_json())
    assert restored==project
    data=json.loads(project.to_json())
    del data["barComposition"],data["barClockPresentation"]
    old=Project.from_json(json.dumps(data))
    assert old.barComposition=="Classic" and old.barClockPresentation=="Inline"
    assert old.widgets==project.widgets and old.desktopWidgets==project.desktopWidgets
    assert set(EXTRA_STYLES)<DESKTOP_APPEARANCES.keys()


def test_added_visualizers_remain_audio_driven_unboxed_and_click_through():
    project=Project(widgets=[])
    place_widget(project,"visualizer").appearance="expressive-bento"
    output=generate(project,preview=True)
    assert "ExpressiveAmbient" not in output["DesktopVisualizer.qml"]
    assert "mask: Region { id: inputRegion; item: frame.frameless ? null : surface }" in output["DesktopFrame.qml"]
    assert all(not WIDGET_FACES["visualizer"][key]["layers"] for key in EXTRA_STYLES)
    source=output["WidgetVisualizer.qml"]
    for _,shape in EXTRA_STYLES.values():
        assert json.dumps(shape) in source
    assert not re.search(r"Math\.sin\([^)]*(?:Date|phase|time)",source)


@pytest.mark.parametrize("preset",MODERN_PRESETS)
def test_native_bar_center_overflow_and_motion_lifecycle(tmp_path,preset):
    project=Project(widgets=[Widget("launcher","left"),Widget("activeWindow","left",props={"width":500}),
                             Widget("clock","center"),Widget("battery","right",props={"width":500}),
                             Widget("controlcenter","right")])
    apply_material_bar(project,preset)
    output=generate(project,preview=True)
    output["Theme.qml"]=output["Theme.qml"].replace("readonly property string motion:","property string motion:")
    bar=re.sub(r"    anchors \{[^}]*\}\n","",output["Bar.qml"],count=1)
    bar=re.sub(r"    margins\.\w+:.*\n","",bar)
    bar=bar.replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 480",1)
    body,tail=bar.rsplit("}",1)
    output["Bar.qml"]=body+"""
    Item {
        property real stoppedPhase: 0
        Timer {
            interval: 600; running: true
            onTriggered: {
                // Qt's default centered anchors round fractional text widths
                // to the nearest pixel; that is not a displaced center zone.
                if(Math.abs(centerZone.x+centerZone.width/2-bar.width/2)>.51)
                    throw new Error("Clock lost absolute center");
                if(leftZone.x+leftZone.width>centerZone.x || centerZone.x+centerZone.width>rightZone.x)
                    throw new Error("Overlapping zones");
                if(!leftScroll.interactive || !rightScroll.interactive)
                    throw new Error("Overflow stopped being scrollable");
                leftScroll.contentX=leftScroll.contentWidth-leftScroll.width;
                rightScroll.contentX=0;
                if(leftScroll.contentX<=0)throw new Error("Hidden left controls unreachable");
                if(bar.ambientPhase<=0)throw new Error("No steady bar motion");
                bar.visible=false;
            }
        }
        Timer { interval: 900; running: true; onTriggered: parent.stoppedPhase=bar.ambientPhase }
        Timer {
            interval: 1200; running: true
            onTriggered: {
                if(bar.ambientPhase!==parent.stoppedPhase)throw new Error("Hidden bar kept animating");
                bar.visible=true;
            }
        }
        Timer { interval: 1700; running: true; onTriggered: Theme.motion="Off" }
        Timer { interval: 1900; running: true; onTriggered: parent.stoppedPhase=bar.ambientPhase }
        Timer {
            interval: 2200; running: true
            onTriggered: {
                if(Theme.barAmbientMotion || bar.ambientPhase!==parent.stoppedPhase)
                    throw new Error("Reduced motion failed to stop the bar");
                console.log("BAR_CENTER_OVERFLOW_MOTION_OK");
            }
        }
    }
}
"""+tail
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "BAR_CENTER_OVERFLOW_MOTION_OK" in log,log
