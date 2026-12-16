"""DarkShadowShell fidelity, isolation and real Quickshell integration."""
import hashlib
import json
import re

import pytest
from PySide6.QtCore import QMimeData
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QComboBox
from test_quickshell_runtime import run_quickshell

from qsgen.desktop import clamp_geometry, place_widget, resize_edges, visualizer_edge
from qsgen.generator import generate
from qsgen.model import DesktopWidget, Project
from qsgen.services import apply
from qsgen.shadow import SHADOW, SOURCE, thumbnail
from qsgen.ui.desktop_library import STYLE_MIME, decode_style
from qsgen.ui.window import MainWindow


def test_upstream_inventory_and_captures():
    manifest = json.loads(SOURCE.joinpath("source.json").read_text())
    assert manifest["commit"] == "b202838e85e805d6a591d3638de098ec00fb4d9b"
    for path, digest in manifest["sha256"].items():
        assert hashlib.sha256(SOURCE.joinpath(path).read_bytes()).hexdigest() == digest, path
    expected = {p[:-4] for p in manifest["sha256"] if p.endswith("Widget.qml")} | {"UserCard"}
    assert len(SHADOW) == 25
    assert {spec["component"] for spec in SHADOW.values()} == expected
    seen = set()
    for key, spec in SHADOW.items():
        for variant in spec["props"].get("variant", {}).get("choices", [""]):
            image = QImage(str(thumbnail(key, variant)))
            assert not image.isNull()
            seen.add(hashlib.sha256(thumbnail(key, variant).read_bytes()).digest())
    assert len(seen) == 45


def test_no_extra_animation_or_material_treatment():
    project = Project(widgets=[], desktopWidgets=[DesktopWidget(k) for k in SHADOW])
    out = generate(project)
    project.motion = "Off"
    project.materialMotion = 0
    project.pulseDesktop = True
    project.materialRoundness = 16
    second = generate(project)
    preview = generate(project, preview=True)
    assert "Desktop.qml" not in out
    for path, content in out.items():
        if not path.startswith("DarkShadowShell/"):
            continue
        assert second[path] == content
        if not path.endswith(".qml"):
            continue
        assert not any(token in content for token in ("PulseTap", "DesktopFrame", "WidgetMotion", "FaceComposition"))
        raw = SOURCE.joinpath(path.split("/")[1])
        def motion(text):
            return [line for line in text.splitlines() if re.search(
                r"Animation|Animator|Behavior|Transition|duration:|interval:|easing\.|SlowSpin|period:", line
            )]
        if raw.is_file():
            assert motion(content) == motion(preview[path]) == motion(raw.read_text()), path
        else:
            assert not re.search(r"Animation|Animator|Behavior|Transition|SlowSpin", content)
    assert out["DarkShadowShell/WidgetWindow.qml"] == SOURCE.joinpath("WidgetWindow.qml").read_text()
    assert "passive: true" in out["DarkShadowShell/Widgets.qml"]
    assert "shadowww-dev" in out["DarkShadowShell/LICENSE"]


def test_mixed_export_and_nested_backup(tmp_path):
    p = Project(widgets=[])
    place_widget(p, "clock").appearance = "square"
    for slot in (1, 2, 3):
        for role in SHADOW:
            place_widget(p, role, instance=slot)
    assert Project.from_json(p.to_json()) == p
    expected = {c.key for c in p.desktopWidgets if c.id in SHADOW}
    out = generate(p)
    assert 'widgetId: "clock"' in out["Desktop.qml"] and "dss" not in out["Desktop.qml"]
    assert set(re.findall(r'objectName: "(dss\w+)"', out["DarkShadowShell/Widgets.qml"])) == expected
    target, _ = apply(p, tmp_path)
    p.desktopWidgets = p.desktopWidgets[:1]
    _, backup = apply(p, tmp_path)
    assert not (target / "DarkShadowShell").exists()
    assert (backup / "DarkShadowShell/bin/rice-stats").is_file()
    assert (backup / "DarkShadowShell/Widgets.qml").read_text() == out["DarkShadowShell/Widgets.qml"]
    with pytest.raises(ValueError):
        DesktopWidget("dssClock", props={"variant": "bad"})
    with pytest.raises(ValueError):
        DesktopWidget("dssPlayer", props={"pulseBand": "Beat"})


