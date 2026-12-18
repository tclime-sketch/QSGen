"""Exercise the actual generated player, productivity controls and Settings handoff."""
import hashlib
import json
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.generator import generate
from qsgen.model import DESKTOP, DesktopWidget, Project, Widget
from qsgen.settings import (
    KEYS,
    LOGO,
    PAGES,
    SOURCE,
    merge_settings,
    project_settings,
)
from qsgen.ui.window import MainWindow


def test_original_settings_and_scoped_exports():
    pinned = json.loads(SOURCE.joinpath("source.json").read_text())["sha256"]
    assert len(pinned) == 102
    for path, digest in pinned.items():
        assert hashlib.sha256(SOURCE.joinpath(path).read_bytes()).hexdigest() == digest
    project = Project(widgets=[Widget("controlcenter", "right")])
    preview = generate(project, preview=True)
    assert not any(name.startswith("ShellSettings/") for name in preview)
    assert "open-settings.json" in preview["WidgetControlcenter.qml"]
    assert "--settings" not in preview["WidgetControlcenter.qml"]
    exported = generate(project)
    assert not any(name.startswith("ShellSettings/") for name in exported)
    assert '"--settings", root.projectFolder + "/qsgen-project.json"' in exported["WidgetControlcenter.qml"]
    private = project_settings(project)
    assert private["qsgen.svg"] == LOGO.read_text()
    assert "QSGen" in private["shell.qml"] and 'source: "qsgen.svg"' in private["MoonLogo.qml"]
    assert "HomePage.qml" not in private and not any(name.startswith("Live/") for name in private)
    for path, contents in private.items():
        # The original QSGen chrome remains side-effect-free. The separately
        # hosted real Nexus modules intentionally include upstream services;
        # their draft/device guards are covered in test_caelestia_runtime.py.
        if path.endswith(".qml") and "/" not in path and not path.startswith("Caelestia"):
            for marker in ("Quickshell.env(", "execDetached(", "Process {", "rice-settings", "Live shell"):
                assert marker not in contents, (path, marker)


def test_project_settings_allowed_values_and_conflicts():
    project = Project()
    for rows in PAGES.values():
        for field in rows:
            key = field["key"]
            if key not in KEYS:
                continue
            values = {"boolean": [False, True], "enum": field.get("choices"),
                      "integer": [field.get("min"),field.get("max")]}.get(field["type"],[getattr(project,key)])
            for value in values:
                assert getattr(merge_settings(project, project, {key: value}), key) == value
    for patch in ({"height": 9999}, {"desktopWidgets": []}, {"barMotion": 1}, {"materialTone": "Blue"}):
        with pytest.raises(ValueError):
            merge_settings(project, project, patch)
    changed = Project(height=85)
    with pytest.raises(ValueError, match="also edited"):
        merge_settings(changed, project, {"height": 68})
    assert changed.height == 85


def test_project_settings_real_search_and_editor_undo(tmp_path, qt_application_lifetime):
    original = Project()
    files = project_settings(original)
    files["shell.qml"] = files["shell.qml"].replace("    id: win", """
    id: win
    Timer {
        running: true; interval: 270; repeat: true; property int n: 0
        onTriggered: {
            if (n<13) win.page=n;
            if (n===13) win.runSearch("height");
            if (n===15) {
                if (!win.results.length) throw new Error("Missing search index");
                win.openResult(win.results[0]);
            }
            if (n===17) {
                if(win.page!==3)throw new Error("Height is on the Bar layout page");
                win.edit("height",76); win.edit("pulseBar",true);
                win.edit("spacing",21); win.edit("spacing",win.initial.spacing);
                win.submit();
            }
            if (n===18) Qt.quit();
            n++;
        }
    }""", 1)
    log = run_quickshell(tmp_path, files, timeout=8)
    assert "Error:" not in log and "Unable to assign" not in log, log
    assert not (tmp_path/"home/.config/rice").exists()
    packet = json.loads((tmp_path/"changes.json").read_text())
    assert packet["keep"] is True
    patch = packet["changes"]
    assert patch == {"height": 76, "pulseBar": True, "theme": "custom"}
    window = MainWindow()
    try:
        window.project.spacing = 17
        window.changed()
        before = window.project.to_json()
        window.use_settings(original, patch)
        assert window.project.height == 76 and window.project.pulseBar and window.project.spacing == 17
        window.undo_project()
        assert window.project.to_json() == before
    finally:
        window.saved_snapshot = window.project.to_json()
        window.close()


def test_settings_close_discards_changes(tmp_path):
    files = project_settings(Project())
    files["shell.qml"] = files["shell.qml"].replace("    id: win", """
    id: win
    Timer { running: true; interval: 320; onTriggered: {
        win.edit("height",78); console.log("CLOSING",win.draft.height); win.closeNow();
    } }""", 1)
    assert "CLOSING 78" in run_quickshell(tmp_path, files, timeout=2)
    assert not (tmp_path/"changes.json").exists()


