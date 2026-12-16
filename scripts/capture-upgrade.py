"""Reproduce complete face/panel galleries using actual isolated QML renders."""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

from qsgen import __version__
from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.expressive_pack import EXTRA_STYLES
from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate, write_files
from qsgen.material import material_tokens
from qsgen.model import DESKTOP, Project, Widget
from qsgen.services import clean_process_environment

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=Path("docs/screenshots"))
parser.add_argument("--widgets", nargs="+", choices=list(DESKTOP), default=["clock", "notes", "lyrics", "visualizer"])
parser.add_argument("--panel-only", action="store_true")
parser.add_argument("--tone", choices=["Auto","Light","Dark"], default="Auto")
parser.add_argument("--design-language", choices=["Material 3 Expressive","Original"], default="Material 3 Expressive")
args = parser.parse_args()
app = QGuiApplication(["qsgen-upgrade-capture", "-platform", "offscreen"])
args.output.mkdir(parents=True, exist_ok=True)


def render(directory, output,timeout=4):
    write_files(directory, output)
    runtime = directory/"runtime"
    runtime.mkdir(mode=0o700, exist_ok=True)
    env = clean_process_environment() | {
        "QT_QPA_PLATFORM": "offscreen", "QSG_RHI_BACKEND": "software",
        "XDG_RUNTIME_DIR": str(runtime), "XDG_CONFIG_HOME": str(directory/"config"),
        "XDG_CACHE_HOME": str(directory/"cache"), "XDG_DATA_HOME": str(directory/"data"),
        "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent", "HOME": str(directory/"home"),
    }
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("DISPLAY", None)
    process = subprocess.Popen([shutil.which("quickshell"), "-p", str(directory)], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        try:
            log, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            log, _ = process.communicate(timeout=3)
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    if any(error in log for error in ("Failed to load configuration", "TypeError:", "ReferenceError:", "Cannot assign", "Unable to assign", "Error:", "Quickshell has crashed")):
        raise SystemExit(log)
    return log


def draw_label(painter, rect, text, size=12, color="#a6bcb5"):
    font = QFont("Sans Serif")
    font.setPixelSize(size)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft, text)


