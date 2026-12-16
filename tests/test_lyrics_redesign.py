import hashlib
import json
from pathlib import Path

import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.bar_design import MATERIAL_BAR_PRESETS
from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate
from qsgen.lyric_faces import lyric_composition
from qsgen.material import apply_material_bar
from qsgen.model import Project, Widget
from qsgen.ui.faces import paint_face
from qsgen.ui.preview import draw_bar
from qsgen.ui.pulse import Levels


def test_editor_lyrics_ignore_phase_hover_and_music_across_designs():
    project=Project(widgets=[Widget("lyrics","center")],pulseDesktop=True,pulseBar=True)
    card=place_widget(project,"lyrics")
    levels=Levels()
    levels.advance([1]*24,1,project)
    assert levels.mid>0

    def frame(bar,phase,hover,audio):
        image=QImage(800 if bar else 420,project.height if bar else 260,QImage.Format_ARGB32)
        image.fill(0)
        with QPainter(image) as painter:
            if bar:
                draw_bar(painter,QRectF(image.rect()),project,phase=phase,levels=audio)
            else:
                paint_face(painter,card,QRectF(image.rect()),project.colors,1,project,
                           phase=phase,hover=hover,levels=audio)
        return image

    for appearance in DESKTOP_APPEARANCES:
        card.appearance=appearance
        frame(False,0,0,None)  # Let Qt resolve fallback glyphs before comparing frames.
        assert frame(False,0,0,None)==frame(False,2.4,1,levels),appearance
    for preset in MATERIAL_BAR_PRESETS:
        apply_material_bar(project,preset)
        assert frame(True,0,0,None)==frame(True,2.4,1,levels),preset


