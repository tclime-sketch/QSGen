"""Capture original sample data through the real Material QML components.

No compositor, user audio, network lookups or installed configuration is used.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from qsgen import __version__
from qsgen.desktop import place_widget
from qsgen.generator import generate, write_files
from qsgen.material import apply_material_bar
from qsgen.model import Project, Widget
from qsgen.services import clean_process_environment

parser=argparse.ArgumentParser()
parser.add_argument("--output",type=Path,default=Path("docs/screenshots"))
parser.add_argument("--tone",choices=["Light","Dark"],default="Light")
parser.add_argument("--animate",action="store_true")
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
destination=args.output.resolve()
project=Project(materialTone=args.tone,motion="Lively")
apply_material_bar(project,"Pixel rail")
project.widgets.append(Widget("focus","right"))
for role in ("clock","focus","notes","todos","calendar"):
    place_widget(project,role).appearance="square"
output=generate(project,preview=True)
bar=output["Bar.qml"].replace("PanelWindow {","Item {",1)
bar=re.sub(r"    anchors \{[^}]*\}\n","",bar,count=1)
bar=re.sub(r"    (?:screen|margins\.\w+):.*\n","",bar)
bar=bar.replace('    color: "transparent"\n',"",1)
bar=re.sub(r"readonly property real outputWidth:.*","readonly property real outputWidth: width",bar)
output["Bar.qml"]=bar
with tempfile.TemporaryDirectory(prefix="q16-showcase-",dir="/tmp/opencode") as temporary:
    directory=Path(temporary)
    output["shell.qml"]="""
