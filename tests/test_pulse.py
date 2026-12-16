import json
import os
import re
import sys

import pytest
from PySide6.QtCore import QProcess, QTimer
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from test_quickshell_runtime import run_quickshell

from qsgen.generator import generate
from qsgen.model import PULSE_STYLES, DesktopWidget, Project, Widget
from qsgen.ui.pulse_studio import PulseStudio
from qsgen.ui.window import MainWindow


def test_legacy_projects_stay_quiet_and_copies_route_independently():
    saved=json.loads(Project().to_json())
    for key in list(saved):
        if key.startswith("pulse"):
            del saved[key]
    for w in saved["widgets"]:
        del w["props"]["pulseBand"]
    p=Project.from_json(json.dumps(saved))
    assert not p.pulseBar and not p.pulseDesktop and "cava.conf" not in generate(p)
    p.pulseDesktop=True
    p.pulseInput="PulseAudio"
    p.desktopWidgets=[DesktopWidget("lyrics",instance=i,props={"pulseBand":b})
                      for i,b in enumerate(("Bass","Mids","Off"),1)]
    assert Project.from_json(p.to_json())==p
    files=generate(p)
    assert "method = pulse" in files["cava.conf"]
    assert 'pulseBand: "Mids"' in files["DesktopLyrics_2.qml"]
    for key,value in (("pulseGain",0),("pulseRelease",-1),("pulseStyle","invalid"),("pulseDesktop",1),
                      ("pulseInput","pipewire\nsource = mic")):
        with pytest.raises(ValueError):
            Project.from_json(json.dumps(saved|{key:value}))


def test_studio_one_undo_cancel_and_monitor_shutdown(qt_application_lifetime,tmp_path,monkeypatch):
    executable=tmp_path/"cava"
    executable.write_text(f"#!{sys.executable}\nimport time\nfor i in range(120):\n"
                          "    print('82;'*7+'0;'*17,flush=True)\n    time.sleep(.025)\n")
    executable.chmod(0o755)
    monkeypatch.setenv("PATH",str(tmp_path)+os.pathsep+os.environ["PATH"])
    w=MainWindow()
    before=w.project.to_json()
    studio=PulseStudio(w.project,w)
    studio.show()
    assert studio.process.state()==QProcess.NotRunning
    studio.preset("Club")
    studio.listen.click()
    QTest.qWait(550)
    assert studio.stage.levels.low>.8 and studio.stage.levels.high==0
    studio.reject()
    assert studio.process.state()==QProcess.NotRunning and not studio.timer.isActive()
    assert not studio.temp and w.project.to_json()==before

    def use():
        dialog=QApplication.activeModalWidget()
        dialog.preset("Afterglow")
        dialog.accept()

    QTimer.singleShot(50,use)
    w.pulse_button.click()
    assert w.project.pulseDesktop and w.project.pulseBar and w.project.pulseStyle=="Halo"
    w.undo_project()
    assert w.project.to_json()==before
    w.close()


def test_slow_release_does_not_swallow_repeated_kicks(tmp_path):
    files=generate(Project(widgets=[],pulseRelease=500,pulseGain=155))
    files["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    Timer {
        running:true;interval:50
        onTriggered:{
            let hits=0,now=1000;
            for(let beat=0;beat<12;beat++){
                for(const bass of [.36,.6,.7,.68,.62,.56,.47,.38,.28,.23,.22,.21]){
                    Pulse.advance(Array(7).fill(bass).concat(Array(17).fill(.25)),now);
                    if(Pulse.lastHit===now)hits++;
                    now+=25;
                }
            }
            if(hits!==12)throw new Error("Expected 12 transients, got "+hits);
            console.log("ONSET_OK");Qt.quit();
        }
    }
}
"""
    log=run_quickshell(tmp_path,files)
    assert "ONSET_OK" in log and "Error:" not in log,log


def test_native_spectrum_sharing_onsets_and_stop(tmp_path,monkeypatch):
    launches=tmp_path/"launches"
    executable=tmp_path/"cava"
    executable.write_text(f"""#!{sys.executable}
import time
with open({str(launches)!r},'a') as f:f.write('started\\n')
for _ in range(20):
    print('80;'*7+'0;'*17,flush=True)
    time.sleep(.025)
