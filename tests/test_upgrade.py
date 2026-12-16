import hashlib
import json

import pytest
from PySide6.QtGui import QImage
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import clamp_geometry, place_widget, resize_desktop, resize_edges
from qsgen.desktop_styles import DESKTOP_APPEARANCES, DESKTOP_IDENTITIES
from qsgen.generator import generate
from qsgen.model import DESKTOP, Project, Widget


def test_overflow_is_opt_in_roundtrips_and_preserves_geometry_on_output_change():
    project = Project(widgets=[], desktopAllowOverflow=True)
    card = place_widget(project, "clock", -120, -40)
    card.width = 2200
    before = card.x, card.y, card.width, card.height
    project.validate()
    assert Project.from_json(project.to_json()).to_json() == project.to_json()
    resize_desktop(project, 1280, 720)
    assert (card.x, card.y, card.width, card.height) == before
    assert clamp_geometry(project, card, -50, 9000, 5000, 5000) == (-50, 8192, 4096, 4096)
    assert resize_edges(project, card, (-120, -40, 360, 210), -60, -80, "lt") == (-180, -120, 420, 290)
    assert resize_edges(project, card, (8192, 8192, 360, 210), 100, 100, "lt")[:2] == (8192, 8192)
    project.desktopAllowOverflow = False
    with pytest.raises(ValueError):
        project.validate()


@pytest.mark.parametrize("x,y,w,h,visible", [
    (-100, -40, 360, 210, True), (1820, 980, 360, 210, True),
    (2200, 100, 360, 210, False), (-400, 0, 360, 210, False),
    (-100, -40, 2400, 1200, True),
])
def test_runtime_overflow_clips_surface_without_relocating_content(tmp_path, x, y, w, h, visible):
    project = Project(widgets=[], desktopAllowOverflow=True, motion="Off")
    card = place_widget(project, "clock", x, y)
    card.width, card.height = w, h
    output = floating_desktop(generate(project, preview=True), """
    Timer {
        interval: 800; running: true
        onTriggered: {
            if (frame.layoutX!==X || frame.layoutY!==Y || frame.layoutWidth!==W || frame.layoutHeight!==H)
                throw new Error("Overflow geometry was changed");
            if (surface.width!==W || surface.height!==H || surface.x!==X-frame.windowX || surface.y!==Y-frame.windowY)
                throw new Error("Content was scaled/repositioned instead of clipped");
            if (frame.visible!==VISIBLE || frame.implicitWidth!==Math.max(1,frame.visibleWidth))
                throw new Error("Incorrect output intersection");
            if (typeof frame.resizeCard!=="undefined") throw new Error("Runtime resizing reintroduced");
            console.log("OVERFLOW_OK");
        }
    }
""".replace("!==X", f"!=={x}").replace("!==Y", f"!=={y}")
        .replace("!==W", f"!=={w}").replace("!==H", f"!=={h}").replace("X-frame", f"{x}-frame")
        .replace("Y-frame", f"{y}-frame").replace("VISIBLE", str(visible).lower()))
    output["DesktopFrame.qml"] = output["DesktopFrame.qml"].replace(
        'readonly property real screenWidth: screen && screen.width > 0 ? screen.width : Theme.desktopWidth',
        'readonly property real screenWidth: 1920',
    ).replace(
        'readonly property real screenHeight: screen && screen.height > 0 ? screen.height : Theme.desktopHeight',
        'readonly property real screenHeight: 1080',
    )
    assert "OVERFLOW_OK" in run_quickshell(tmp_path, output)