import QtQuick
import Quickshell
import QtTest
ShellRoot {
    FloatingWindow {
        implicitWidth: 1200; implicitHeight: 920; color: Theme.material.surface
        Item {
            id: scene; anchors.fill: parent
            property int step: 0
            property real load: .24
            property string minute: "48"
            TestEvent { id: pointer }
            Rectangle { anchors.fill: parent; color: Theme.material.surface }
            Text {
                x: 34; y: 25; text: "Material. Everywhere."
                font.family: "Sans Serif"; font.pixelSize: 36; font.weight: Font.DemiBold
                color: Theme.material.onSurface
            }
            Text {
                x: 36; y: 76; text: "QSGen VERSION  ·  all styles + the bar  ·  TONELABEL"
                font.pixelSize: 16; color: Theme.material.onSurfaceVariant
            }
            Bar { id: demoBar; x: 32; y: 120; width: 1136; height: 56 }
            QtObject {
                id: focusModel
                property int fontSize: 24
                property string fontFamily: ""
                property string textColor: ""
                property string textStyle: "Default"
                property bool italic: false
                property real letterSpacing: 0
                property bool useThemeColors: false
                property bool showIcon: true
                property bool active: false
            }
            WidgetNotes {
                id: notesModel; visible: false; embedded: true
                initialText: "Make something yours.\\n\\nA little room for ideas,\\na little room to breathe."
                fontSize: 18
            }
            WidgetTodos {
                id: tasksModel; visible: false; embedded: true
                initialTasks: "Find a fresh perspective\\nTake a moment outside\\nMake something yours"
                fontSize: 16
            }
            WidgetCalendar { id: calendarModel; visible: false; embedded: true }
            FaceComposition {
                x: 32; y: 220; width: 360; height: 245
                role: "clock"; appearance: "soft-square"
                values: ({hour:"12",minute:scene.minute,time:"12:"+scene.minute,
                    weekday:"Sunday",date:"13 December · 2026",timestamp:1797166080000})
            }
            FaceComposition {
                id: bloomClock
                x: 425; y: 210; width: 350; height: 270
                role: "clock"; appearance: "extra-rounded"
                values: ({hour:"12",minute:scene.minute,time:"12:"+scene.minute,
                    weekday:"Sunday",date:"13 December · 2026",second:(scene.step/20)%60/60,timestamp:1797166080000+scene.step*50})
            }
            FaceComposition {
                id: focus; x: 810; y: 220; width: 350; height: 245
                role: "focus"; appearance: "extra-rounded"; dataModel: focusModel
                values: ({timer:focusModel.active ? "24:59" : "25:00",fraction:scene.load,active:focusModel.active,caption:"One thing at a time."})
                onAction: key => { if(key==="toggle")focusModel.active=!focusModel.active; }
            }
            FaceComposition {
                x: 32; y: 550; width: 360; height: 300
                role: "notes"; appearance: "square"; dataModel: notesModel; referenceFontSize: 14
                values: ({noteStatus:"On this device"})
            }
            FaceComposition {
                x: 425; y: 550; width: 350; height: 300
                role: "todos"; appearance: "square"; dataModel: tasksModel; referenceFontSize: 14
                values: ({taskSummary:"A little space to focus"})
            }
            FaceComposition {
                x: 810; y: 550; width: 350; height: 300
                role: "calendar"; appearance: "square"; dataModel: calendarModel
                values: ({month:"December 2026"})
                onAction: key => { if(key==="previousMonth")calendarModel.moveMonth(-1);else if(key==="nextMonth")calendarModel.moveMonth(1); }
            }
            Text {
                x: 36; y: 884; text: "Actual generated QML · sample content + real bar clock · no copied Pixel assets"
                font.pixelSize: 13; color: Theme.material.onSurfaceVariant
            }
            function find(name,item) {
                if(item.objectName===name)return item;
                for(const child of item.children || []){const match=find(name,child);if(match)return match;}
                return null;
            }
            function findRole(role,item) {
                if(item.barRole===role)return item;
                for(const child of item.children || []){const match=findRole(role,child);if(match)return match;}
                return null;
            }
            Timer {
                interval: 50; running: true; repeat: true
                onTriggered: {
                    if(scene.step===15){
                        scene.load=.78;scene.minute="49";const b=scene.find("face-action-toggle",focus);if(b)b.down=true;
                        const chip=scene.findRole("focus",demoBar);if(chip)pointer.mousePress(chip,chip.width/2,chip.height/2,Qt.LeftButton,Qt.NoModifier,10);
                    }
                    if(scene.step===21){
                        const b=scene.find("face-action-toggle",focus);if(b){b.down=false;b.clicked();}
                        const chip=scene.findRole("focus",demoBar);if(chip)pointer.mouseRelease(chip,chip.width/2,chip.height/2,Qt.LeftButton,Qt.NoModifier,10);
                    }
                    if(scene.step===30)tasksModel.updateTask(0,false);
                    if(scene.step===34)pointer.mouseMove(bloomClock,bloomClock.width/2,bloomClock.height/2,10,Qt.NoButton,Qt.NoModifier);
                    if(scene.step===43){scene.load=.42;scene.minute="50";}
                    const number=scene.step++;
                    if(ANIMATE)scene.grabToImage(result=>result.saveToFile(FRAMES+String(number).padStart(3,"0")+".png"));
                    if(number===40)scene.grabToImage(result=>result.saveToFile(STILL));
                    if(number>=63)stop();
                }
            }
        }
    }
}
""".replace("VERSION",__version__).replace("TONELABEL",args.tone.lower()+" tones").replace("ANIMATE",str(args.animate).lower()).replace(
        "FRAMES",json.dumps(str(directory/"frame-"))).replace(
        "STILL",json.dumps(str(destination/("material-expressive-"+args.tone.lower()+".png"))))
    write_files(directory,output)
    runtime=directory/"runtime"
    runtime.mkdir(mode=0o700)
    env=clean_process_environment() | {
        "QT_QPA_PLATFORM":"offscreen","QSG_RHI_BACKEND":"software","XDG_RUNTIME_DIR":str(runtime),
        "XDG_CONFIG_HOME":str(directory/"config"),"XDG_DATA_HOME":str(directory/"data"),
        "XDG_CACHE_HOME":str(directory/"cache"),"HOME":str(directory/"home"),
        "DBUS_SESSION_BUS_ADDRESS":"unix:path=/nonexistent",
    }
    env.pop("DISPLAY",None)
    env.pop("WAYLAND_DISPLAY",None)
    process=subprocess.Popen([shutil.which("quickshell"),"-p",str(directory)],env=env,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
    try:
        log,_=process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid,signal.SIGTERM)
        log,_=process.communicate(timeout=3)
    finally:
        if process.poll() is None:
            os.killpg(process.pid,signal.SIGKILL)
            process.wait()
    if any(error in log for error in ("Failed to load configuration","TypeError:","ReferenceError:","Cannot assign","Error:")):
        raise SystemExit(log)
    still=destination/("material-expressive-"+args.tone.lower()+".png")
    assert still.is_file(), log
    if args.animate:
        subprocess.run(["ffmpeg","-v","error","-y","-framerate","20","-i",str(directory/"frame-%03d.png"),
                        "-filter_complex","[0:v]scale=960:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                        "-loop","0",str(destination/"material-expressive-motion.gif")],check=True)
    print("Captured",still)