def test_native_moves_keep_original_size_and_visualizer_spans_ultrawide():
    project = Project(desktopWidth=5120, desktopHeight=1440)
    for role in SHADOW:
        card = DesktopWidget(role)
        w, h = card.width, card.height
        for x in (161, 331, 603):
            left, top, w, h = clamp_geometry(project, card, x, 79, w, h, snap=16)
            assert (left % 16, top, w, h) == (0, 80, card.width, card.height), role
    strip = place_widget(project, "dssVisualizer")
    assert (strip.x, strip.y, strip.width, strip.height) == (0, 1260, 5120, 180)
    assert Project.from_json(project.to_json()) == project
    strip.props["edge"] = "right"
    assert visualizer_edge(project, strip) == (4940, 0, 180, 1440)
    project.desktopAllowOverflow = True
    assert resize_edges(project, strip, (0, 1260, 5120, 180), 64, 0, "r") == (0, 1260, 5184, 180)


def test_original_folder_and_independent_copies(qt_application_lifetime):
    w = MainWindow()
    try:
        w.show()
        w.workspace.setCurrentIndex(1)
        lib = w.desktop_library
        w.search.setText("darkshadows shell")
        assert lib.shadow_folder.isExpanded() and not lib.shadow_folder.isHidden()
        assert lib.shadow_folder.childCount() == 25 and lib.folders["clock"].isHidden()
        mime = QMimeData()
        mime.setData(STYLE_MIME, b'{"widget":"dssClock","style":"global"}')
        w.choose_desktop_style(*decode_style(mime), 20, 72)
        assert not lib.preview_timer.isActive() and not lib.preview.pixmap().isNull()
        assert not w.findChild(QComboBox, "desktop-card-appearance")
        w.findChild(QComboBox, "prop-dssClock-variant").setCurrentText("stacked")
        lib.copy_button.click()
        w.findChild(QComboBox, "prop-dssClock_2-variant").setCurrentText("analog")
        lib.copy_button.click()
        w.set_prop("variant", "expressive")
        w.edit_desktop_geometry("dssClock_3", "width", 705)
        assert not lib.copy_button.isEnabled()
        assert [(c.props["variant"], c.width, c.height) for c in w.project.desktopWidgets] == [
            ("stacked", 250, 360), ("analog", 290, 290), ("expressive", 705, 330)
        ]
        w.undo_project()
        assert w.property_widget("desktop:dssClock_3").width == 470
        w.redo_project()
        w.lock_desktop("dssClock", True)
        w.set_desktop_geometry("dssClock", 0, 0, 250, 360)
        assert w.property_widget("desktop:dssClock").x == 20
        w.place_desktop("dssVisualizer")
        w.set_prop("edge", "right")
        strip = w.property_widget()
        assert strip.x + strip.width == w.project.desktopWidth and strip.height == w.project.desktopHeight
        assert resize_edges(w.project, strip, (0, 0, 240, 150), 10, 0, "r") == (0, 0, 250, 150)
    finally:
        w.saved_snapshot = w.project.to_json()
        w.close()


def offscreen(project, monkeypatch, **options):
    for key in ("HYPRLAND_INSTANCE_SIGNATURE", "NIRI_SOCKET"):
        monkeypatch.delenv(key, raising=False)
    out = generate(project, **options)
    out["shell.qml"] = out["shell.qml"].replace("    Bar {}", "")
    for component in ("WidgetWindow", "WallLum", "VibeCover"):
        key = f"DarkShadowShell/{component}.qml"
        out[key] = re.sub(r"^    (?:anchors |margins |exclusionMode:|WlrLayershell\.|mask:).*\n", "",
                          out[key].replace("PanelWindow {", "FloatingWindow {"), flags=re.M)
    return out