def test_native_lyric_surfaces_stay_still_while_words_and_seek_advance(tmp_path):
    project=Project(widgets=[Widget("lyrics","center")],pulseDesktop=True,motion="Lively")
    output=generate(project,preview=True)
    cover=QImage(100,100,QImage.Format_RGB32)
    cover.fill(QColor("#ad366b"))
    with QPainter(cover) as painter:
        painter.fillRect(0,0,50,100,QColor("#287abd"))
    assert cover.save(str(tmp_path/"cover.png"))
    # Drive the same hover input on every face at once. Hold the MPRIS sample
    # constant first, then advance within a line with word-level timestamps.
    output["FaceComposition.qml"]=output["FaceComposition.qml"].replace(
        "HoverHandler { id: hover }","QtObject { id: hover; property bool hovered: face.dataModel.testHover }")
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    WidgetLyrics {
        id: backend; fontSize: 24; source: "Local LRC"
        property bool testHover: false
        player: QtObject {
            property string trackTitle: "Track"
            property string trackArtist: "Artist"
            property string trackAlbum: ""
            property string trackArtUrl: COVER
            property real position: 4.1
            property real length: 10
            property bool isPlaying: true
            property real rate: 0
            property bool canSeek: true
        }
    }
    FloatingWindow {
        implicitWidth: 7*360; implicitHeight: Math.ceil(faces.count/7)*240
        Grid {
            id: grid; columns: 7
            Repeater {
                id: faces; model: APPEARANCES
                FaceComposition {
                    required property string modelData
                    width: 360; height: 240; role: "lyrics"; appearance: modelData
                    dataModel: backend
                    values: ({track:"Track",artist:"Artist",lyricProgress:backend.lineProgress})
                }
            }
        }
        Timer {
            interval: 600; running: true; repeat: true; property int step: 0
            onTriggered: {
                if(!step++){
                    backend.parseLyrics("[00:04]<00:04>Turn <00:05>the <00:06>page\\n[00:08]Another line","");
                    return;
                }
                stop();
                if(!Theme.ambientMotion || !Theme.pulseDesktop || Pulse.listeners)
                    throw new Error("Incorrect lyric audio subscription");
                for(let i=0;i<faces.count;i++){
                    const face=faces.itemAt(i);
                    if(face.ambientEnabled || face.hoverProgress || face.motionBlend || face.reveal!==1)
                        throw new Error("Moving artwork: "+face.appearance);
                }
                grid.grabToImage(result=>{
                    result.saveToFile(PREFIX+step+".png");
                    if(step===2){
                        backend.testHover=true;
                        Pulse.acceptFrame(Array(24).fill(95).join(";"));
                    }else if(step===3)backend.player.position=5.8;
                    else {
                        if(backend.sungCount!==2 || backend.wordFill(1)<.75 || backend.lineProgress<.44)
                            throw new Error("Stopped karaoke");
                        console.log("STILL_ART_LIVE_WORDS");Qt.quit();return;
                    }
                    restart();
                });
            }
        }
    }
}
""".replace("APPEARANCES",json.dumps(list(DESKTOP_APPEARANCES))).replace(
        "COVER",json.dumps((tmp_path/"cover.png").as_uri())).replace("PREFIX",json.dumps(str(tmp_path)+"/"))
    log=run_quickshell(tmp_path,output,timeout=12)
    assert "STILL_ART_LIVE_WORDS" in log and "Error:" not in log and "Unable to assign" not in log,log
    a,b,c=(QImage(str(tmp_path/f"{i}.png")) for i in (2,3,4))
    assert not a.isNull() and a.size()==b.size()==c.size()
    for i,appearance in enumerate(DESKTOP_APPEARANCES):
        x,y=i%7*360,i//7*240
        assert a.copy(x,y,360,240)==b.copy(x,y,360,240),appearance
        if appearance=="nocturne":
            assert b.copy(x,y,360,74)==c.copy(x,y,360,74)
            assert b.copy(x,y+80,360,115)!=c.copy(x,y+80,360,115)
            assert b.copy(x,y+198,360,35)!=c.copy(x,y+198,360,35)


def test_lyrics_covers_follow_player_and_restore_symbols(tmp_path):
    project=Project(widgets=[Widget("lyrics","center")],motion="Off")
    card=place_widget(project,"lyrics")
    assert card.props["showArtwork"] and project.widgets[0].props["showArtwork"]
    card.props["showArtwork"]=False
    assert not Project.from_json(project.to_json()).desktopWidgets[0].props["showArtwork"]
    card.props["showArtwork"]=True
    output=generate(project,preview=True)
    colors=("#e11069","#186be2")
    for i,color in enumerate(colors):
        image=QImage(160,80,QImage.Format_RGB32)
        image.fill(QColor(color))
        assert image.save(str(tmp_path/f"cover {i}.png"))
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    QtObject {
        id: fake
        property string trackTitle: "Track"
        property string trackArtist: "Band"
        property string trackAlbum: "Album"
        property string trackArtUrl: ""
        property var metadata: ({})
        property real position: 3
        property real length: 60
        property bool isPlaying: true
        property bool canSeek: false
    }
    FloatingWindow {
        implicitWidth: 440; implicitHeight: 540
        Item {
            id: panel; anchors.fill: parent
            WidgetLyrics {
                id: lyrics; player: fake; source: "Off"; barItem: true; barRole: "lyrics"
                height: 60; width: 440; symbolSize: 36
            }
            FaceComposition {
                y: 60; width: 440; height: 240; role: "lyrics"; appearance: "square"; dataModel: lyrics
            }
            FaceComposition {
                y: 300; width: 440; height: 240; role: "lyrics"; appearance: "soft-square"; dataModel: lyrics
            }
        }
        Timer {
            property int step: 0
            interval: 300; running: true; repeat: true
            onTriggered: {
                if(step===0){step++;return;}
                stop();
                panel.grabToImage(result=>{
                    result.saveToFile(PREFIX+step+".png");
                    if(step===1)fake.trackArtUrl=FIRST;
                    if(step===2){fake.trackArtUrl="";fake.metadata={"mpris:artUrl":SECOND};}
                    if(step===3)lyrics.showArtwork=false;
                    if(step===4){fake.trackArtUrl=BROKEN;lyrics.showArtwork=true;}
                    if(step===5)lyrics.player=null;
                    if(step===6){console.log("COVERS_FINISHED");Qt.quit();return;}
                    step++;
                    restart();
                });
            }
        }
    }
}
""".replace("FIRST",json.dumps((tmp_path/"cover 0.png").as_uri())).replace(
        "SECOND",json.dumps((tmp_path/"cover 1.png").as_uri())).replace(
        "BROKEN",json.dumps((tmp_path/"missing.png").as_uri())).replace("PREFIX",json.dumps(str(tmp_path)+"/"))
    log=run_quickshell(tmp_path,output,timeout=6)
    assert "COVERS_FINISHED" in log and "Unable to assign" not in log,log
    frames=[QImage(str(tmp_path/f"{i}.png")) for i in range(1,7)]
    assert all(not image.isNull() for image in frames)
    # Bar, Cutaway verse, and the disc on Album & verse. The actual cover
    # must fill the center (no record hole) and extend beyond its middle half.
    for x,y,r in [(28,30,18),(70,106,28),(88,391,64)]:
        for frame,color in zip(frames[1:3],colors,strict=True):
            for dx in (0,int(r*.75)):
                # The desktop composition is rendered at 0.999 opacity.
                actual=frame.pixelColor(x+dx,y).getRgb()
                assert max(abs(a-b) for a,b in zip(actual,QColor(color).getRgb()))<=2
        original=frames[0].copy(x-r,y-r,2*r,2*r)
        for frame in frames[3:]:
            assert frame.copy(x-r,y-r,2*r,2*r)==original


