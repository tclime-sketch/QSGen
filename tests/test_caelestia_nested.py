"""Opt-in complete upstream shell test. Opens only a sandboxed nested window."""
import json
import os
import re
import signal
import subprocess

import pytest

from qsgen.caelestia_preview import command, lua_compositor
from qsgen.desktop import place_widget
from qsgen.generator import generate, write_files
from qsgen.model import Project
from qsgen.settings import project_settings


@pytest.mark.skipif(os.environ.get("QSGEN_TEST_NESTED") != "1", reason="Opt-in isolated compositor test")
def test_actual_full_shell_with_draggable_desktop(tmp_path):
    if not lua_compositor():
        pytest.skip("This virtual input harness targets Lua Hyprland")
    helper = os.environ.get("QSGEN_TEST_POINTER")
    if not helper:
        pytest.skip("Compile tests/caelestia_pointer.c against the wlr virtual-pointer protocol first")
    project = Project(shellMode="Caelestia", compositor="Hyprland", desktopWidth=1280, desktopHeight=720)
    # Startup hover under a tiling host can open a modal drawer over the test
    # target. Use upstream-supported hover preferences for this drag test.
    project.caelestiaConfig = {"dashboard": {"showOnHover": False}, "sidebar": {"showOnHover": False}}
    notes = []
    for slot, appearance in enumerate(("square", "soft-square", "tide-quay"), 1):
        card = place_widget(project, "notes", 170 + (slot-1)*320, 80, instance=slot)
        card.width = card.height = 280
        card.appearance = appearance
        notes.append(card)
    place_widget(project, "dssNotes", 400, 400)
    place_widget(project, "dssTodo", 770, 330)
    # Both original decorative surfaces cover the pointer target. A successful
    # real drag also verifies that neither visualizer steals desktop input.
    for role in ("visualizer", "dssVisualizer"):
        wave = place_widget(project, role, 170, 80)
        wave.width = wave.height = 280
        if role == "visualizer":
            wave.props["captureAudio"] = False
    output = generate(project, preview=True)
    output["DesktopFrame.qml"] = output["DesktopFrame.qml"].replace(
        'if(!(mouse.modifiers & Qt.AltModifier))',
        'console.log("DESKTOP_DRAG_PRESS",mouse.modifiers,frame.layoutX,frame.layoutY); if(!(mouse.modifiers & Qt.AltModifier))')
    output["DesktopFrame.qml"] = output["DesktopFrame.qml"].rsplit("}", 1)[0] + """
    Timer {
        interval: 1200; running: true
        onTriggered: {
            if (frame.frameless) {
                if (surface.color.a !== 0 || surface.border.width !== 0
                    || inputRegion.item !== null || inputRegion.width !== 0 || inputRegion.height !== 0)
                    throw new Error("QSGen visualizer lost transparency or click-through");
                console.log("QSGEN_VISUALIZER_MASK_OK");
                return;
            }
            const note=content.item.children.find(c => c.noteText !== undefined);
            if (!note || !note.canSave) throw new Error("Missing independent writable note");
            note.noteText="Text for "+frame.instanceKey;
            note.saveNote();
            frame.savePlacement();
            content.item.grabToImage(result => {
                if (!result.saveToFile(Quickshell.shellPath(frame.instanceKey+".png")))
                    throw new Error("Could not capture independent note");
            });
        }
    }
}
"""
    key = "DarkShadowShell/NotesWidget.qml"
    output[key] = output[key].replace("id: nt", """id: nt
    Timer { interval: 1200; running: true; onTriggered: edit.text="Native note "+nt.storeKey }""", 1)
    key = "DarkShadowShell/TodoWidget.qml"
    output[key] = output[key].replace("id: td", """id: td
    Timer { interval: 1200; running: true; onTriggered: td.add("Native task "+td.storeKey) }""", 1)
    key = "DarkShadowShell/WidgetWindow.qml"
    output[key] = output[key].rsplit("}", 1)[0] + """
    Timer {
        interval: 3500; running: true
        onTriggered: {
            if (w.passive) {
                if (w.color.a !== 0 || w.mask.item.width !== 0 || w.mask.item.height !== 0)
                    throw new Error("Original DarkShadow visualizer lost transparency or click-through");
                console.log("DARKSHADOW_VISUALIZER_MASK_OK");
            } else inner.grabToImage(result => {
                if (!result.saveToFile(Quickshell.shellPath(w.objectName+".png")))
                    throw new Error("Could not capture original DarkShadow widget");
                console.log("ORIGINAL_DARKSHADOW_BODY_RENDERED",w.objectName);
            });
        }
    }
}
"""
    # Input goes through the actual compositor hit regions and Qt handlers,
    # not a call to moveCard(). The keyboard modifier is also a Wayland client.
    output["shell.qml"] = output["shell.qml"].replace("import QtQuick\n", "import QtQuick\nimport Quickshell.Io\n", 1)
    output["shell.qml"] = output["shell.qml"].replace("ShellRoot {", """ShellRoot {
    Process {
        id: pointer
        command: [POINTER, "250","220","80","-50", String(Quickshell.screens[0].width),String(Quickshell.screens[0].height)]
        stdout: StdioCollector { onStreamFinished: console.log(text) }
    }
    Process { id: screenCapture; command: ["grim",Quickshell.shellPath("combined-shell.png")] }
    Process {
        id: notification
        command: ["notify-send","--app-name=QSGen-Integration","--expire-time=10000","QSGen private notification","Sandbox bus only"]
    }
    Process {
        id: trayProbe
        command: ["dbus-send","--session","--print-reply","--dest=org.kde.StatusNotifierWatcher",
                  "/StatusNotifierWatcher","org.freedesktop.DBus.Properties.Get",
                  "string:org.kde.StatusNotifierWatcher","string:IsStatusNotifierHostRegistered"]
        stdout: StdioCollector { onStreamFinished: {
            if (!text.includes("boolean true")) throw new Error("No private tray host: "+text);
            console.log("UPSTREAM_PRIVATE_TRAY_HOST_OK");
        } }
    }
    Timer {
        interval: 1500; running: true
        onTriggered: {
            const state = ShellState.forScreen(Quickshell.screens[0]);
            for (const key of ["dashboard","launcher","sidebar","session","utilities","osd"]) state[key]=false;
            console.log("NESTED_SCREEN",Quickshell.screens[0].name,Quickshell.screens[0].width,Quickshell.screens[0].height);
        }
    }
    Timer { interval: 2200; running: true; onTriggered: pointer.running=true }
    Timer { interval: 3000; running: true; onTriggered: notification.running=true }
    Timer { interval: 3200; running: true; onTriggered: trayProbe.running=true }
    Timer { interval: 4000; running: true; onTriggered: screenCapture.running=true }
    Timer {
        interval: 5000; running: true
        onTriggered: {
            if (!Notifs.list.some(n => n.summary === "QSGen private notification"))
                throw new Error("Upstream notification service did not receive the sandbox notification");
            console.log("UPSTREAM_PRIVATE_NOTIFICATIONS_OK");
            console.log("ACTUAL_FULL_CAELESTIA_COMBINED_SHELL_LOADED");
            Qt.quit();
        }
    }
""".replace("POINTER", json.dumps(helper)), 1)
    write_files(tmp_path, output)
    args, env = command(tmp_path, project)
    # Do not let real parent-window pointer/keyboard events compete with the
    # virtual devices during this automation. This is test-only child config.
    config = tmp_path/"preview-hyprland.lua"
    with config.open("a") as stream:
        stream.write('\nhl.device({name="wl-pointer",enabled=false})\n')
        stream.write('hl.device({name="wl-keyboard",enabled=false})\n')
        stream.write('hl.device({name="wl_pointer",enabled=false})\n')
        stream.write('hl.device({name="wl_keyboard",enabled=false})\n')
    process = subprocess.Popen(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, start_new_session=True)
    try:
        text, _ = process.communicate(timeout=20)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        text, _ = process.communicate()
        pytest.fail("Nested compositor timed out:\n"+text[-2000:])
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    (tmp_path/"nested-compositor.log").write_text(text)
    log = (tmp_path/"preview-shell.log").read_text()
    assert "ACTUAL_FULL_CAELESTIA_COMBINED_SHELL_LOADED" in log, log
    for error in ("Failed to load configuration", "TypeError:", "ReferenceError:", "Cannot assign"):
        assert error not in log, log
    assert "SANDBOX_VIRTUAL_POINTER_DRAG_SENT" in log, log
    assert "UPSTREAM_PRIVATE_NOTIFICATIONS_OK" in log, log
    assert "UPSTREAM_PRIVATE_TRAY_HOST_OK" in log, log
    data = json.loads((tmp_path/"desktop-layout-notes.json").read_text())
    assert (data["x"],data["y"],data["width"],data["height"]) == (250,30,280,280), (data, log)
    from PySide6.QtGui import QImage

    images = []
    extent = re.search(r"NESTED_SCREEN \S+ (\d+) (\d+)", log)
    assert extent, log
    screen_width, screen_height = map(int, extent.groups())
    for card in notes:
        assert json.loads((tmp_path/f"desktop-{card.key}.json").read_text()) == "Text for "+card.key
        placement = json.loads((tmp_path/f"desktop-layout-{card.key}.json").read_text())
        assert (placement["width"],placement["height"]) == (card.width,card.height)
        if card.instance > 1:
            # The real parent may tile the nested window smaller than the
            # requested output; retain the normal fit-to-output behavior.
            assert (placement["x"],placement["y"]) == (
                min(card.x,screen_width-card.width), min(card.y,screen_height-card.height),
            )
        image = QImage(str(tmp_path/(card.key+".png")))
        assert not image.isNull()
        images.append(bytes(image.constBits()))
    assert len(set(images)) == 3, "The independently styled copies rendered identically"
    assert (tmp_path/"darkshadow/dssNotes/note.txt").read_text().strip() == "Native note dssNotes"
    tasks = json.loads((tmp_path/"darkshadow/dssTodo/.config/rice/todo.json").read_text())
    assert tasks == [{"t": "Native task dssTodo", "done": False}]
    for key in ("dssNotes", "dssTodo"):
        assert "ORIGINAL_DARKSHADOW_BODY_RENDERED "+key in log, log
        image = QImage(str(tmp_path/(key+".png")))
        assert not image.isNull()
        assert any(image.pixelColor(x,y).alpha() for y in range(0,image.height(),5)
                   for x in range(0,image.width(),5))
    assert "QSGEN_VISUALIZER_MASK_OK" in log and "DARKSHADOW_VISUALIZER_MASK_OK" in log, log
    assert (tmp_path/"combined-shell.png").is_file()
    assert not (tmp_path/"home/.config/rice").exists()