def test_overflow_editor_recovery_and_turning_off_keep_content(qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window = MainWindow()
    try:
        window.workspace.setCurrentIndex(1)
        window.set_desktop_overflow(True)
        window.place_desktop("notes", -120, -80)
        card = window.project.desktopWidgets[0]
        card.props["initialText"] = "Keep this"
        window.select("notes")
        assert window.geometry_editors["x"].minimum() == -8192
        window.recover_desktop_widget("notes")
        assert card.x >= 0 and card.y >= 0
        window.set_desktop_geometry("notes", 2200, -40, card.width, card.height)
        window.set_desktop_overflow(False)
        assert card.x+card.width <= window.project.desktopWidth and card.y >= 0
        assert card.props["initialText"] == "Keep this"
        window.undo_project()
        assert window.project.desktopAllowOverflow and window.project.desktopWidgets[0].y == -40
    finally:
        window.saved_snapshot = window.project.to_json()
        window.close()


def test_taskbar_new_controls_roundtrip_and_no_shell_injection():
    project = Project(barWidthPercent=70, barAlignment="right", barVerticalPadding=3,
                      barPillRadius=4, barBackgroundColor="#112233", barBorderColor="#abcdef",
                      barAccentEdge="Bottom", barAccentThickness=4, barReserveSpace=False,
                      barLeftSpacing=4, barCenterSpacing=8, barRightSpacing=12)
    assert Project.from_json(project.to_json()).to_json() == project.to_json()
    output = generate(project)
    assert "exclusionMode: ExclusionMode.Ignore" in output["Bar.qml"]
    assert "spacing: 4" in output["Bar.qml"] and "spacing: 12" in output["Bar.qml"]
    assert 'barPillRadius: 4' in output["Theme.qml"]
    assert 'barOutlineColor: "#abcdef"' in output["Theme.qml"]
    for key, value in (("barWidthPercent", 0), ("barReserveSpace", "true"), ("barAlignment", "top"),
                       ("barBackgroundColor", '"; command();')):
        bad = Project()
        setattr(bad, key, value)
        with pytest.raises(ValueError):
            generate(bad)


@pytest.mark.parametrize("page", ["Dashboard", "Media", "Agenda", "Notes", "Power"])
def test_controlcenter_real_pages_and_preview_safety(tmp_path, page):
    project = Project(widgets=[Widget("controlcenter", "right", props={"startPage": page})])
    output = generate(project, preview=True)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 520; implicitHeight: 780
        WidgetControlcenter { id: center; anchors.fill: parent; embedded: true; panelOpen: true; startPage: __PAGE__ }
        Timer {
            interval: 1300; running: true
            onTriggered: {
                if (center.page!==__PAGE__) throw new Error("Wrong opening page");
                if (!Theme.previewMode) throw new Error("Missing preview isolation");
                center.panelSurface.grabToImage(result => {});
                console.log("CENTER_PAGE_OK");
            }
        }
    }
}
""".replace("__PAGE__", json.dumps(page))
    log = run_quickshell(tmp_path, output)
    assert "CENTER_PAGE_OK" in log and "Error:" not in log, log


def test_controlcenter_preserves_unsaved_notes_when_switching_pages(tmp_path):
    output = generate(Project(widgets=[Widget("controlcenter", "right", props={"startPage": "Notes"})]), preview=True)
    output["WidgetControlcenter.qml"] = output["WidgetControlcenter.qml"].replace("    id: root", """
    id: root
    Timer {
        property int stage: 0
        interval: 400; running: true; repeat: true
        onTriggered: {
            function notes(item) {
                if (item.noteText!==undefined) return item;
                for (const child of item.children || []) { const found=notes(child); if(found)return found; }
                return null;
            }
            if (stage===0) notes(notesPage.item).noteText="Unsaved but retained";
            if (stage===1) root.page="Dashboard";
            if (stage===2) root.page="Notes";
            if (stage===3) {
                if(notes(notesPage.item).noteText!=="Unsaved but retained") throw new Error("Navigation discarded notes");
                console.log("CENTER_NOTES_RETAINED");stop();
            }
            stage++;
        }
    }
""", 1)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow { implicitWidth: 500; implicitHeight: 700
        WidgetControlcenter { anchors.fill: parent; embedded: true; panelOpen: true; startPage: "Notes" }
    }
}
"""
    assert "CENTER_NOTES_RETAINED" in run_quickshell(tmp_path, output)


def test_lyrics_enhanced_word_timestamps_seek_retry_and_safe_markup(tmp_path):
    output = generate(Project(widgets=[Widget("lyrics", "center", props={"source": "Off"})]), preview=False)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetLyrics { id: lyrics; source: "Off"; player: fake }
    QtObject {
        id: fake
        property string trackTitle: "Demo"
        property string trackArtist: "Sample"
        property string trackAlbum: ""
        property bool canSeek: true
        property real position: 2.5
        property real length: 60
    }
    Timer {
        interval: 900; running: true
        onTriggered: {
            lyrics.parseLyrics("[00:02.00]<00:02.00>Keep <00:03.00><b>safe\\n[00:05.00]Next line","");
            if (!lyrics.hasWordTiming || lyrics.currentLine!=="Keep <b>safe") throw new Error("Enhanced LRC not parsed");
            const markup=lyrics.coloredLine();
            if (!markup.includes("&lt;b&gt;safe") || markup.includes("<b>safe")) throw new Error("Lyrics injected markup");
            if (Math.abs(lyrics.lineProgress-1/6)>.01) throw new Error("Line progress timing wrong");
            if (!lyrics.seekToLine(1) || fake.position!==5) throw new Error("Line seeking failed");
            fake.position=2.5; lyrics.updateLine();
            lyrics.parseLyrics("[00:02.00]Plain line\\n[00:05.00]Next","");
            if (lyrics.hasWordTiming || lyrics.coloredLine()!=="Plain line") throw new Error("Invented karaoke timing");
            console.log("ENHANCED_LYRICS_OK");
        }
    }
}
"""
    assert "ENHANCED_LYRICS_OK" in run_quickshell(tmp_path, output)


@pytest.mark.parametrize("widget_id", DESKTOP)
@pytest.mark.parametrize("minimum", [False, True])
def test_generated_identity_bodies_render_for_every_widget_and_preset(tmp_path, widget_id, minimum):
    project = Project(widgets=[], motion="Off")
    card = place_widget(project, widget_id)
    card.appearance = "square"
    if widget_id == "visualizer":
        card.props["captureAudio"] = False
    if widget_id == "lyrics":
        card.props["source"] = "Off"
    if widget_id == "notes":
        card.props["initialText"] = "Independent compositions.\nFonts, shapes and reading order."
    if widget_id == "todos":
        card.props["initialTasks"] = "Create something\nKeep a quiet moment"
    output = generate(project, preview=True)
    shell = ["import QtQuick", "import Quickshell", "ShellRoot {"]
    component = "Desktop"+widget_id[0].upper()+widget_id[1:]
    for appearance in DESKTOP_APPEARANCES:
        shell.append(f"""
    DesktopFrame {{
        widgetId: {json.dumps(widget_id)}
        cardTitle: {json.dumps(widget_id)}
        appearanceName: {json.dumps(appearance)}
        initialWidth: {DESKTOP[widget_id]["minWidth" if minimum else "width"]}
        initialHeight: {DESKTOP[widget_id]["minHeight" if minimum else "height"]}
        minimumWidth: {DESKTOP[widget_id]["minWidth"]}
        minimumHeight: {DESKTOP[widget_id]["minHeight"]}
        headerFont: Theme.appearancePresets[appearanceName].font
        bodyComponent: Component {{ {component} {{}} }}
    }}