time.sleep(10)
""")
    executable.chmod(0o755)
    monkeypatch.setenv("PATH",str(tmp_path)+os.pathsep+os.environ["PATH"])
    files=generate(Project(widgets=[Widget("visualizer","left")],pulseRelease=75))
    files["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 480; implicitHeight: 160
        WidgetVisualizer { id: a; width:240;height:160 }
        WidgetVisualizer { id: b; x:240;width:240;height:160 }
        PulseTap { id: low; active:true; band:"Bass" }
        PulseTap { id: high; active:true; band:"Treble" }
        PulseTap { id: disabled; active:true; band:"Off" }
        PulseTap { id: beat; active:true; band:"Beat"; property int hits:0
            property bool struck:level>.6
            onStruckChanged:if(struck)hits++
        }
        Timer {
            interval:50; running:true; repeat:true; property int count:0
            onTriggered:{
                if(count===0 && low.level<.4)return;
                count++;
                if(count===3){
                    if(a.levels[0]!==.8 || b.levels[0]!==.8 || a.levels[20]!==0 ||
                       Pulse.listeners!==5 || high.level!==0 || disabled.level!==0 || beat.hits!==1)
                        throw new Error("Shared levels or routing failed");
                    Pulse.acceptFrame("bad;frame;");
                    if(!low.level)throw new Error("Malformed sample disturbed playback");
                    a.captureAudio=false;
                }
                if(count===6 && (Pulse.listeners!==4 || a.levels[0]!==0 || !b.levels[0] || beat.level>.1))
                    throw new Error("Capture switch or transient release failed");
                if(count===29){
                    if(Pulse.bands || b.levels[0]!==0 || beat.hits!==1)throw new Error("Stale frame or false beat");
                    low.active=false;high.active=false;beat.active=false;b.visible=false;
                }
                if(count===33){
                    if(Pulse.listeners || Pulse.monitor.running)throw new Error("Leaked analyser");
                    console.log("PULSE_SHARED_OK");Qt.quit();
                }
            }
        }
    }
}
"""
    log=run_quickshell(tmp_path,files,timeout=5)
    assert "PULSE_SHARED_OK" in log and "Error:" not in log,log
    assert launches.read_text()=="started\n"


@pytest.mark.parametrize("style",PULSE_STYLES)
def test_native_audio_changes_pixels_not_controls_and_respects_motion(tmp_path,style):
    p=Project(widgets=[Widget("notes","left",props={"pulseBand":"Bass"}),
                       Widget("notes","right",instance=2,props={"pulseBand":"Treble"})],
              desktopWidgets=[DesktopWidget("clock")],pulseBar=True,pulseDesktop=True,pulseStyle=style)
    files=generate(p)
    files["Pulse.qml"]=files["Pulse.qml"].replace("running: bus.listeners>0\n","running: false\n")
    files["Theme.qml"]=files["Theme.qml"].replace("readonly property string motion:","property string motion:")
    files["shell.qml"]="import Quickshell\nShellRoot { Bar {} }\n"
    bar=re.sub(r"    anchors \{[^}]*\}\n","",files["Bar.qml"],count=1)
    bar=re.sub(r"    margins\.\w+:.*\n","",bar)
    bar=bar.replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 800",1)
    # Freeze all idle animation so that only real frequency data can change the pixels.
    bar=re.sub(r"running: (?:Theme\.barAmbientMotion|\w+Container\.ambientEnabled)", "running: false", bar)
    files["FaceComposition.qml"]=files["FaceComposition.qml"].replace("running: face.ambientEnabled","running: false")
    files["Bar.qml"]=bar.rsplit("}",1)[0]+"""
    FloatingWindow {
        implicitWidth: 600; implicitHeight: 230
        Item {
            id: panel; anchors.fill:parent
            FaceComposition { id: card; width:340;height:226; role:"clock";appearance:"square"; values:({time:"10:42"}) }
            FaceComposition { id: dial; x:360;width:220;height:220;role:"clock";appearance:"extra-rounded"
                values:({time:"10:42",timestamp:1000}) }
        }
    }
    Timer {
        property var geometry
        property int step:0
        interval:45;running:true;repeat:true
        function rect(){return [notesContainer.x,notesContainer.y,notesContainer.width,notesContainer.height,
                                notesContainer.radius,notesContainer.scale,notesContainer.rotation].join(",");}
        function capture(suffix){
            notesContainer.grabToImage(r=>r.saveToFile(PREFIX+"chip"+suffix+".png"));
            panel.grabToImage(r=>r.saveToFile(PREFIX+"cards"+suffix+".png"));
        }
        onTriggered:{
            step++;
            if(step===15){geometry=rect();capture("a");}
            if(step>=19 && step<34)Pulse.acceptFrame(Array(7).fill(85).concat(Array(17).fill(0)).join(";"));
            if(step===28){
                if(!card.pulse || !dial.pulse || !notesContainer.pulse || notes_2Container.pulse || rect()!==geometry)
                    throw new Error("Band selection or geometry");
                capture("b");
            }
            if(step===34)Theme.motion="Off";
            if(step===37){
                if(card.pulse || dial.pulse || notesContainer.pulse || Pulse.listeners)throw new Error("Motion off failed");
                console.log("PULSE_PIXELS_OK");Qt.quit();
            }
        }
    }
}
""".replace("PREFIX",json.dumps(str(tmp_path)+"/"))
    log=run_quickshell(tmp_path,files)
    assert "PULSE_PIXELS_OK" in log and "Error:" not in log,log
    for prefix,start,width in (("chip",0,0),("cards",0,340),("cards",360,220)):
        images=[QImage(str(tmp_path/f"{prefix}{suffix}.png")) for suffix in "ab"]
        assert all(not image.isNull() for image in images)
        if width:
            images=[im.copy(start,0,width,220) for im in images]
        a,b=[bytes(im.constBits()) for im in images]
        assert sum(abs(x-y)>10 for x,y in zip(a,b))>100,(prefix,start)
