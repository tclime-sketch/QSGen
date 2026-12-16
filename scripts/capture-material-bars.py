"""Actual generated bars, isolated from the user's compositor and services."""
import argparse
import json
import os
import re
import signal
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

from qsgen import __version__
from qsgen.bar_design import MATERIAL_BAR_PRESETS
from qsgen.generator import generate, write_files
from qsgen.material import apply_material_bar, material_tokens
from qsgen.model import Project, Widget
from qsgen.services import clean_process_environment

app=QGuiApplication(["qsgen-material-bar-capture","-platform","offscreen"])
parser=argparse.ArgumentParser()
parser.add_argument("--tone",choices=["Light","Dark"],default="Light")
parser.add_argument("--output",type=Path,default=Path("docs/screenshots/material-bars.png"))
args=parser.parse_args()
destination=args.output.resolve()
presets=tuple(name for name,settings in MATERIAL_BAR_PRESETS.items() if settings[0]!="Classic")
sheet=QImage(1200,100+len(presets)*148,QImage.Format_ARGB32)
sheet.fill(QColor("#f9f8ff" if args.tone=="Light" else "#15131b"))
painter=QPainter(sheet)
font=QFont("Sans Serif")
font.setPixelSize(28)
painter.setFont(font)
painter.setPen(QColor("#20202c" if args.tone=="Light" else "#f0eafa"))
painter.drawText(QRectF(30,8,1140,58),Qt.AlignVCenter,f"QSGen {__version__} · Material 3 Expressive bars")
with tempfile.TemporaryDirectory(prefix="q17-bars-",dir="/tmp/opencode") as temporary:
    for index,preset in enumerate(presets):
        directory=Path(temporary)/str(index)
        project=Project(materialTone=args.tone,motion="Off")
        project.widgets.append(Widget("focus","right"))
        apply_material_bar(project,preset)
        output=generate(project,preview=True)
        source=output["Bar.qml"].replace("PanelWindow {","Item {",1)
        source=re.sub(r"    anchors \{[^}]*\}\n","",source,count=1)
        source=re.sub(r"    (?:screen|margins\.\w+):.*\n","",source)
        source=source.replace('    color: "transparent"\n',"",1)
        source=re.sub(r"readonly property real outputWidth:.*","readonly property real outputWidth: width",source)
        capture=directory/"bar.png"
        output["Bar.qml"]=source
        output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: WIDTH; implicitHeight: HEIGHT; color: "transparent"
        Bar { id: captured; anchors.fill: parent }
        Timer {
            interval: 1300; running: true
            onTriggered: captured.grabToImage(result=>result.saveToFile(OUTPUT))
        }
    }
}
""".replace("OUTPUT",json.dumps(str(capture))).replace("WIDTH",str(round(1140*project.barWidthPercent/100))).replace("HEIGHT",str(project.height))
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
        process=subprocess.Popen(["quickshell","-p",str(directory)],env=env,stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT,text=True,start_new_session=True)
        try:
            log,_=process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGTERM)
            log,_=process.communicate(timeout=2)
        image=QImage(str(capture))
        if image.isNull() or any(error in log for error in ("TypeError:","ReferenceError:","Failed to load","Error:")):
            painter.end()
            raise AssertionError(log)
        font.setPixelSize(17)
        painter.setFont(font)
        painter.setPen(QColor(material_tokens(project)["onSurface"]))
        y=78+index*148
        painter.drawText(QRectF(32,y,1136,26),Qt.AlignVCenter,preset)
        painter.drawImage((1200-image.width())/2,y+38,image)
    font.setPixelSize(13)
    painter.setFont(font)
    painter.drawText(QRectF(32,sheet.height()-28,1136,25),Qt.AlignVCenter,"Actual QML · original architectures · all content, order, overrides and controls remain editable")
painter.end()
sheet.save(str(destination))
print("Captured",destination)
