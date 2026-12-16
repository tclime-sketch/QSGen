import copy
import json

import pytest
from test_quickshell_runtime import run_quickshell

from qsgen.faces import WIDGET_FACES
from qsgen.generator import generate
from qsgen.material import contrast, expressive_faces, material_tokens
from qsgen.model import Project


@pytest.mark.parametrize("seed", ["#a9b5ff","#ff0000","#00ff00","#0000ff","#ffffff","#000000","#f4b400"])
@pytest.mark.parametrize("tone", ["Light","Dark"])
def test_tonal_roles_have_accessible_pairs(seed,tone):
    project=Project(materialSeed=seed,materialTone=tone,materialUsePalette=False)
    tokens=material_tokens(project)
    for surface,content in [
        ("primary","onPrimary"),("primaryContainer","onPrimaryContainer"),
        ("secondaryContainer","onSecondaryContainer"),("tertiaryContainer","onTertiaryContainer"),
        ("surfaceContainer","onSurface"),("surfaceContainerHigh","onSurface"),
        ("surfaceContainerHighest","onSurfaceVariant"),("inverseSurface","inverseOnSurface"),
        ("error","onError"),
    ]:
        assert contrast(tokens[surface],tokens[content])>=4.5
    assert tokens["dark"]==(tone=="Dark")


def test_material_settings_roundtrip_palette_link_and_legacy_load():
    project=Project(materialTone="Light",materialSeed="#99ccaa",materialUsePalette=False,materialMotion=87,materialRoundness=40)
    assert Project.from_json(project.to_json()).to_json()==project.to_json()
    before=material_tokens(project)
    project.colors["accent"]="#e93857"
    assert material_tokens(project)==before
    project.materialUsePalette=True
    assert material_tokens(project)!=before
    old=json.loads(project.to_json())
    for key in ("desktopDesignLanguage","materialTone","materialSeed","materialUsePalette","materialRoundness","materialMotion"):
        old.pop(key)
    restored=Project.from_json(json.dumps(old))
    assert restored.desktopDesignLanguage=="Material 3 Expressive"


@pytest.mark.parametrize("field,value", [
    ("materialSeed","red"),("materialSeed","#aabbccdd"),("materialSeed",'"; Qt.quit(); "'),
    ("materialTone","Sepia"),("desktopDesignLanguage","Pixel clone"),
    ("materialRoundness",15),("materialRoundness",49),("materialRoundness",True),
    ("materialMotion",-1),("materialMotion",101),("materialUsePalette",1),
])
def test_material_settings_reject_invalid_values(field,value):
    project=Project()
    setattr(project,field,value)
    with pytest.raises(ValueError):
        project.validate()


def test_material_finishing_preserves_original_catalog_and_structural_variety():
    original=copy.deepcopy(WIDGET_FACES)
    finished=expressive_faces(WIDGET_FACES)
    assert original==WIDGET_FACES
    for role,faces in finished.items():
        assert faces.keys()==original[role].keys()
        signatures=set()
        for appearance,face in faces.items():
            assert face["name"]==original[role][appearance]["name"]
            if role=="visualizer":
                assert face["wave"]==original[role][appearance]["wave"]
                continue
            signatures.add(json.dumps([
                {key:value for key,value in node.items() if key not in ("value","color","font","weight","size","label","materialRole")}
                for node in face["layers"]
            ],sort_keys=True))
            assert all(node["w"]>0 and node["h"]>0 for node in face["layers"])
        if role!="visualizer":
            assert len(signatures)==len(faces)
    output=generate(Project(desktopDesignLanguage="Original"))
    assert '"squircle"' in output["Theme.qml"]
    assert "readonly property bool expressive: true" in output["Theme.qml"]


@pytest.mark.parametrize("motion,strength,enabled", [("Calm",60,True),("Off",60,False),("Lively",0,False)])
def test_actual_expressive_animation_and_reduced_motion(tmp_path,motion,strength,enabled):
    output=generate(Project(widgets=[],motion=motion,materialMotion=strength,motionDuration=400),preview=True)
    output["shell.qml"]="""
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 700; implicitHeight: 360
        FaceComposition {
            id: face; width: 360; height: 240; role: "clock"; appearance: "extra-rounded"
            values: ({hour:"12",minute:"48",time:"12:48",weekday:"Sunday",date:"13 December",timestamp:1797166080000})
        }
        FaceDrawing {
            id: gauge; x: 380; width: 240; height: 240; expressive: true
            definition: ({type:"gauge",kind:"arc",value:"load"})
            property real load: .1
            values: ({load:load})
        }
        ExpressiveButton {
            id: button; y: 270; text: "Try me"
        }
        Timer {
            interval: 100; running: true
            onTriggered: {
                if(Theme.expressiveMotion!==ENABLED)throw new Error("Motion preference ignored");
                if(ENABLED && !(face.reveal>0 && face.reveal<1))throw new Error("No entry animation");
                if(!ENABLED && face.reveal!==1)throw new Error("Reduced motion hid face");
                gauge.load=.9;
                button.down=true;
            }
        }
        Timer {
            interval: 180; running: true
            onTriggered: {
                if(ENABLED && !(gauge.fraction>.1 && gauge.fraction<.9))throw new Error("Gauge jumped instead of animating");
                if(!ENABLED && Math.abs(gauge.fraction-.9)>.001)throw new Error("Reduced motion gauge did not snap");
                if(ENABLED && !(button.scale>.94 && button.scale<1))throw new Error("Control did not spring");
            }
        }
        Timer {
            interval: 1800; running: true
            onTriggered: {
                if(Math.abs(face.reveal-1)>.001 || Math.abs(gauge.fraction-.9)>.001)throw new Error("Animation never settled");
                console.log("EXPRESSIVE_MOTION_OK");
            }
        }
    }
}
""".replace("ENABLED",str(enabled).lower())
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log, log
    assert "EXPRESSIVE_MOTION_OK" in log, log


def test_editor_expressive_controls_are_saved_and_undoable(qt_application_lifetime):
    from PySide6.QtWidgets import QComboBox, QSpinBox

    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        tone=window.findChild(QComboBox,"general-materialTone")
        tone.setCurrentText("Light")
        assert window.project.materialTone=="Light"
        roundness=window.findChild(QSpinBox,"general-materialRoundness")
        roundness.setValue(40)
        assert window.project.materialRoundness==40
        window.undo_project()
        assert window.project.materialRoundness==32
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()


def test_new_editor_widgets_use_material_faces_without_rewriting_existing_global(qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        window.place_desktop("clock")
        card=window.project.desktopWidgets[0]
        assert card.appearance=="square"
        card.appearance="global"
        card.enabled=False
        window.place_desktop("clock")
        assert card.appearance=="global" and card.enabled
        window.project.desktopDesignLanguage="Original"
        window.place_desktop("notes")
        assert window.project.desktopWidgets[1].appearance=="global"
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()
