"""Color science, rendered distinctions and comparison workflow for 0.25."""
import json
import math
from importlib.resources import files

import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtQml import QJSEngine

from qsgen import hct
from qsgen.bar_design import BAR_AXES, item_ink, item_role
from qsgen.desktop import place_widget
from qsgen.faces import WIDGET_FACES
from qsgen.intrinsic_motion import MOTION_PATTERNS, animated_shape, shape_pose
from qsgen.material import contrast, linear, luminance, material_tokens, rgb
from qsgen.model import WIDGETS, Project
from qsgen.ui.desktop import DesktopCanvas
from qsgen.ui.style_gallery import StyleGallery, illustration, render


@pytest.mark.parametrize("seed,hue,chroma,tone",[
    ("#ff0000",27.408,113.358,53.233),
    ("#00ff00",142.140,108.410,87.737),
    ("#0000ff",282.788,87.231,32.303),
    ("#6750a4",298.981,47.856,40.083),
])
def test_cam16_reference_colors_and_inverse(seed,hue,chroma,tone):
    assert hct.hue(tuple(map(linear,rgb(seed))))==pytest.approx(hue,abs=.01)
    assert hct.color(hue,chroma,tone)==seed


def test_out_of_gamut_chroma_preserves_perceptual_tone():
    for angle in range(0,360,15):
        for tone in (0,4,10,20,40,80,90,96,98,100):
            y=luminance(hct.color(angle,200,tone))
            measured=116*y**(1/3)-16 if y>(6/29)**3 else y*903.2963
            assert abs(measured-tone)<.3


@pytest.mark.parametrize("scheme",hct.SCHEMES)
def test_dynamic_roles_across_all_widgets(scheme):
    project=Project(materialScheme=scheme,materialUsePalette=False,materialSeed="#6750a4")
    assert Project.from_json(project.to_json())==project
    assert set(BAR_AXES)==set(WIDGETS)
    light,dark=(material_tokens(project,dark=night) for night in (False,True))
    for key in ("primaryFixed","secondaryFixedDim","tertiaryFixed"):
        assert light[key]==dark[key]
    for roles in (light,dark):
        if scheme=="Monochrome":
            assert len(set(rgb(roles["primary"])))==1
        for treatment in ("Tonal","Connected","Filled"):
            project.barItemTreatment=treatment
            for key in WIDGETS:
                backing=item_role(project,key)
                if backing:
                    assert contrast(roles[backing],roles[item_ink(backing)])>=4.5
        for faces in WIDGET_FACES.values():
            for face in faces.values():
                layers=face["layers"]
                for node in layers:
                    if node["type"] not in ("text","slot","glyph"):
                        continue
                    x,y=node["x"]+node["w"]/2,node["y"]+node["h"]/2
                    backing=next((s["materialRole"] for s in reversed(layers)
                                  if s["type"] in ("form","squircle","capsule") and
                                  s["x"]<=x<=s["x"]+s["w"] and s["y"]<=y<=s["y"]+s["h"]),"surface")
                    ink=node.get("inkRole") or "onSurface"
                    assert contrast(roles[backing],roles[ink])>=4.5,(face["name"],backing,ink)


def test_pre_scheme_project_defaults_and_invalid_input():
    data=json.loads(Project().to_json())
    del data["materialScheme"]
    assert Project.from_json(json.dumps(data)).materialScheme=="Expressive"
    with pytest.raises(ValueError):
        Project.from_json(json.dumps(data|{"materialScheme":"unknown"}))


@pytest.mark.parametrize("role",WIDGET_FACES)
def test_real_silhouettes_are_distinct_even_with_motion_and_color_removed(qt_application_lifetime,role):
    project=Project(motion="Off")
    canvas=DesktopCanvas(project)
    masks={}
    threshold=bytes(int(i>30) for i in range(256))
    for key,face in WIDGET_FACES[role].items():
        card=illustration(project,role,key)
        image=QImage(220,146,QImage.Format_RGBA8888)
        image.fill(0)
        p=QPainter(image)
        render(canvas,card,p,QRectF(image.rect()))
        p.end()
        mask=int.from_bytes(bytes(image.constBits())[3::4].translate(threshold),"big")
        assert mask.bit_count()>40
        for other,previous in masks.items():
            assert (mask^previous).bit_count()>=20,(role,key,other)
        masks[key]=mask
        if role!="visualizer":
            assert any(animated_shape(n) or n.get("breathing") for n in face["layers"])
    assert len(masks)==52


def test_staggered_panel_glide_matches_the_export(qt_application_lifetime):
    js=QJSEngine()
    script=files("qsgen").joinpath("templates/WidgetMotion.js.j2").read_text()
    assert not js.evaluate(script.replace(".pragma library","")).isError()
    for rhythm in ("exchange","fold","flow","cascade"):
        node={"rhythm":rhythm,"delay":1.84}
        for pattern in MOTION_PATTERNS:
            for phase in (0,.92,3.8,math.tau):
                result=js.evaluate(f"JSON.stringify(shapePose({json.dumps(node)},{phase},.9,0,{json.dumps(pattern)}))")
                native=json.loads(result.toString())
                editor=shape_pose(node,phase,.9,0,pattern)
                for axis in ("glideX","glideY"):
                    assert native[axis]==pytest.approx(editor[axis])
                assert native["morph"]==pytest.approx(editor["morph"])
            for axis in ("glideX","glideY"):
                assert shape_pose(node,0,.9,pattern=pattern)[axis]==pytest.approx(editor[axis],abs=1e-10)
                assert shape_pose(node,2,0,pattern=pattern)[axis]==0


def test_compare_pin_and_cancel_preserve_project_and_stop_timers(qt_application_lifetime):
    project=Project()
    card=place_widget(project,"notes")
    card.props["initialText"]="Keep this text"
    card.locked=True
    original=project.to_json()
    gallery=StyleGallery(project,"notes","square")
    gallery.show()
    assert gallery.timer.isActive()
    gallery.items.setCurrentRow(4)
    gallery.pin()
    gallery.items.setCurrentRow(8)
    assert gallery.reference.card.appearance=="pill"
    assert gallery.candidate.card.appearance=="outline"
    assert gallery.candidate.card.props["initialText"]=="Keep this text"
    gallery.collection.setCurrentIndex(1)
    assert gallery.appearance=="tide-breakwater"
    assert sum(not gallery.items.item(i).isHidden() for i in range(gallery.items.count()))==20
    assert gallery.reference.card.appearance=="pill"
    gallery.family.setCurrentIndex(gallery.family.findData("visualizer"))
    assert gallery.appearance=="tide-breakwater"
    assert not gallery.timer.isActive()
    gallery.family.setCurrentIndex(gallery.family.findData("battery"))
    assert gallery.timer.isActive()
    gallery.reject()
    assert not gallery.timer.isActive()
    assert project.to_json()==original
