import json
import math

import pytest
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QComboBox
from test_quickshell_runtime import run_quickshell

from qsgen.clock_dials import DIALS, PALETTES, PROFILES
from qsgen.desktop import place_widget
from qsgen.generator import generate
from qsgen.material import contrast
from qsgen.model import DesktopWidget, Project
from qsgen.ui.clock_studio import LOOKS, ClockStudio
from qsgen.ui.faces import paint_face


def test_legacy_bloom_defaults_and_new_dial_choices_roundtrip():
    project = Project()
    card = place_widget(project,"clock")
    card.appearance = "extra-rounded"
    original = json.loads(project.to_json())
    old_props = original["desktopWidgets"][0]["props"]
    for key in list(old_props):
        if key.startswith("dial"):
            del old_props[key]
    restored = Project.from_json(json.dumps(original))
    assert restored == project
    card.props.update(dialDisplay="Hybrid",dialTheme="Night garden",dialFinish="Duotone",
                      dialHands="Lance",dialMotion="Pendulum",dialPace="Half speed",
                      dialSeconds="Hidden",dialDate="ISO date",format="h:mm AP")
    assert Project.from_json(project.to_json()) == project
    output = generate(project)
    assert "ClockDial.qml" in output and "ClockDial 1.0 ClockDial.qml" in output["qmldir"]
    assert 'dialTheme: "Night garden"' in output["DesktopClock.qml"]
    assert 'dialTheme: "Night garden"' not in output["Bar.qml"]
    with pytest.raises(ValueError):
        DesktopWidget("clock",props={"dialTheme":"invalid"})


def test_high_contrast_and_equal_radius_at_every_petal():
    for _,_,paper,ink,minute,seconds in PALETTES.values():
        assert contrast(ink,paper)>=7
        assert min(contrast(minute,paper),contrast(seconds,paper))>=3
    for key,profile in DIALS.items():
        for path in ("path","openPath"):
            knots = profile[path][:-1]
            assert len(knots)==PROFILES[key][1]*12
            for p in knots[::12]:
                assert math.hypot(p[-2]-.5,p[-1]-.5)==pytest.approx(.488,abs=.00001)