@pytest.mark.parametrize("tone",["Light","Dark"])
@pytest.mark.parametrize("size",[(420,260),(240,160)])
def test_native_lyric_presentations_are_structurally_visible_and_plain_text_is_readable(tmp_path,tone,size):
    output=generate(Project(widgets=[Widget("lyrics","center",props={"source":"Off"})],motion="Off",materialTone=tone),preview=True)
    appearances=tuple(DESKTOP_APPEARANCES)
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    WidgetLyrics {
        id: backend; source: "Off"; fontSize: 28
        player: QtObject {
            property string trackTitle: "Original sample"
            property string trackArtist: "Test"
            property string trackAlbum: ""
            property real position: 5.2
            property real length: 60
            property bool canSeek: false
            property bool isPlaying: false
        }
    }
    Timer {
        interval: 700; running: true
        onTriggered: backend.parseLyrics("[00:00.00]Find a fresh perspective\\n[00:04.00]<00:04.00>Make <00:05.00>something <00:06.00>yours\\n[00:08.00]Leave room to breathe","")
    }
    Variants { }
    FloatingWindow {
        implicitWidth: 420; implicitHeight: 260
        FaceLyrics { id: plain; anchors.fill: parent; model: backend; mode: "stage"; ink: Theme.material.onSurface; accent: Theme.material.primary }
        Timer {
            interval: 1800; running: true
            onTriggered: {
                backend.parseLyrics("","<b>Literal text</b>\\nKeep every line.");
                if(!plain.plain || plain.synced)throw new Error("Unsynced lyrics did not enter reading mode");
                console.log("PLAIN_LYRIC_READING_OK");
            }
        }
    }
}
"""
    # Keep one shared real backend in lexical scope; no external service lookup.
    output["shell.qml"]=output["shell.qml"].replace("    Variants { }\n","".join("""
    FloatingWindow {
        implicitWidth: WIDTH; implicitHeight: HEIGHT; color: Theme.material.surface
        FaceComposition {
            id: viewMODE; anchors.fill: parent; anchors.margins: 20
            role: "lyrics"; appearance: MODE
            // A legacy variant must not collapse distinct appearances again.
            layoutVariant: "quote"; dataModel: backend
            values: ({track: backend.player.trackTitle,artist: backend.player.trackArtist,lyricProgress: backend.lineProgress})
        }
        Timer {
            interval: 1100; running: true
            onTriggered: {
                if(backend.currentLine!=="Make something yours")throw new Error("Missing actual sample lyric data");
                viewMODE.grabToImage(result=>{
                    if(result.saveToFile(OUTPUT))console.log("LYRIC_STYLE:"+MODE);
                });
            }
        }
    }
