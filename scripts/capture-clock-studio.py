"""Capture the editor and generated native dial designs in an isolated renderer."""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from qsgen import __version__  # noqa: E402
from qsgen.generator import generate, write_files  # noqa: E402
from qsgen.model import DesktopWidget, Project, Widget  # noqa: E402
from qsgen.services import clean_process_environment  # noqa: E402
from qsgen.ui.clock_studio import LOOKS, ClockStudio  # noqa: E402
from qsgen.ui.material_components import load_typeface  # noqa: E402
from qsgen.ui.material_style import stylesheet  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--output",type=Path,default=Path("docs/screenshots"))
args = parser.parse_args()
target = args.output.resolve()
target.mkdir(parents=True,exist_ok=True)
project = Project(materialTone="Dark",widgets=[Widget("clock","center")])
app = QApplication([])
load_typeface()
studio = ClockStudio(project,DesktopWidget("clock",appearance="extra-rounded"))
studio.setStyleSheet(stylesheet(studio.preview.tokens))
studio.choose_look("Iris • Bloom")
studio.show()
QTest.qWait(550)
assert studio.grab().save(str(target/"clock-studio.png"))
studio.close()

with tempfile.TemporaryDirectory(prefix="clock-studio-") as directory:
    root = Path(directory)
    runtime = root/"runtime"
    runtime.mkdir(mode=0o700)
    output = generate(project,preview=True)
    # Render the real components. Fix the sample time to isolate petal motion.
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 1200; implicitHeight: 785
        Rectangle {
            id: poster; anchors.fill: parent; color: "#14131b"
            Text {
                x: 42; y: 29; text: "Clock Studio"
                font.family: Theme.expressiveFamily; font.pixelSize: 41; font.weight: 620
                color: "#f6f1ff"
            }
            Text {
                x: 45; y: 86; text: "Four silhouettes   /   Eight curated looks   /   Local time"
                color: "#c5bed4"; font.family: Theme.expressiveFamily; font.pixelSize: 17
            }
            Rectangle {
                x: 992; y: 42; width: 166; height: 45; radius: 23; color: "#382f52"
                Text { anchors.centerIn: parent; color: "#e5d7ff"; font.pixelSize: 17
                    font.family: Theme.expressiveFamily; text: "QSGen   VERSION" }
            }
            Repeater {
                model: LOOKS
                delegate: Rectangle {
                    id: tile
                    required property int index
                    required property var modelData
                    x: 34+index%4*286; y: 137+Math.floor(index/4)*314
                    width: 274; height: 301; radius: 34; color: "#211f2a"
                    WidgetClock {
                        id: modelClock
                        visible: false; fontSize: 62
                        dialTheme: tile.modelData[1]; dialDisplay: tile.modelData[2]
                        dialFinish: tile.modelData[3]; dialHands: tile.modelData[4]
                        dialMarkers: tile.modelData[5]; dialMotion: tile.modelData[6]
                        dialSeconds: "Tick"
                    }
                    FaceComposition {
                        x: 10; y: 13; width: 254; height: 218
                        role: "clock"; referenceFontSize: 62
                        dataModel: modelClock; appearance: tile.modelData[0]
                        values: ({timestamp:new Date(2026,11,15,10,9,37).getTime(),time:"10:09"})
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter; y: 238
                        font.family: Theme.expressiveFamily; font.weight: 620; font.pixelSize: 19
                        color: "#f6f1ff"; text: modelClock.dialTheme
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter; y: 266
                        font.family: Theme.expressiveFamily; font.pixelSize: 14
                        color: "#c5bed4"; text: Theme.clockDials[tile.modelData[0]].name+"   ·   "+modelClock.dialDisplay
                    }
                }
            }
            Timer {
                property int frame: -32
                interval: 50; running: true; repeat: true
                onTriggered: {
                    if(frame<0){frame++;return;}
                    const n=frame++;
                    if(n===159)stop();
                    poster.grabToImage(r=>{
                        if(!r.saveToFile(PREFIX+String(n).padStart(3,"0")+".png"))throw new Error("Capture failed");
                        if(n===159)Qt.quit();
                    });
                }
            }
        }
    }
}
""".replace("VERSION",__version__).replace("LOOKS",json.dumps(list(LOOKS.values()))).replace(
        "PREFIX",json.dumps(str(root/"frame-")))
    write_files(root,output)
    env = clean_process_environment() | {
        "QT_QPA_PLATFORM":"offscreen","QSG_RHI_BACKEND":"software","HOME":str(root/"home"),
        "XDG_RUNTIME_DIR":str(runtime),"XDG_CONFIG_HOME":str(root/"config"),
        "XDG_CACHE_HOME":str(root/"cache"),"XDG_DATA_HOME":str(root/"data"),
        "DBUS_SESSION_BUS_ADDRESS":"unix:path=/nonexistent",
    }
    env.pop("DISPLAY",None)
    env.pop("WAYLAND_DISPLAY",None)
    result = subprocess.run(["quickshell","-p",str(root)],env=env,timeout=60,
                            capture_output=True,text=True,check=True)
    log = result.stdout+result.stderr
    assert not any(error in log for error in ("Error:","Unable to assign","Cannot assign")),log
    assert len(list(root.glob("frame-*.png")))==160,log
    shutil.copyfile(root/"frame-036.png",target/"clock-collection.png")
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","20","-i",str(root/"frame-%03d.png"),
                    "-filter_complex","[0:v]scale=960:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=3",
                    "-loop","0",str(target/"clock-collection.gif")],check=True)
print("Captured Clock Studio and 160 native frames in isolation.")