@pytest.mark.parametrize("appearance",DIALS)
def test_editor_dial_pixels_do_not_stretch_when_card_changes_shape(appearance):
    project = Project(motion="Off")
    card = DesktopWidget("clock",appearance=appearance)

    def render(w,h):
        image = QImage(w,h,QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        paint_face(painter,card,QRectF(0,0,w,h),project.colors,1,project)
        painter.end()
        return image.copy((w-240)//2,(h-240)//2,240,240)

    square = render(240,240)
    assert square.pixelColor(120,120).alpha()>240
    assert square==render(600,240)==render(240,600)


def test_clock_studio_cancel_commit_undo_and_independent_bar(monkeypatch,qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window = MainWindow()
    try:
        window.show()
        window.workspace.setCurrentIndex(1)
        window.place_desktop("clock")
        window.set_desktop_geometry("clock",125,112,500,310)
        window.lock_desktop("clock",True)
        snapshot = window.project.to_json()
        bar = next(w for w in window.project.widgets if w.id=="clock")

        def edit(dialog):
            dialog.choose_look("Iris • Bloom")
            dialog.controls["dialPace"].setCurrentText("Quarter speed")
            dialog.format.setText("h:mm AP")
            assert window.project.to_json()==snapshot
            return dialog.DialogCode.Accepted if commit else dialog.DialogCode.Rejected

        monkeypatch.setattr(ClockStudio,"exec",edit)
        commit = False
        window.open_clock_studio()
        assert window.project.to_json()==snapshot
        commit = True
        window.open_clock_studio()
        changed = window.project.to_json()
        card = window.project.desktopWidgets[0]
        assert (card.x,card.y,card.width,card.height,card.locked)==(125,112,500,310,True)
        assert card.props["dialTheme"]=="Iris ink" and card.props["format"]=="h:mm AP"
        assert card.props["dialPace"]=="Quarter speed" and card.appearance=="extra-rounded"
        assert bar.props["format"]=="HH:mm" and bar.props["dialTheme"]=="Material"
        assert window.inspector.findChild(QComboBox,"clock-format-presets").currentData()=="h:mm AP"
        window.undo_project()
        assert window.project.to_json()==snapshot
        window.redo_project()
        assert window.project.to_json()==changed
        assert not window.preview_wanted and window.applied_snapshot is None
    finally:
        window.saved_snapshot = window.project.to_json()
        window.close()


def test_native_clock_pivot_pixels_and_motion_across_aspect_ratios(tmp_path):
    project = Project(widgets=[])
    place_widget(project,"clock").appearance = "extra-rounded"
    output = generate(project,preview=True)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 1160; implicitHeight: 780
        Item {
            id: scene; anchors.fill: parent
            function find(item,name) {
                if(item.objectName===name)return item;
                for(const child of item.children || []){
                    const match=find(child,name);
                    if(match)return match;
                }
                return null;
            }
            Repeater {
                model: ["extra-rounded","frosted","editorial","cut-corner"]
                delegate: FaceComposition {
                    id: face
                    required property int index
                    required property string modelData
                    role: "clock"; appearance: modelData; referenceFontSize: 62
                    width: [510,240,319,400][index]; height: [240,510,319,150][index]
                    x: [0,525,790,0][index]; y: [0,0,0,350][index]
                    values: ({timestamp:new Date(2026,11,15,6,30,30).getTime(),time:"06:30"})
                    dataModel: WidgetClock {
                        visible: false; fontSize: 62; dialSeconds: "Tick"; dialDisplay:"Hybrid"
                        dialTheme: "Iris ink"; dialHands: "Lance"
                        dialMotion: ["Clockwise","Counterclockwise","Unfurl","Still"][face.index]
                    }
                    function capture(suffix){
                        const dial=scene.find(face,"radial-clock"),pivot=scene.find(face,"clock-pivot");
                        const point=pivot.mapToItem(face,pivot.width/2,pivot.height/2);
                        if(Math.abs(point.x-width/2)>.01 || Math.abs(point.y-height/2)>.01 ||
                            dial.width!==Math.min(width,height) || dial.height!==dial.width)
                            throw new Error("Off-center clock "+index);
                        if(index===0 && !(dial.turn>0 && dial.turn<50) || index===1 && dial.turn>=0 ||
                           index===2 && !(dial.unfold>0 && dial.turn===0) || index===3 && dial.turn!==0)
                            throw new Error("Wrong petal movement "+index);
                        const window=scene.find(face,"clock-window");
                        if(window.y<=dial.width*(.5+scene.find(face,"clock-second").length))
                            throw new Error("Hands overlap the date window");
                        dial.grabToImage(result=>result.saveToFile(PREFIX+index+suffix+".png"));
                    }
                    Timer { running:true; interval:1200; onTriggered:face.capture("a") }
                    Timer { running:true; interval:2100; onTriggered:face.capture("b") }
                }
            }
        }
    }
}
""".replace("PREFIX",json.dumps(str(tmp_path)+"/"))
    log = run_quickshell(tmp_path,output,timeout=5)
    assert "Error:" not in log and "Unable to assign" not in log,log
    for i,side in enumerate((240,240,319,150)):
        a,b = (QImage(str(tmp_path/f"{i}{suffix}.png")) for suffix in ("a","b"))
        assert a.width()==a.height()==side and b.size()==a.size()
        assert (a!=b)==(i!=3)
        # A change in the silhouette must not rotate hands, labels or the pivot.
        center = (side//4,side//4,side//2,side//2)
        assert a.copy(*center)==b.copy(*center)


def test_all_studio_looks_and_custom_formats_render(qt_application_lifetime):
    project = Project()
    card = place_widget(project,"clock")
    dialog = ClockStudio(project,card)
    dialog.show()
    try:
        images = []
        for look in LOOKS:
            dialog.choose_look(look)
            image = dialog.preview.grab().toImage()
            assert not image.isNull() and image not in images
            images.append(image)
            assert not dialog.draft.props==card.props
        dialog.controls["dialDisplay"].setCurrentText("Digital")
        dialog.format.setText("hh:mm:ss AP")
        assert dialog.draft.props["format"]=="hh:mm:ss AP" and card.props["format"]=="HH:mm"
    finally:
        dialog.close()
    assert not dialog.preview.timer.isActive()
