"""Reproduce the comparison editor and a native six-second motion study."""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from qsgen import __version__  # noqa: E402
from qsgen.generator import generate, write_files  # noqa: E402
from qsgen.material import apply_material_bar, material_tokens  # noqa: E402
from qsgen.model import DesktopWidget, Project, Widget  # noqa: E402
from qsgen.services import clean_process_environment  # noqa: E402
from qsgen.ui.material_components import load_typeface  # noqa: E402
from qsgen.ui.material_style import stylesheet  # noqa: E402
from qsgen.ui.style_gallery import StyleGallery  # noqa: E402

target=Path("docs/screenshots").resolve()
target.mkdir(parents=True,exist_ok=True)
project=Project(materialTone="Light",widgets=[
    Widget("launcher","left"),Widget("notes","left"),Widget("clock","center"),
    Widget("calendar","right"),Widget("todos","right")],
    desktopWidgets=[DesktopWidget(role) for role in ("weather","battery","resources")])
apply_material_bar(project,"Lagoon")
app=QApplication([])
load_typeface()
dialog=StyleGallery(project,"weather","tide-bellflower")
dialog.collection.setCurrentIndex(1)
dialog.setStyleSheet(stylesheet(material_tokens(project)))
dialog.show()
QTest.qWait(720)
assert dialog.grab().save(str(target/"tidelines-gallery.png"))
dialog.close()

project.materialTone="Dark"
output=generate(project,preview=True)
# Replace just the layer-shell surface for an offscreen Qt scene.
bar=output["Bar.qml"].replace("PanelWindow {","Item {",1)
bar=re.sub(r"    anchors \{[^}]*\}\n","",bar,count=1)
bar=re.sub(r"    (?:screen|margins\.\w+):.*\n","",bar)
bar=bar.replace('    color: "transparent"\n',"",1)
output["Bar.qml"]=re.sub(r"readonly property real outputWidth:.*","readonly property real outputWidth: width",bar)
with tempfile.TemporaryDirectory(prefix="qsgen-gallery-") as directory:
    root=Path(directory)
    runtime=root/"runtime"
    runtime.mkdir(mode=0o700)
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    WidgetNotes { id: notes; visible: false; embedded: true; fontSize: 17
        initialText: "Saturday, 9:30\\n\\nMeet Maya by the fountain.\\nBring a sketchbook and the blue ink." }
    WidgetTodos { id: tasks; visible: false; embedded: true; fontSize: 15
        initialTasks: "Water the plants\\nPick up film" }
    FloatingWindow {
        implicitWidth: 1200; implicitHeight: 800
        Rectangle {
            id: poster; anchors.fill: parent; color: Theme.material.surface
            Text { x: 42; y: 29; text: "Tidelines"
                color: Theme.material.onSurface; font.family: Theme.expressiveFamily
                font.pixelSize: 39; font.weight: 690 }
            Text { x: 44; y: 86; text: "QSGen VERSION    /    Material 3 Expressive    /    Native widgets with sample data"
                color: Theme.material.onSurfaceVariant; font.family: Theme.expressiveFamily; font.pixelSize: 16 }
            Row {
                x: 969; y: 46; spacing: 5
                Repeater {
                    model: [Theme.material.primary,Theme.material.secondary,Theme.material.tertiary]
                    Rectangle { width: 58; height: 40; radius: 20; color: modelData
                        topLeftRadius: index===0 ? 20 : 6; bottomLeftRadius: topLeftRadius
                        topRightRadius: index===2 ? 20 : 6; bottomRightRadius: topRightRadius }
                }
            }
            FaceComposition {
                x: 32; y: 130; width: 360; height: 238; role: "weather"; appearance: "tide-bellflower"
                values: ({temperature:"18°C",location:"Lisbon",weatherStatus:"Current observation",unit:"°C"})
            }
            FaceComposition {
                x: 420; y: 130; width: 360; height: 238; role: "battery"; appearance: "tide-terrace"
                values: ({value:"82%",fraction:.82,caption:"Battery charge",powerState:"On battery",shortState:"DC"})
            }
            FaceComposition {
                x: 808; y: 130; width: 360; height: 238; role: "resources"; appearance: "tide-breakwater"
                values: ({cpuLabel:"28%",cpu:.28,ram:.42,ramLabel:"42% RAM",ramValue:"42%",network:"↓ 12 KiB/s"})
            }
            FaceComposition {
                x: 32; y: 398; width: 360; height: 272; role: "notes"; appearance: "tide-quay"
                dataModel: notes; referenceFontSize: 17; values: ({wordCount:"14 words",noteStatus:"On this device"})
            }
            FaceComposition {
                x: 420; y: 398; width: 360; height: 272; role: "clock"; appearance: "tide-dahlia"
                values: ({time:"12:48",timestamp:new Date(2026,11,11,10,9,37).getTime()})
            }
            FaceComposition {
                x: 808; y: 398; width: 360; height: 272; role: "todos"; appearance: "tide-archipelago"
                dataModel: tasks; referenceFontSize: 15; values: ({taskCount:"2",taskSummary:"To do",taskProgress:0})
            }
            Bar { x: 34; y: 700; width: 1132; height: 74 }
            Timer {
                property int frame: -32
                interval: 50; running: true; repeat: true
                onTriggered: {
                    if(frame<0){frame++;return;}
                    const n=frame++;
                    if(n===119)stop();
                    poster.grabToImage(result=>{
                        if(!result.saveToFile(PREFIX+String(n).padStart(3,"0")+".png"))throw new Error("Capture failed");
                        if(n===119)Qt.quit();
                    });
                }
            }
        }
    }
}
""".replace("VERSION",__version__).replace("PREFIX",json.dumps(str(root/"frame-")))
    write_files(root,output)
    env=clean_process_environment()|{
        "QT_QPA_PLATFORM":"offscreen","QSG_RHI_BACKEND":"software","HOME":str(root/"home"),
        "XDG_RUNTIME_DIR":str(runtime),"XDG_CONFIG_HOME":str(root/"config"),
        "XDG_CACHE_HOME":str(root/"cache"),"XDG_DATA_HOME":str(root/"data"),
        "DBUS_SESSION_BUS_ADDRESS":"unix:path=/nonexistent",
    }
    env.pop("DISPLAY",None)
    env.pop("WAYLAND_DISPLAY",None)
    result=subprocess.run(["quickshell","-p",str(root)],env=env,timeout=60,capture_output=True,text=True)
    log=result.stdout+result.stderr
    assert result.returncode==0 and not any(s in log for s in ("Error:","Unable to assign","Cannot assign","Binding loop")),log
    assert len(list(root.glob("frame-*.png")))==120,log
    shutil.copyfile(root/"frame-030.png",target/"tidelines.png")
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","20","-i",str(root/"frame-%03d.png"),
                    "-filter_complex","[0:v]scale=960:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=3",
                    "-loop","0",str(target/"tidelines.gif")],check=True)