def test_original_qml_renders_every_component(tmp_path, monkeypatch):
    project = Project(widgets=[], desktopWidgets=[DesktopWidget(k) for k in SHADOW], motion="Off")
    out = offscreen(project, monkeypatch, preview=True)
    out["DarkShadowShell/bin/rice-cava"] = "echo '" + "35;"*64 + "'\nsleep 4\n"
    key = "DarkShadowShell/WidgetWindow.qml"
    out[key] = out[key].replace("id: inner", """
            id: inner
            Timer {
                interval: 1700; running: true
                onTriggered: inner.grabToImage(result=>{
                    if(result.saveToFile(OUTPUT+w.objectName+".png")) console.log("CAPTURE",w.objectName)
                })
            }""".replace("OUTPUT", json.dumps(str(tmp_path)+"/")))
    log = run_quickshell(tmp_path, out, timeout=3.4)
    assert "Error:" not in log and log.count("CAPTURE") == len(SHADOW), log
    for role in SHADOW:
        image = QImage(str(tmp_path / (role+".png")))
        assert not image.isNull()
        assert any(image.pixelColor(x,y).alpha() for x in range(0,image.width(),5)
                   for y in range(0,image.height(),5)), role


@pytest.mark.parametrize("preview", [False, True])
def test_independent_native_data_and_controls(tmp_path, monkeypatch, preview):
    cards = [DesktopWidget(role, instance=slot) for slot in (1,2,3) for role in ("dssNotes","dssTodo")]
    cards += [DesktopWidget("dssMusic"), DesktopWidget("dssNowring"), DesktopWidget("dssFocus")]
    p = Project(widgets=[], desktopWidgets=cards, motion="Off")
    out = offscreen(p, monkeypatch, preview=preview)
    key = "DarkShadowShell/NotesWidget.qml"
    out[key] = out[key].replace("id: nt", """id: nt
    Timer { interval: 650; running: true; onTriggered: edit.text="Saved "+nt.storeKey }""")
    key = "DarkShadowShell/TodoWidget.qml"
    out[key] = out[key].replace("id: td", """id: td
    Timer { interval: 650; running: true; onTriggered: td.add("Task "+td.storeKey) }""")
    key = "DarkShadowShell/Player.qml"
    out[key] = out[key].replace("readonly property var p: pick()", """readonly property var p: QtObject {
        property string trackTitle: "Example"
        property string trackArtist: "Test"
        property string trackArtUrl: ""
        property string trackAlbum: ""
        property bool isPlaying: true
        property bool canTogglePlaying: true
        property bool canSeek: true
        property real position: 15
        property real length: 60
        function togglePlaying() { console.log("ORIGINAL_PLAYBACK") }
    }""")
    key = "DarkShadowShell/Widgets.qml"
    out[key] = "import QtTest\n" + out[key].rsplit("}", 1)[0] + """
    TestEvent { id: pointer }
    Timer { interval: 700; running: true
        onTriggered: {
            pointer.mouseClick(body8,100,100,Qt.LeftButton,Qt.NoModifier,10)
            Player.seekTo(.5)
            console.log("POSITION", Player.p.position)
            body7.open=true
            body9.setFocus(35)
        }
    }
    Connections {
        target: body7
        function onExChanged() {
            if (body7.ex > 0 && body7.ex < 1) console.log("MID_EXPANSION")
            if (body7.ex === 1) Qt.callLater(()=>{if(win7.ch === 332) console.log("EXPANDED")})
        }
    }
}
"""
    log = run_quickshell(tmp_path, out, timeout=4.2)
    assert "Error:" not in log and "MID_EXPANSION" in log and "EXPANDED" in log, log
    assert log.count("ORIGINAL_PLAYBACK") == int(not preview), log
    assert ("POSITION 15" if preview else "POSITION 30") in log, log
    folder = (tmp_path if preview else tmp_path/"data"/"qsgen"/p.name)/"darkshadow"
    for card in cards[:6]:
        if card.id == "dssNotes":
            assert (folder/card.key/"note.txt").read_text().strip() == "Saved "+card.key
        else:
            data = json.loads((folder/card.key/".config/rice/todo.json").read_text())
            assert data == [{"t": "Task "+card.key, "done": False}]
    assert (folder/"dssFocus/minutes").read_text().strip() == "25 35"
    assert not (tmp_path/"home/.config/rice").exists()