""")
    output["shell.qml"] = "\n".join(shell)+"\n}"
    if widget_id == "visualizer":
        output["WidgetVisualizer.qml"] = output["WidgetVisualizer.qml"].replace(
            "Component.onCompleted: { ready=true; displayLevels=levels.slice(); }",
            'Component.onCompleted: { ready=true; acceptFrame(Array.from({length:24},(_,i)=>20+60*Math.abs(Math.sin(i*.4))).join(";")); }',
        )
    output = floating_desktop(output, """
    Timer {
        interval: 1200; running: true
        onTriggered: {
            if (content.width<40 || content.height<30) throw new Error("Invalid composition bounds");
            if (!Theme.appearancePresets[frame.appearanceName].scene) throw new Error("Missing identity");
            surface.grabToImage(result => {
                if(result.saveToFile(OUTPUT+frame.appearanceName+".png")) console.log("IDENTITY:"+frame.appearanceName);
            });
        }
    }
""".replace("OUTPUT", json.dumps(str(tmp_path)+"/")))
    # Concurrent month views create hundreds of date controls. Allow the
    # software renderer to finish the asynchronous PNG writes under load.
    log = run_quickshell(tmp_path, output, timeout=9 if widget_id=="calendar" else 4)
    assert "Error:" not in log and "Unable to assign" not in log, log
    hashes = set()
    for appearance in DESKTOP_APPEARANCES:
        assert "IDENTITY:"+appearance in log, log
        image = QImage(str(tmp_path/(appearance+".png")))
        assert not image.isNull()
        hashes.add(hashlib.sha256(bytes(image.constBits())).hexdigest())
    assert len(hashes) == len(DESKTOP_APPEARANCES) if widget_id!="visualizer" else len(hashes)>=8


def test_each_design_identity_has_unique_grid_font_and_visual_language():
    assert len(DESKTOP_IDENTITIES) == len(DESKTOP_APPEARANCES) == 52
    signatures = {(entry["scene"], tuple(entry["primary"]), tuple(entry["secondary"]), entry["font"])
                  for entry in DESKTOP_IDENTITIES.values()}
    assert len(signatures) == len(DESKTOP_APPEARANCES)
    assert len({entry["font"] for entry in DESKTOP_IDENTITIES.values()}) >= 7


@pytest.mark.parametrize("shape", ["Silk","Mirror","Ribbon","Contour","Orbit","Spikes","Dots","Steps"])
def test_audio_wave_geometries_gain_decay_and_silence(tmp_path, shape):
    project = Project(widgets=[], motion="Off")
    card = place_widget(project,"visualizer")
    card.props.update(captureAudio=False,waveShape=shape,secondaryColor="#ee88bb",bassBoost=175,
                      responseCurve=70,waveHeight=90,glow=35)
    output = floating_desktop(generate(project,preview=True), """
    Timer {
        interval: 600; running: true
        onTriggered: {
            content.item.acceptFrame(Array.from({length:24},(_,i)=>10+i*3).join(";"));
            if (content.item.effectiveShape!==SHAPE) throw new Error("Geometry selection ignored");
            surface.grabToImage(result=> {
                if(result.saveToFile(OUTPUT)) console.log("GEOMETRY_OK");
            });
        }
    }
""".replace("SHAPE",json.dumps(shape.lower())).replace("OUTPUT",json.dumps(str(tmp_path/"wave.png"))))
    log = run_quickshell(tmp_path,output)
    assert "GEOMETRY_OK" in log and "Error:" not in log, log
    image = QImage(str(tmp_path/"wave.png"))
    assert not image.isNull()
    assert all(image.pixelColor(x,0).alpha()==0 for x in range(image.width()))
    assert any(image.pixelColor(x,y).alpha()>0 for x in range(image.width()) for y in range(image.height()))
