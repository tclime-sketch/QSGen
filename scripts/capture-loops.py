"""Record the actual widgets breathing/morphing, with no motion overlays."""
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
from qsgen.generator import generate, write_files
from qsgen.material import apply_material_bar
from qsgen.model import Project, Widget
from qsgen.services import clean_process_environment

parser=argparse.ArgumentParser()
parser.add_argument("--output",type=Path,default=Path("docs/screenshots"))
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix="qsgen21-loops-",dir="/tmp/opencode") as temporary:
    directory=Path(temporary)
    project=Project(materialTone="Dark",motion="Lively",widgets=[Widget("launcher","left"),Widget("notes","left"),Widget("todos","left"),Widget("clock","center"),Widget("calendar","right"),Widget("controlcenter","right")])
    apply_material_bar(project,"Command deck")
    output=generate(project,preview=True)
    bar=output["Bar.qml"].replace("PanelWindow {","Item {",1)
    bar=re.sub(r"    anchors \{[^}]*\}\n","",bar,count=1)
    bar=re.sub(r"    (?:screen|margins\.\w+):.*\n","",bar)
    bar=bar.replace('    color: "transparent"\n',"",1)
    bar=re.sub(r"readonly property real outputWidth:.*","readonly property real outputWidth: width",bar)
    output["Bar.qml"]=bar
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    WidgetNotes { id: notes; visible: false; embedded: true; initialText: "Make a little room.\\n\\nFor a thought worth keeping.\\nFor a quieter moment." }
    WidgetTodos { id: tasks; visible: false; embedded: true; initialTasks: "Find a fresh perspective\\nMake something useful\\nTake a moment outside" }
    WidgetCalendar { id: calendar; visible: false; embedded: true }
    FloatingWindow {
        implicitWidth: 1200; implicitHeight: 970; color: Theme.material.surface
        Item {
            id: scene; anchors.fill: parent
            property int frame: 0
            Rectangle { anchors.fill: parent; color: Theme.material.surface }
            Text { x: 30; y: 22; text: "Room to move. Room to read."; color: Theme.material.onSurface; font.family: Theme.expressiveFamily; font.pixelSize: 34 }
            Text { x: 32; y: 78; text: "QSGen VERSION · motion follows each shape · text stays steady · no orbiting overlays"; color: Theme.material.onSurfaceVariant; font.pixelSize: 15 }
            FaceComposition {
                x: 30; y: 140; width: 360; height: 245; role: "clock"; appearance: "extra-rounded"
                values: ({time:"12:48",weekday:"Monday",date:"14 December · 2026",day:.53})
            }
            FaceComposition {
                x: 420; y: 140; width: 360; height: 245; role: "resources"; appearance: "accent-outline"
                values: ({cpuLabel:"28%",cpu:.28,ramLabel:"42% RAM",ramValue:"42%",network:"↓ 12K/s"})
            }
            FaceComposition {
                x: 810; y: 140; width: 360; height: 245; role: "weather"; appearance: "expressive-soft"
                values: ({temperature:"18°C",location:"Original sample",weatherStatus:"Current observation",unit:"°C"})
            }
            FaceComposition {
                x: 30; y: 480; width: 360; height: 300; role: "notes"; appearance: "glass"; dataModel: notes
                referenceFontSize: 14; values: ({noteStatus:"Original sample"})
            }
            FaceComposition {
                x: 420; y: 480; width: 360; height: 300; role: "todos"; appearance: "extra-rounded"; dataModel: tasks
                referenceFontSize: 14; values: ({taskSummary:"Three original tasks",taskProgress:0})
            }
            FaceComposition {
                x: 810; y: 480; width: 360; height: 300; role: "calendar"; appearance: "outline"; dataModel: calendar
                values: ({month:Qt.formatDate(new Date(calendar.year,calendar.month,1),"MMMM yyyy")})
                onAction: key=>{if(key==="previousMonth")calendar.moveMonth(-1);else if(key==="nextMonth")calendar.moveMonth(1);}
            }
            Text { x: 32; y: 408; text: "Slow rotating bloom"; color: Theme.material.onSurface; font.pixelSize: 16 }
            Text { x: 422; y: 408; text: "Independent square corners"; color: Theme.material.onSurface; font.pixelSize: 16 }
            Text { x: 812; y: 408; text: "Pillow outline morph"; color: Theme.material.onSurface; font.pixelSize: 16 }
            Text { x: 32; y: 812; text: "Shapes animate according to their geometry. Text, controls and sample data stay steady."; color: Theme.material.onSurfaceVariant; font.pixelSize: 13 }
            Bar { x: 30; y: 865; width: 1140; height: 64 }
            Timer {
                property int warmup: 0
                interval: 33; running: true; repeat: true
                onTriggered: {
                    if(warmup++<45)return; // Record steady looping, not the one-time arrival.
                    const number=scene.frame++;
                    scene.grabToImage(result=>result.saveToFile(PREFIX+String(number).padStart(3,"0")+".png"));
                    if(number===60)scene.grabToImage(result=>result.saveToFile(STILL));
                    if(number===359)stop();
                }
            }
        }
    }
}
""".replace("VERSION",__version__).replace("PREFIX",json.dumps(str(directory/"frame-"))).replace(
        "STILL",json.dumps(str((args.output/"ambient-loops.png").resolve())))
    write_files(directory,output)
    runtime=directory/"runtime"
    runtime.mkdir(mode=0o700)
    env=clean_process_environment()|{
        "QT_QPA_PLATFORM":"offscreen","QSG_RHI_BACKEND":"software","HOME":str(directory/"home"),
        "XDG_RUNTIME_DIR":str(runtime),"XDG_CONFIG_HOME":str(directory/"config"),
        "XDG_CACHE_HOME":str(directory/"cache"),"XDG_DATA_HOME":str(directory/"data"),
        "DBUS_SESSION_BUS_ADDRESS":"unix:path=/nonexistent",
    }
    env.pop("DISPLAY",None)
    env.pop("WAYLAND_DISPLAY",None)
    process=subprocess.Popen([shutil.which("quickshell"),"-p",str(directory)],env=env,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
    try:
        log,_=process.communicate(timeout=75)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid,signal.SIGTERM)
        log,_=process.communicate(timeout=3)
    finally:
        if process.poll() is None:
            os.killpg(process.pid,signal.SIGKILL)
            process.wait()
    if any(error in log for error in ("Failed to load configuration","TypeError:","ReferenceError:","Cannot assign","Error:")):
        raise SystemExit(log)
    assert len(list(directory.glob("frame-*.png")))==360,log
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","30","-i",str(directory/"frame-%03d.png"),
                    "-filter_complex","[0:v]scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse",
                    "-loop","0",str(args.output/"ambient-loops.gif")],check=True)
print("Captured the actual widgets breathing/morphing and the animated bar; no Apply, user audio or network lookup.")