def test_nocturne_starter_and_independent_styles(qt_application_lifetime):
    window = MainWindow()
    try:
        window.add_starter_desktop()
        assert window.project.desktopWidgets
        assert all(w.appearance == "nocturne" for w in window.project.desktopWidgets)
        assert set(KEYS) <= vars(window.project).keys()
        window.desktop_library.filter("nocturne", "All categories")
        for role in DESKTOP:
            assert not window.desktop_library.styles[role, "nocturne"].isHidden()
    finally:
        window.saved_snapshot = window.project.to_json()
        window.close()


def test_nocturne_sessions_history_and_opt_in_saving(tmp_path):
    cards = [DesktopWidget(name, appearance="nocturne") for name in ("notes","todos","focus","resources","calendar")]
    cards[0].props["autoSave"] = cards[1].props["autoSave"] = True
    cards.append(DesktopWidget("notes", instance=2, appearance="nocturne"))
    cards.append(DesktopWidget("todos", instance=2, appearance="nocturne", props={"autoSave": True}))
    (tmp_path/"desktop-todos_2.json").write_text("corrupt")
    output = floating_desktop(generate(Project(widgets=[], desktopWidgets=cards), preview=True), """
    Timer {
        running: true; interval: 650
        onTriggered: {
            const face=content.item.children.find(c=>c.objectName==="widget-composition");
            const model=face.dataModel;
            switch(frame.widgetId) {
            case "notes":
                model.noteText="Draft";model.noteText="Final";
                break;
            case "todos":
                model.addTaskText("Read");model.addTaskText("Write");model.updateTask(0,false);
                face.dispatch("clearFinished");
                if(model.tasks.length!==1)throw new Error("Clear completed");
                face.dispatch("undoTask");
                if(model.tasks.length!==2 || model.remaining!==1)throw new Error("Undo");
                break;
            case "focus":
                face.dispatch("longer");
                if(model.secondsLeft!==1800)throw new Error("Adjust");
                face.dispatch("toggle");face.dispatch("shorter");
                if(model.durationMinutes!==30)throw new Error("Active session changed");
                model.completed=3; model.deadline=Date.now()-1; model.tick();
                if(!model.longBreak || model.secondsLeft!==900 || model.active)throw new Error("Long break");
                face.dispatch("skip");
                if(model.secondsLeft!==1500 || model.completed!==4 || model.progress!==0)throw new Error("Skip");
                break;
            case "resources":
                model.previousTime=0;
                model.acceptNetwork("a\\nb\\neth0: 100 0 0 0 0 0 0 0 300",1000);
                model.acceptNetwork("a\\nb\\neth0: 2100 0 0 0 0 0 0 0 1300",2000);
                if(model.network!=="2.0K/s" || model.upload!=="1.0K/s")throw new Error("Network rates");
                for(let i=1;i<=35;i++){
                    model.acceptCpu("cpu "+i+" 0 0 "+3*i);
                    model.acceptMemory("MemTotal: 1024\\nMemAvailable: 512");
                }
                if(model.cpuHistory.length!==30 || model.cpuHistory[29]!==.25 ||
                   model.ramHistory.length!==30 || model.ramHistory[29]!==.5)throw new Error("History");
                break;
            case "calendar":
                const today=face.words("$selectedDate");
                face.dispatch("nextMonth");
                if (face.words("$selectedDate")===today)throw new Error("Month did not change");
                face.dispatch("today");
                if(face.words("$selectedDate")!==today)throw new Error("Today");
            }
            console.log("OK:"+frame.instanceKey);
        }
    }
""")
    log = run_quickshell(tmp_path, output, timeout=2.8)
    assert "Error:" not in log and log.count("OK:") == len(cards), log
    assert json.loads((tmp_path/"desktop-notes.json").read_text()) == "Final"
    assert not (tmp_path/"desktop-notes_2.json").exists()
    assert json.loads((tmp_path/"desktop-todos.json").read_text()) == [
        {"text":"Read", "done":True}, {"text":"Write", "done":False}]
    assert (tmp_path/"desktop-todos_2.json").read_text() == "corrupt"


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(), reason="QtTest needed for pointer checks")
@pytest.mark.parametrize("playback", [False, True])
def test_nocturne_cover_karaoke_and_scrubber(tmp_path, playback):
    artwork = tmp_path/"green cover.png"
    image = QImage(64, 64, QImage.Format_RGB32)
    image.fill(QColor("#00cc00"))
    assert image.save(str(artwork))
    lrc = tmp_path/"song.lrc"
    lrc.write_text("[00:00.00]<00:00.00>Spring <00:02.30>rain\n[00:04.00]Through the window\n")
    card = DesktopWidget("media", appearance="nocturne", props={"lyricsSource":"Local LRC", "lyricFile":str(lrc)})
    project = Project(widgets=[], desktopWidgets=[card], motion="Off")
    output = floating_desktop(generate(project, preview=True, preview_playback=playback), """
    TestEvent { id: pointer }
    function find(item,name) {
        if(item.objectName===name)return item;
        for(const child of item.children || []){
            const result=find(child,name);
            if(result)return result;
        }
        return null;
    }
    Timer {
        running:true; repeat:true; interval:800; property int step:0
        onTriggered:{
            const face=find(content.item,"widget-composition"), model=face.dataModel;
            const art=find(face,"media-toggle-lyrics"), seek=find(face,"music-seek");
            if(step===0){
                if(!face.tinted || Math.abs(model.sampledHue-1/3)>.02)throw new Error("Cover hue: "+model.sampledHue);
                if (model.lyrics)throw new Error("Lyrics loaded before opt-in click");
                pointer.mouseClick(art,art.width/2,art.height/2,Qt.LeftButton,Qt.NoModifier,10);
            } else if(step===1){
                if(!model.reading || model.lyrics.sungCount!==1 ||
                   !find(face,"lyric-current").text.includes("Spring"))throw new Error("Missing karaoke");
                model.player.position=5;
            } else {
                stop();
                if(!find(face,"lyric-current").text.includes("Through"))throw new Error("Stale lyrics");
                pointer.mouseClick(seek,seek.width*.67,seek.height/2,Qt.LeftButton,Qt.NoModifier,10);
                const pos=model.player.position;
                if (Theme.playbackEnabled ? pos<35 || pos>45 : pos!==5)throw new Error("Seek: "+pos);
                pointer.mouseClick(art,art.width/2,art.height/2,Qt.LeftButton,Qt.NoModifier,10);
                if(model.reading)throw new Error("Lyrics did not close");
                model.showArtwork=false;
                if(face.tinted || model.albumCover)throw new Error("Artwork setting");
                console.log("COVER_OK");
            }
            step++;
        }
    }
""")
    output["DesktopFrame.qml"] = "import QtTest\n" + output["DesktopFrame.qml"]
    output["WidgetMedia.qml"] = output["WidgetMedia.qml"].replace("Mpris.players.values", "[stream]").replace(
        "    id: root", """    id: root
    QtObject {
        id: stream
        property string identity: "Test"
        property string trackTitle: "Drizzle"
        property string trackArtist: "Rain"
        property string trackAlbum: ""
        property string trackArtUrl: COVER
        property bool isPlaying: true
        property bool canSeek: true
        property bool canControl: true
        property real position: 1
        property real length: 60
    }
""".replace("COVER", json.dumps(artwork.as_uri())), 1)
    log = run_quickshell(tmp_path, output, timeout=3.5)
    assert "COVER_OK" in log and "Error:" not in log and "Unable to assign" not in log, log


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(), reason="QtTest needed for pointer checks")
def test_lyric_rail_seeks_real_time_and_obeys_preview_and_visibility(tmp_path):
    card = DesktopWidget("lyrics",appearance="nocturne",props={"source":"Local LRC","timingOffset":3000})
    output = generate(Project(widgets=[],desktopWidgets=[card],motion="Off"),preview=True)
    output["shell.qml"] = """
import QtQuick
import QtTest
import Quickshell
ShellRoot {
    QtObject {
        id: track
        property string trackTitle: "Night"
        property string trackArtist: "Day"
        property real position: 15
        property real length: 60
        property bool isPlaying: false
        property bool canControl: true
        property bool canSeek: true
    }
    FloatingWindow {
        id: view
        implicitWidth: 450; implicitHeight: 260
        DesktopLyrics { id: card; anchors.fill: parent }
        TestEvent { id: pointer }
        function rail(item) {
            if(item.objectName==="music-seek")return item;
            for(const child of item.children || []){
                const found=rail(child);if(found)return found;
            }
            return null;
        }
        Timer {
            running: true; interval: 600
            onTriggered: {
                const lyrics=card.children.find(c=>c.songKey!==undefined), seek=view.rail(card);
                lyrics.player=track;
                if(seek.enabled || seek.value!==15 || lyrics.positionSeconds!==18)
                    throw new Error("Permission or timing offset leaked into seek");
                pointer.mouseClick(seek,seek.width*.67,seek.height/2,Qt.LeftButton,Qt.NoModifier,10);
                if(track.position!==15)throw new Error("Disabled slider sent a seek");
                Theme.playbackEnabled=true;
                pointer.mouseClick(seek,seek.width*.67,seek.height/2,Qt.LeftButton,Qt.NoModifier,10);
                if(Math.abs(track.position-40)>1 || lyrics.positionSeconds!==track.position+3)
                    throw new Error("Seek did not reach player and lyrics");
                track.canSeek=false;
                if(seek.enabled)throw new Error("Non-seekable player");
                lyrics.showControls=false;
                if(seek.visible)throw new Error("Hidden controls left the seek rail behind");
                console.log("LYRIC_SEEK_OK");Qt.quit();
            }
        }
    }
}
"""
    log = run_quickshell(tmp_path,output)
    assert "LYRIC_SEEK_OK" in log and "Error:" not in log,log