""".replace("WIDTH",str(size[0])).replace("HEIGHT",str(size[1])).replace("viewMODE","view"+str(i)).replace("MODE",json.dumps(appearance)).replace("OUTPUT",json.dumps(str(tmp_path/(appearance+".png")))) for i,appearance in enumerate(appearances)))
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "Unable to assign" not in log, log
    fingerprints=set()
    for appearance in appearances:
        assert "LYRIC_STYLE:"+appearance in log, log
        image=QImage(str(tmp_path/(appearance+".png")))
        assert not image.isNull()
        fingerprints.add(hashlib.sha256(bytes(image.constBits())).hexdigest())
    assert len(fingerprints)==len(DESKTOP_APPEARANCES)
    assert "PLAIN_LYRIC_READING_OK" in log,log


def test_lyric_silhouettes_and_reading_order_differ_without_colors_names_or_fonts():
    signatures=set()
    unboxed=split=0
    controls=set()
    readings=set()
    for index in range(len(DESKTOP_APPEARANCES)):
        layers=lyric_composition(index)
        # No mode/name/typography/color/path can make this test pass.
        signatures.add(json.dumps([(n["type"],n["x"],n["y"],n["w"],n["h"]) for n in layers]))
        surfaces=[n for n in layers if n["type"] in ("form","squircle")]
        unboxed+=not any(n["w"]>.9 and n["h"]>.8 for n in surfaces)
        split+=sum(n["w"]>.25 and n["h"]>.4 for n in surfaces)>=2
        controls.add(tuple((n["action"],n["x"],n["y"],n["w"],n["h"]) for n in layers if n["type"]=="button"))
        readings.update(n["reading"] for n in layers if n.get("kind")=="lyrics")
        for n in layers:
            assert 0<=n["x"]<1 and 0<=n["y"]<1
            assert 0<n["w"]<=1-n["x"]+.001 and 0<n["h"]<=1-n["y"]+.001
        assert any(n.get("kind")=="lyrics" for n in layers)
    assert len(signatures)==len(DESKTOP_APPEARANCES) and len(controls)>=40
    assert unboxed>=15 and split>=5
    assert len(readings)>=9
    assert {"Bare type","Conversation","Timecode","Bento","Card stack"}<={f["name"] for f in WIDGET_FACES["lyrics"].values()}


def test_authored_corner_hierarchy_follows_the_roundness_setting_without_flattening():
    from qsgen.material import expressive_faces

    finished=expressive_faces(WIDGET_FACES,16)["lyrics"]
    for face,source in zip(finished.values(),WIDGET_FACES["lyrics"].values()):
        for node,original in zip(face["layers"],source["layers"]):
            if node["type"]=="squircle":
                assert node["radius"]==original["radius"]/2
    radii={n["radius"] for face in finished.values() for n in face["layers"] if n["type"]=="squircle"}
    assert len(radii)>=8  # Poster, sheet, capsule, rules and cells retain their hierarchy.


def test_native_lyric_custom_colors_and_word_tiles_preserve_explicit_settings(tmp_path):
    output=generate(Project(widgets=[Widget("lyrics","center",props={"source":"Off"})],motion="Off"))
    poster=list(DESKTOP_APPEARANCES)[13]
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    QtObject {
        id: fake
        property string trackTitle: "Original sample"
        property string trackArtist: "Test"
        property string trackAlbum: ""
        property real position: 4.2
        property real length: 60
        property bool canSeek: false
    }
    WidgetLyrics { id: backend; source: "Off"; player: fake }
    FloatingWindow {
        implicitWidth: 420; implicitHeight: 260
        FaceComposition {
            id: poster; anchors.fill: parent; role: "lyrics"; appearance: POSTER
            dataModel: backend; surfaceBackground: "#ffffff"
        }
        FaceLyrics {
            id: words; anchors.fill: parent; model: backend; mode: "karaoke"
            ink: Theme.material.onPrimary
        }
        Timer {
            interval: 800; running: true
            onTriggered: {
                backend.parseLyrics("[00:04.00]<00:04.00>Make <00:05.00>something <00:06.00>yours\\n[00:08.00]Next","");
                const slot=poster.composition.layers.find(n=>n.kind==="lyrics");
                if(poster.inkFor(slot)!=="#171717")throw new Error("Custom white surface left white text on it");
                backend.textColor="#c00000";
                if(String(poster.inkFor(slot))!=="#c00000")throw new Error("Authored type ignored custom text color");
                if(words.words.length!==3)throw new Error("Karaoke detached from timed words");
                if(backend.positionSeconds!==4.2)throw new Error("Missing first word position");
                words.grabToImage(result=>result.saveToFile(BEFORE));
            }
        }
        Timer {
            interval: 1200; running: true
            onTriggered: {
                fake.position=5.2;backend.updateLine();
                if(words.animate)throw new Error("Motion Off did not disable tile animations");
                words.grabToImage(result=>result.saveToFile(AFTER));
                console.log("LYRIC_OVERRIDES_AND_TIMING_OK");
            }
        }
    }
}
""".replace("POSTER",json.dumps(poster)).replace("BEFORE",json.dumps(str(tmp_path/"before.png"))).replace("AFTER",json.dumps(str(tmp_path/"after.png")))
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "Unable to assign" not in log,log
    assert "LYRIC_OVERRIDES_AND_TIMING_OK" in log,log
    assert (tmp_path/"before.png").read_bytes()!=(tmp_path/"after.png").read_bytes()


