import hashlib
from importlib.resources import files

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QComboBox
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate, write_files
from qsgen.model import Project
from qsgen.ui.material_components import Spring


def image_hash(widget):
    image=widget.grab().toImage()
    return hashlib.sha256(bytes(image.constBits())).hexdigest()


def test_offline_variable_font_and_license_are_in_every_export(tmp_path):
    output=generate(Project())
    assert output["RobotoFlex.ttf"]==files("qsgen").joinpath("assets/RobotoFlex.ttf").read_bytes()
    assert "SIL OPEN FONT LICENSE" in output["RobotoFlex-OFL.txt"]
    write_files(tmp_path,output)
    assert (tmp_path/"RobotoFlex.ttf").stat().st_size>100_000
    assert 'source: Qt.resolvedUrl("RobotoFlex.ttf")' in output["Theme.qml"]


def test_every_catalog_choice_is_authored_for_material_not_an_old_material_world():
    assert sum(len(faces) for faces in WIDGET_FACES.values())==676
    for role,faces in WIDGET_FACES.items():
        for face in faces.values():
            assert face["world"]=="Material 3 Expressive"
            assert face["font"]=="Roboto Flex"
            assert all(node["type"] not in ("barcode","brackets","ruled","paper","book","ticket") for node in face["layers"])
            if role!="visualizer":
                # Unboxed lyric compositions use tonal typography, not a mandatory card.
                assert any(node.get("materialRole") or node.get("inkRole") for node in face["layers"])


def test_editor_uses_material_components_and_does_not_offer_original(qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        design=window.findChild(QComboBox,"general-desktopDesignLanguage")
        assert design.count()==1 and design.currentText()=="Material 3 Expressive"
        assert window.findChild(QComboBox,"font-picker").currentText()=="Roboto Flex"
        assert "Roboto Flex" in window.styleSheet()
        assert window._materialRoles["surface"] in window.styleSheet()
        before=window._materialRoles.copy()
        window.set_theme_color("accent","#ff4400")
        assert before!=window._materialRoles
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()


def test_real_editor_canvas_has_visible_frames_and_reduced_motion_is_stable(qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        window.resize(1440,900)
        window.show()
        window.workspace.setCurrentIndex(1)
        window.place_desktop("clock")
        window.place_desktop("notes")
        QTest.qWait(900)
        snapshot=window.project.to_json()
        window.desktop_canvas.replay_motion()
        QTest.qWait(70)
        first=image_hash(window.desktop_canvas)
        QTest.qWait(180)
        second=image_hash(window.desktop_canvas)
        assert first!=second
        assert window.project.to_json()==snapshot
        window.set_project("motion","Off")
        QTest.qWait(300)
        assert not window.desktop_canvas.motion_timer.isActive()
        first=image_hash(window.desktop_canvas)
        QTest.qWait(300)
        assert first==image_hash(window.desktop_canvas)
        window.workspace.setCurrentIndex(0)
        assert not window.desktop_canvas.motion_timer.isActive()
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()


def test_editor_spring_retargets_without_resetting_velocity(qt_application_lifetime):
    spring=Spring(qt_application_lifetime)
    spring.to(1)
    QTest.qWait(65)
    assert 0<spring.value<1 and spring.velocity>0
    velocity=spring.velocity
    value=spring.value
    spring.to(.2)
    assert spring.value==value and spring.velocity==velocity
    spring.to(0,False)
    assert spring.value==0 and not spring.timer.isActive()


def test_gallery_motion_stops_when_hidden_or_reduced(qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        window.show()
        window.workspace.setCurrentIndex(1)
        window.desktop_library.tree.setCurrentItem(window.desktop_library.styles["clock","extra-rounded"])
        QTest.qWait(120)
        assert window.desktop_library.preview_timer.isActive()
        window.set_project("materialMotion",0)
        assert not window.desktop_library.preview_timer.isActive()
        window.set_project("materialMotion",60)
        assert window.desktop_library.preview_timer.isActive()
        window.workspace.setCurrentIndex(0)
        assert not window.desktop_library.preview_timer.isActive()
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()


def test_native_material_clock_has_real_seconds_and_shape_morph_frames(tmp_path):
    project=Project(widgets=[],motion="Lively")
    place_widget(project,"clock").appearance="extra-rounded"
    output=generate(project,preview=True)
    output["FaceComposition.qml"]=output["FaceComposition.qml"].replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1).replace("    id: face","""
    id: face
    TestEvent { id: pointer }
    function hoverNow() { return pointer.mouseMove(face,face.width/2,face.height/2,10,Qt.NoButton,Qt.NoModifier); }
""",1)
    output=floating_desktop(output,"""
    function findFace(item) {
        if(item.role==="clock" && item.hoverNow)return item;
        for(const child of item.children || []){const found=findFace(child);if(found)return found;}
        return null;
    }
    property real priorSecond: -1
    Timer {
        interval: 1000; running: true
        onTriggered: {
            const face=findFace(content.item);
            if(!face || face.values.second===undefined)throw new Error("Missing actual seconds data");
            priorSecond=face.values.second;
            if(!face.hoverNow())throw new Error("Cannot hover actual widget");
        }
    }
    Timer {
        interval: 1080; running: true
        onTriggered: {
            const face=findFace(content.item);
            if(!(face.hoverProgress>0 && face.hoverProgress<1.1))throw new Error("No intermediate widget morph frame");
        }
    }
    Timer {
        interval: 2400; running: true
        onTriggered: {
            const face=findFace(content.item);
            if(face.values.second===priorSecond)throw new Error("Clock's seconds animation is not data driven");
            console.log("NATIVE_WIDGET_MOTION_OK");
        }
    }
""")
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log, log
    assert "NATIVE_WIDGET_MOTION_OK" in log, log


def test_header_dark_mode_is_a_real_saved_theme_without_discarding_content(qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        window.show()
        window.place_desktop("notes")
        window.project.desktopWidgets[0].props["initialText"]="Keep my words"
        geometry=[(c.x,c.y,c.width,c.height) for c in window.project.desktopWidgets]
        QTest.mouseClick(window.dark_mode,Qt.LeftButton)
        assert window.project.materialTone=="Dark" and window._materialRoles["dark"]
        assert window.dark_mode.isChecked()
        assert window.project.desktopWidgets[0].props["initialText"]=="Keep my words"
        assert geometry==[(c.x,c.y,c.width,c.height) for c in window.project.desktopWidgets]
        assert Project.from_json(window.project.to_json()).materialTone=="Dark"
        assert window.findChild(QComboBox,"general-materialTone").currentText()=="Dark"
        assert not window.preview_wanted and window.applied_snapshot is None
        QTest.mouseClick(window.dark_mode,Qt.LeftButton)
        assert window.project.materialTone=="Light" and not window._materialRoles["dark"]
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()