with tempfile.TemporaryDirectory(prefix="q14-gallery-", dir="/tmp/opencode") as temporary:
    base = Path(temporary)
    for key in ([] if args.panel_only else args.widgets):
        directory = base/key
        project = Project(widgets=[], motion="Off", materialTone=args.tone, desktopDesignLanguage=args.design_language)
        card = place_widget(project, key)
        card.appearance = "square"
        if key == "notes":
            card.props["initialText"] = "Build a quieter desktop.\n\nA little room for ideas,\na little room to breathe.\n\nMake something yours."
        elif key == "todos":
            card.props["initialTasks"] = "Find a fresh perspective\nMake something yours\nTake a moment outside"
        elif key == "visualizer":
            card.props["captureAudio"] = False
        elif key == "lyrics":
            card.props["source"] = "Off"
            card.props["showArtwork"] = True
        elif key == "weather":
            card.props["location"] = "Original sample"
        output = generate(project, preview=True)
        if key=="resources":
            output["WidgetResources.qml"]=output["WidgetResources.qml"].replace("    id: root","""
    id: root
    Timer { interval: 800; running: true; onTriggered: {root.cpu="28%";root.ram="42%";root.network="12K/s";} }
""",1)
        elif key=="weather":
            # Original, labeled sample only; never perform a real location lookup.
            output["WidgetWeather.qml"]=output["WidgetWeather.qml"].replace('property string location: ""','property string location: "Original sample"').replace(
                "function refreshWeather() {","function refreshWeather() { return;").replace("    id: root","""
    id: root
    Timer { interval: 700; running: true; onTriggered: {root.celsius="18";root.fahrenheit="64";} }
""",1)
        if key in ("media","lyrics"):
            directory.mkdir(parents=True,exist_ok=True)
            (directory/"sample-cover.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><defs><linearGradient id="a" x2="1" y2="1"><stop stop-color="#234457"/><stop offset="1" stop-color="#ad725d"/></linearGradient></defs><rect width="300" height="300" fill="url(#a)"/><circle cx="185" cy="95" r="51" fill="#ead6ad"/><path d="M0 245L85 130 160 223 218 162 300 260V300H0" fill="#172f3d"/><path d="M0 280L128 205 232 278 300 220V300H0" fill="#315966"/></svg>'
            )
        if key=="media":
            output["WidgetMedia.qml"] = output["WidgetMedia.qml"].replace(
                "readonly property var player: Mpris.players.values.length ? Mpris.players.values[0] : null",
                "property var player: demo",
            ).replace("    id: root", """
    id: root
    QtObject {
        id: demo
        property string trackTitle: "My Own Skyline"
        property string trackArtist: "QSGen original demo"
        property string trackAlbum: "A quieter place"
        property string trackArtUrl: ART
        property real position: 72
        property real length: 210
        property bool isPlaying: false
        property bool canSeek: false
        property bool canTogglePlaying: false
        property bool canGoPrevious: false
        property bool canGoNext: false
    }
""".replace("ART",json.dumps((directory/"sample-cover.svg").as_uri())),1)
        if key == "visualizer":
            output["WidgetVisualizer.qml"] = output["WidgetVisualizer.qml"].replace(
                "Component.onCompleted: { ready=true; displayLevels=levels.slice(); }",
                'Component.onCompleted: { ready=true; acceptFrame(Array.from({length:24},(_,i)=>12+70*Math.abs(Math.sin(i*.39))).join(";")); }',
            )
        if key == "lyrics":
            output["WidgetLyrics.qml"] = output["WidgetLyrics.qml"].replace("    id: root", """
    id: root
    QtObject {
        id: demo
        property string trackTitle: "Original sample lyrics"
        property string trackArtist: "QSGen demonstration"
        property string trackAlbum: ""
        property string trackArtUrl: ART
        property real length: 60
        property real position: 5.2
        property bool isPlaying: false
        property bool canSeek: false
        property bool canTogglePlaying: false
    }
    Timer {
        interval: 800; running: true
        onTriggered: {
            root.player=demo;
            lookupDelay.stop();
            root.parseLyrics("[00:00.00]Find a fresh perspective\\n[00:04.00]<00:04.00>Make <00:05.00>something <00:06.00>yours\\n[00:08.00]Leave a little room to breathe\\n[00:12.00]Let the quiet moments stay","");
        }
    }
""".replace("ART",json.dumps((directory/"sample-cover.svg").as_uri())), 1)
        component = "Desktop"+key[0].upper()+key[1:]
        shell = ["import QtQuick", "import Quickshell", "ShellRoot {"]
        for appearance in DESKTOP_APPEARANCES:
            shell.append(f"""
    DesktopFrame {{
        widgetId: {json.dumps(key)}
        cardTitle: {json.dumps(key)}
        appearanceName: {json.dumps(appearance)}
        initialWidth: {card.width}; initialHeight: {card.height}
        headerFont: Theme.appearancePresets[appearanceName].font
        bodyComponent: Component {{ {component} {{}} }}
    }}
""")
        output["shell.qml"] = "\n".join(shell)+"\n}"
        frame = output["DesktopFrame.qml"].replace("PanelWindow {", "FloatingWindow {", 1)
        frame = re.sub(r"    anchors \{[^}]*\}\n", "", frame, count=1)
        frame = re.sub(r"    (?:margins\.\w+|exclusionMode|WlrLayershell\.\w+):.*\n", "", frame)
        before, tail = frame.rsplit("}", 1)
        output["DesktopFrame.qml"] = before+"""
    Timer {
        interval: 1800; running: true
        onTriggered: surface.grabToImage(result=>result.saveToFile(OUTPUT+frame.appearanceName+".png"))
    }
}""".replace("OUTPUT", json.dumps(str(directory)+"/"))+tail
        render(directory, output,timeout=10 if key=="calendar" else 4)
        tokens=material_tokens(project)
        compact=key=="lyrics"
        rows=(len(DESKTOP_APPEARANCES)+4)//5
        sheet = QImage(1500, 100+rows*(205 if compact else 286), QImage.Format_ARGB32)
        sheet.fill(QColor(tokens["surface"]))
        painter = QPainter(sheet)
        draw_label(painter, QRectF(20, 0, 1460, 44), f"QSGen {__version__} · {key} · {args.design_language}", 21, tokens["onSurface"])
        for i, (appearance, spec) in enumerate(DESKTOP_APPEARANCES.items()):
            image = QImage(str(directory/(appearance+".png")))
            if image.isNull():
                painter.end()
                raise SystemExit("Missing capture "+key+"/"+appearance)
            image = image.scaled(276, 160 if compact else 245, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            x, y = 12+(i % 5)*300, 58+(i//5)*(205 if compact else 286)
            painter.drawImage(x+(276-image.width())/2, y, image)
            draw_label(painter, QRectF(x, y+(170 if compact else 248), 280, 24), WIDGET_FACES[key][appearance]["name"], 11,tokens["onSurfaceVariant"])
        draw_label(painter, QRectF(20, sheet.height()-40, 1460, 28), "Actual generated QML · original sample text/art/lyrics/spectrum · no online lookup, user audio capture or copied shell assets", 12,tokens["onSurfaceVariant"])
        painter.end()
        sheet.save(str(args.output/("identities-"+key+".png")))
        additions=QImage(1500,1030,QImage.Format_ARGB32)
        additions.fill(QColor(tokens["surface"]))
        painter=QPainter(additions)
        draw_label(painter,QRectF(30,18,1440,60),f"QSGen {__version__} · six new {key} compositions",32,tokens["onSurface"])
        draw_label(painter,QRectF(30,82,1440,30),"Actual QML · original illustrative content · "+args.tone.lower()+" tones",15,tokens["onSurfaceVariant"])
        for position,appearance in enumerate(EXTRA_STYLES):
            tile=QImage(str(directory/(appearance+".png"))).scaled(450,330,Qt.KeepAspectRatio,Qt.SmoothTransformation)
            x,y=25+(position%3)*500,140+(position//3)*420
            painter.drawImage(x+(450-tile.width())/2,y,tile)
            draw_label(painter,QRectF(x,y+345,450,30),WIDGET_FACES[key][appearance]["name"],16,tokens["onSurface"])
        painter.end()
        additions.save(str(args.output/("extra-material-"+key+("-dark" if args.tone=="Dark" else "")+".png")))
        if key in ("calendar","notes","todos","media","clock","weather","resources","battery","storage","focus","usercard"):
            choices={"calendar":(1,4,8,11,17,23),"notes":(1,6,9,10,15,23),"todos":(1,3,4,6,7,23),
                     "media":(1,4,6,8,15,23),"clock":(8,12,13,17,1,14)}
            showcase=QImage(1500,1030,QImage.Format_ARGB32)
            showcase.fill(QColor(tokens["surface"]))
            painter=QPainter(showcase)
            draw_label(painter,QRectF(30,18,1440,60),f"QSGen {__version__} · {key}",34,tokens["onSurface"])
            draw_label(painter,QRectF(30,82,1440,30),"Independent compositions · actual generated QML · "+args.tone.lower()+" tones",15,tokens["onSurfaceVariant"])
            for position,index in enumerate(choices.get(key,(1,8,10,12,14,24))):
                appearance=list(DESKTOP_APPEARANCES)[index]
                tile=QImage(str(directory/(appearance+".png"))).scaled(450,330,Qt.KeepAspectRatio,Qt.SmoothTransformation)
                x,y=25+(position%3)*500,140+(position//3)*420
                painter.drawImage(x+(450-tile.width())/2,y,tile)
                draw_label(painter,QRectF(x,y+345,450,30),WIDGET_FACES[key][appearance]["name"],16,tokens["onSurface"])
            draw_label(painter,QRectF(30,986,1440,28),"Original sample content · no installed shell changes · no copied shell assets",13,tokens["onSurfaceVariant"])
            painter.end()
            showcase.save(str(args.output/(key+"-redesign"+("-dark" if args.tone=="Dark" else "")+".png")))
        if key=="lyrics":
            tokens=material_tokens(project)
            showcase=QImage(1500,1210,QImage.Format_ARGB32)
            showcase.fill(QColor(tokens["surface"]))
            painter=QPainter(showcase)
            draw_label(painter,QRectF(30,18,1440,60),"Nine ways to read a song.",34,tokens["onSurface"])
            draw_label(painter,QRectF(30,82,1440,32),f"QSGen {__version__} · no shared card/header/footer · {args.tone.lower()} tones",15,tokens["onSurfaceVariant"])
            for position,index in enumerate((2,4,9,10,3,11,15,23,18)):
                appearance=list(DESKTOP_APPEARANCES)[index]
                tile=QImage(str(directory/(appearance+".png"))).scaled(450,250,Qt.KeepAspectRatio,Qt.SmoothTransformation)
                x,y=25+(position%3)*500,135+(position//3)*335
                painter.drawImage(x+(450-tile.width())/2,y,tile)
                draw_label(painter,QRectF(x,y+257,450,32),WIDGET_FACES[key][appearance]["name"],16,tokens["onSurface"])
            draw_label(painter,QRectF(30,1168,1440,28),"Actual generated QML · original sample lyrics · no online lookup or user audio capture",13,tokens["onSurfaceVariant"])
            painter.end()
            showcase.save(str(args.output/("lyrics-redesign-dark.png" if args.tone=="Dark" else "lyrics-redesign.png")))
        if key=="clock":
            hero=QImage(1200,620,QImage.Format_ARGB32)
            hero.fill(QColor("#101a18"))
            painter=QPainter(hero)
            draw_label(painter,QRectF(22,4,1150,40),f"QSGen {__version__} · Material 3 Expressive clocks" if args.design_language!="Original" else "QSGen · six original clocks",24,"#e8efe7")
            for position,index in enumerate((1,2,3,8,15,24)):
                tile=sheet.copy(12+(index%5)*300,58+(index//5)*286,276,195)
                tile=tile.scaled(360,235,Qt.KeepAspectRatio,Qt.SmoothTransformation)
                x,y=20+(position%3)*400,62+(position//3)*270
                painter.drawImage(x,y,tile)
                name=list(WIDGET_FACES["clock"].values())[index]["name"]
                draw_label(painter,QRectF(x,y+226,375,28),name,16,"#d4e4dc")
            draw_label(painter,QRectF(22,589,1150,24),"Actual generated QML · original compositions · no copied shell code/assets",12)
            painter.end()
            hero.save(str(args.output/"face-redesign.png"))
    for page in ("Dashboard", "Agenda"):
        directory = base/("center-"+page)
        output = generate(Project(widgets=[Widget("controlcenter", "right")]), preview=True)
        output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        id: window
        implicitWidth: 520; implicitHeight: 740; color: Theme.cardColor
        Item {
            id: capture
            anchors.fill: parent
            Rectangle { anchors.fill: parent; color: Theme.cardColor }
            WidgetControlcenter {
                id: center
                x: 18; y: 18; width: parent.width-36; height: parent.height-36
                embedded: true; panelOpen: true; startPage: PAGE
            }
        }
        Timer {
            interval: 1600; running: true
            onTriggered: capture.grabToImage(result=>result.saveToFile(OUTPUT))
        }
    }
}
""".replace("PAGE", json.dumps(page)).replace("OUTPUT", json.dumps(str(args.output.resolve()/("controlcenter-"+page.lower()+".png"))))
        log = render(directory, output)
        assert not QImage(str(args.output/("controlcenter-"+page.lower()+".png"))).isNull(), log
print("Captured independent identity galleries and actual preview/read-only control-center pages.")