def test_follow_control_reaches_the_actual_lyric_view_and_does_not_seek_preview(tmp_path):
    project=Project(widgets=[],motion="Off")
    place_widget(project,"lyrics").appearance="accent"
    output=floating_desktop(generate(project,preview=True),"""
    function find(item,property) {
        if(item[property]!==undefined)return item;
        for(const child of item.children || []){const found=find(child,property);if(found)return found;}
        return null;
    }
    Timer {
        interval: 1000; running: true
        onTriggered: {
            const view=find(content.item,"following"),face=find(content.item,"followLyrics");
            if(!view || !face)throw new Error("Lyric frontend missing");
            view.following=false;
            face.followLyrics();
            if(!view.following)throw new Error("Follow action did not reach reading view");
            if(view.model.seekToLine(0))throw new Error("Preview unexpectedly sought real playback");
            console.log("LYRIC_FOLLOW_OK");
        }
    }
""")
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "LYRIC_FOLLOW_OK" in log,log


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest needed for pointer checks")
def test_lyric_left_click_context_menu_keyboard_and_follow_reach_the_real_view(tmp_path):
    output=generate(Project(widgets=[Widget("lyrics","center",props={"source":"Off"})],motion="Off"))
    output["FaceComposition.qml"]=output["FaceComposition.qml"].replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1).replace("    id: face","""
    id: face
    TestEvent { id: pointer }
    function find(name,item) {
        if(item.objectName===name)return item;
        for(const child of item.children || []){const found=find(name,child);if(found)return found;}
        return null;
    }
    function clickPlay() {
        const button=find("face-action-play",face);
        return pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton,Qt.NoModifier,10);
    }
    function context() { return pointer.mouseClick(face,face.width*.5,face.height*.5,Qt.RightButton,Qt.NoModifier,10); }
    function menuFollow() {
        const item=lyricMenu.itemAt(1);
        return lyricMenu.visible && pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton,Qt.NoModifier,10);
    }
    function keyboardMenu() { face.forceActiveFocus();return pointer.keyClick(Qt.Key_Menu,Qt.NoModifier,10); }
    function menuOpen() { return lyricMenu.visible; }
""",1)
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    QtObject {
        id: fake
        property string trackTitle: "Original sample"
        property string trackArtist: "Test"
        property string trackAlbum: ""
        property real position: 5.2
        property real length: 60
        property bool canSeek: false
        property bool canTogglePlaying: true
        property bool isPlaying: false
        function togglePlaying() { isPlaying=!isPlaying; }
    }
    WidgetLyrics { id: backend; source: "Off"; player: fake }
    FloatingWindow {
        id: window
        implicitWidth: 420; implicitHeight: 260
        FaceComposition {
            id: face
            anchors.fill: parent; role: "lyrics"; appearance: "square"; dataModel: backend
            onAction: key=>{if(key==="play" && allowed(key))fake.togglePlaying();if(key==="follow")followLyrics();}
        }
        Timer {
            property int stage: 0
            interval: 450; running: true; repeat: true
            onTriggered: {
                if(stage===0){stage++;return;}
                if(stage===1){
                    backend.parseLyrics("[00:00.00]First line\\n[00:04.00]Current line","");
                    if(!face.clickPlay() || !fake.isPlaying)throw new Error("Context overlay blocked left-click playback");
                    if(!face.context())throw new Error("Cannot right-click lyric widget");
                }
                if(stage===2){
                    if(!face.menuOpen())throw new Error("No context menu");
                    // This is the actual loaded reading view, not a mock state.
                    const view=window.findReader(face);
                    if(!view)throw new Error("Missing reading view");
                    view.following=false;
                    if(!face.menuFollow() || !view.following)throw new Error("Menu did not resume following");
                }
                if(stage===3 && !face.keyboardMenu())throw new Error("Cannot use keyboard menu");
                if(stage===4){
                    if(!face.menuOpen())throw new Error("Keyboard did not open actions");
                    console.log("LYRIC_POINTER_AND_KEYBOARD_OK");stop();
                }
                stage++;
            }
        }
        function findReader(item) {
            if(item.following!==undefined)return item;
            for(const child of item.children || []){const found=window.findReader(child);if(found)return found;}
            return null;
        }
    }
}
"""
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and "Unable to assign" not in log,log
    assert "LYRIC_POINTER_AND_KEYBOARD_OK" in log,log


def test_sung_colour_follows_the_player_and_pages_long_lines(tmp_path):
    output=generate(Project(widgets=[Widget("lyrics","center")],motion="Off"))
    output["shell.qml"]=r'''
import QtQuick
import Quickshell
ShellRoot {
    QtObject {
        id: fake
        property string trackTitle: "Open Sky"
        property string trackArtist: "Neon Ferry"
        property real position: 2.1
        property real length: 60
    }
    FloatingWindow {
        implicitWidth: 360; implicitHeight: 240
        WidgetLyrics {
            id: backend; barItem: true; barRole: "lyrics"; player: fake
            width: 300; height: 48; fontSize: 24; highlightColor: "#e11a54"
        }
        FaceLyrics {
            id: lyrics; y:60; width: 300; height: 100; model: backend
            options: ({reading:"current", size:56})
        }
        Timer {
            interval:800; running:true
            onTriggered:{
                backend.parseLyrics("[00:02.00]East West Wind Rain\n[00:06.00]Dawn","");
                if(backend.hasWordTiming || backend.sungCount!==1)throw new Error("Missing first word");
                const initial=lyrics.markup();
                if(!initial.includes("#e11a54") || !backend.styledCaption.includes("#e11a54"))
                    throw new Error("Bar or desktop missing colour");
                fake.position=4.2;backend.updateLine();
                if(backend.sungCount!==3 || lyrics.markup()===initial)throw new Error("No timed progress");
                fake.position=2.1;backend.updateLine();
                if(lyrics.markup()!==initial)throw new Error("Backward seek did not undo colour");
                backend.parseLyrics("[00:02.00]<00:02.00>East <00:05.90>West <00:05.95><b>\n[00:06.00]Dawn","");
                fake.position=5.8;backend.updateLine();
                if(backend.sungCount!==1 || !backend.hasWordTiming || !lyrics.markup().includes("&lt;b&gt;"))
                    throw new Error("Enhanced LRC ignored or unsafe text");
                backend.parseLyrics("[00:02.00]Take the long way around the houses till we come back home again\n[00:10.00]Dawn","");
                fake.position=2.1;backend.updateLine();
                if(lyrics.page!==0 || lyrics.pages.length<3 || backend.captionPages.length<3)
                    throw new Error("Long line was not split");
                fake.position=9.95;backend.updateLine();
                if(!lyrics.markup().includes("again") || !backend.styledCaption.includes("again"))
                    throw new Error("Last word is off screen");
                backend.highlightWords=false;
                if(lyrics.markup().includes("font") || backend.styledCaption.includes("font"))
                    throw new Error("Colour override was ignored");
                console.log("KARAOKE_OK");Qt.quit();
            }
        }
    }
}
'''
    log=run_quickshell(tmp_path,output)
    assert "KARAOKE_OK" in log and "Error:" not in log,log


def test_partial_word_fill_rewinds_interpolates_and_honors_end_markers(tmp_path):
    project = Project(widgets=[Widget("lyrics", "center")])
    output = generate(project, preview=True)
    output["shell.qml"] = r"""