@pytest.mark.skipif(os.environ.get("QSGEN_TEST_NESTED") != "1", reason="Opt-in isolated compositor test")
def test_original_nexus_controls_render_and_edit_inside_settings(tmp_path):
    from PySide6.QtGui import QImage

    project = Project(shellMode="Caelestia", compositor="Hyprland")
    output = project_settings(project, preview=True)
    output["shell.qml"] = output["shell.qml"].replace('    color: "transparent"', """
    Timer {
        interval: 800; running: true
        onTriggered: win.findField(win.contentItem,"caelestia-nexus-host").stateModel.currentPageIdx=6
    }
    Timer {
        interval: 1400; running: true
        onTriggered: win.findField(win.contentItem,"caelestia-nexus-host").stateModel.openSubPage(1)
    }
    function originalSwitch(item) {
        if (item.text === "Show on hover" && item.checked !== undefined) return item;
        for (const child of item.children || []) {
            const result=win.originalSwitch(child); if(result) return result;
        }
        return null;
    }
    Timer {
        interval: 2500; running: true
        onTriggered: {
            const host=win.findField(win.contentItem,"caelestia-nexus-host");
            const toggle=win.originalSwitch(host);
            if (!toggle) throw new Error("Missing original Nexus switch control");
            toggle.checked=false;toggle.toggled();
        }
    }
    Timer {
        interval: 3600; running: true
        onTriggered: {
            if (win.changes.caelestiaConfig.dashboard.showOnHover !== false)
                throw new Error("Original Nexus switch did not edit the project draft");
            const host=win.findField(win.contentItem,"caelestia-nexus-host");
            host.grabToImage(result=>{
                if (!result.saveToFile(win.directory+"/nexus-controls.png"))
                    throw new Error("Could not capture original Nexus controls");
                console.log("ORIGINAL_NEXUS_CONTROLS_RENDER_AND_EDIT_OK");
                Qt.quit();
            });
        }
    }
    color: "transparent"
""", 1)
    write_files(tmp_path, output)
    args, env = command(tmp_path, project)
    process = subprocess.Popen(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, start_new_session=True)
    try:
        text, _ = process.communicate(timeout=18)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        text, _ = process.communicate()
        pytest.fail("Nested Settings timed out:\n"+text[-2000:])
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    (tmp_path/"nested-compositor.log").write_text(text)
    log = (tmp_path/"preview-shell.log").read_text()
    assert "ORIGINAL_NEXUS_CONTROLS_RENDER_AND_EDIT_OK" in log, log
    for error in ("Failed to load configuration", "TypeError:", "ReferenceError:", "Cannot assign"):
        assert error not in log, log
    image = QImage(str(tmp_path/"nexus-controls.png"))
    assert not image.isNull()
    pixels = sum(image.pixelColor(x,y).alpha()>0 for y in range(image.height()//2,image.height(),3)
                 for x in range(0,image.width(),3))
    assert pixels>200, "The original Nexus page body was not rendered"