import QtQuick
import Quickshell
ShellRoot {
    QtObject {
        id: track
        property real position: 2.25
        property real length: 90
        property bool isPlaying: false
        property string trackTitle: "Test"
        property string trackArtist: "Local"
    }
    FloatingWindow {
        id: stage
        implicitWidth: 420; implicitHeight: 230
        WidgetLyrics {
            id: backend; barItem: true; barRole: "lyrics"; player: track
            width: 420; height: 48; fontSize: 20; highlightColor: "#00ff00"
        }
        FaceLyrics {
            id: lyrics; y:60; width: 420; height: 110; model: backend
            options: ({reading:"current", size:56}); ink: "#eeeeee"
        }
        function word(item) {
            if(item.objectName==="lyric-span-0" && item.visible)return item;
            for(const child of item.children || []){
                const found=word(child);if(found)return found;
            }
            return null;
        }
        Timer {
            interval: 300; repeat:true; running:true; property int step:0
            onTriggered: {
                if(step===0){
                    backend.parseLyrics("[offset:250]\n[00:02.00][00:12.00]<00:02.00>Waterfall<00:04.00>\n[00:20.00]Again","");
                } else if(step===1){
                    if(stage.word(backend).fraction!==.25 || stage.word(lyrics).fraction!==.25)
                        throw new Error("Missing partial word on bar or desktop");
                    lyrics.grabToImage(r=>r.saveToFile(QUARTER));
                    track.isPlaying=true;
                } else if(step===2){
                    if(stage.word(lyrics).fraction<=.28 || stage.word(lyrics).fraction>=.6)
                        throw new Error("Sparse position samples did not advance");
                    track.isPlaying=false; track.position=13.25;
                } else if(step===3){
                    if(stage.word(lyrics).fraction!==.75)throw new Error("Repeated timestamps lost word timing");
                    lyrics.grabToImage(r=>r.saveToFile(THREE_FOURTHS));
                } else if(step===4){
                    track.position=15;
                    if(!lyrics.interlude || backend.currentLine)throw new Error("Missed instrumental break");
                    track.position=1.75;
                } else {
                    if(stage.word(lyrics).fraction!==0 || !backend.currentLine)throw new Error("Rewind failed");
                    backend.animated=false;
                    if(lyrics.sweep || backend.sweep)throw new Error("Animation switch ignored");
                    console.log("WORD_FILL_OK");Qt.quit();
                }
                step++;
            }
        }
    }
}
""".replace("QUARTER",json.dumps(str(tmp_path/"quarter.png"))).replace("THREE_FOURTHS",json.dumps(str(tmp_path/"later.png")))
    log = run_quickshell(tmp_path, output)
    assert "WORD_FILL_OK" in log and "Error:" not in log and "Binding loop" not in log, log

    def green_pixels(name):
        image = QImage(str(tmp_path/name))
        assert not image.isNull()
        return sum(c.green()-c.red()>100 for y in range(image.height()) for x in range(image.width())
                   if (c:=image.pixelColor(x,y)).alpha()>128)
    assert green_pixels("later.png") > 2*green_pixels("quarter.png") > 100


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest needed for pointer checks")
def test_bar_lyrics_controls_offer_preview_playback_before_acting(tmp_path):
    output=generate(Project(widgets=[Widget("lyrics","center")],motion="Off"),preview=True)
    output["shell.qml"]=output["shell.qml"].replace("import QtQuick\n","import QtQuick\nimport QtTest\n").replace(
        "    Bar {}",'''
    QtObject {
        id: fake
        property string trackTitle: "Song"
        property string trackArtist: "Test"
        property bool canControl: true
        property bool canTogglePlaying: true
        property bool isPlaying: true
        property int clicks: 0
        function togglePlaying(){clicks++;isPlaying=!isPlaying;}
    }
    FloatingWindow {
        implicitWidth: 320; implicitHeight: 48
        WidgetLyrics { id: lyrics; anchors.fill: parent; barItem:true; barRole:"lyrics"; player:fake; source:"Off" }
        TestEvent { id: pointer }
        Timer {
            property int step: 0
            running:true;repeat:true;interval:400
            function find(item) {
                if(item.objectName==="media-play")return item;
                for(const child of item.children || []){
                    const match=find(child);
                    if(match)return match;
                }
                return null;
            }
            onTriggered:{
                const button=find(lyrics);
                if(!button || !button.visible)throw new Error("Missing bar playback");
                if(step===0){
                    pointer.mouseClick(button,12,12,Qt.LeftButton,Qt.NoModifier,10);
                    if(!Theme.playbackRequested || fake.clicks!==0)throw new Error("Preview gate bypassed");
                }else if(step===2){
                    if(!Theme.playbackEnabled || fake.clicks!==0)throw new Error("Preview confirmation failed");
                    pointer.mouseClick(button,12,12,Qt.LeftButton,Qt.NoModifier,10);
                    if(fake.clicks!==1 || fake.isPlaying)throw new Error("No pause after enabling");
                    lyrics.showControls=false;
                    if(lyrics.trailingWidth!==0 || find(lyrics))throw new Error("Hidden controls still active");
                    console.log("LYRICS_TRANSPORT_OK");Qt.quit();
                }
                step++;
            }
        }
    }
''').replace('objectName: "enable-preview-music"','''
                        id: confirm
                        TestEvent { id: accept }
                        Timer {
                            interval:200;running:true
                            onTriggered:accept.mouseClick(confirm,20,16,Qt.LeftButton,Qt.NoModifier,10)
                        }
''')
    log=run_quickshell(tmp_path,output)
    assert "LYRICS_TRANSPORT_OK" in log and "Error:" not in log,log


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest needed for pointer checks")
def test_transcript_click_seeks_and_follows_after_a_jump(tmp_path):
    output=generate(Project(widgets=[Widget("lyrics","center")],motion="Off"))
    output["shell.qml"]=r'''
import QtQuick
import Quickshell
import QtTest
ShellRoot {
    QtObject {
        id: fake
        property string trackTitle: "Example"
        property string trackArtist: "Test"
        property bool canSeek: true
        property real position: 0
        property real length: 60
    }
    WidgetLyrics { id: backend; source:"Off"; player:fake; fontSize:24 }
    FloatingWindow {
        implicitWidth: 400; implicitHeight: 208
        TestEvent { id: pointer }
        FaceLyrics { id: reader; anchors.fill: parent; model: backend; options: ({reading:"transcript",size:22}) }
        Timer {
            property int step: 0
            interval:350; running:true; repeat:true
            onTriggered:{
                const list=reader.children.find(c=>c.objectName==="lyric-transcript");
                if(step===1)backend.parseLyrics(Array.from({length:12},(_,i)=>"[00:"+i*4+".00]Verse "+i).join("\n"),"");
                if(step===2){
                    const row=list.itemAtIndex(1);
                    pointer.mouseClick(row,row.width/2,row.height/2,Qt.LeftButton,Qt.NoModifier,10);
                    if(fake.position!==4 || backend.currentIndex!==1)throw new Error("Click did not seek");
                    fake.position=36.4;backend.updateLine();
                }
                if(step===3){
                    const row=list.itemAtIndex(9);
                    if(!reader.following || !row || row.y<list.contentY-1 || row.y+row.height>list.contentY+list.height+1)
                        throw new Error("Current row lost on jump");
                    reader.following=false;backend.followPlayback=false;
                    reader.resumeFollow();
                    if(!backend.followPlayback || list.currentIndex!==9)throw new Error("Follow did not resume");
                    console.log("SEEK_OK");Qt.quit();
                }
                step++;
            }
        }
    }
}
'''
    log=run_quickshell(tmp_path,output)
    assert "SEEK_OK" in log and "Error:" not in log,log
