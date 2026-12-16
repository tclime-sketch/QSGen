import math

from qsgen.faces import WIDGET_FACES
from qsgen.material_faces import LYRIC_MODES, hero_area
from qsgen.material_shapes import outline


def test_shape_outlines_are_smooth_bounded_and_interpolatable():
    shapes=("pebble","diamond","pillow","oval","arch","shield","slant","leaf","gem",
            "bloom","clover","scallop","flower","cloud","sun")
    signatures=set()
    for name in shapes:
        path=outline(name)
        target=outline(name,True)
        assert len(path)==len(target)==65
        assert path[0][0]=="M" and all(c[0]=="C" for c in path[1:])
        signatures.add(str(path))
        for segment in path+target:
            assert all(math.isfinite(v) and -.025<=v<=1.025 for v in segment[1:])
    assert len(signatures)==len(shapes)


def test_status_readouts_are_centered_within_their_primary_container():
    for role,token in (("clock","$time"),("weather","$temperature"),("usercard","$name"),
                       ("battery","$value"),("storage","$value"),("focus","$timer"),("resources","$cpu")):
        for index,face in enumerate(WIDGET_FACES[role].values()):
            nodes=[n for n in face["layers"] if n.get("value")==token and n["type"]=="text"]
            if not nodes:
                continue
            x,y,w,h=hero_area(index,role)
            for node in nodes:
                if face["name"].startswith("Type atelier "):
                    assert node["align"]=="left"
                    assert not any(n["type"] in ("form","squircle") for n in face["layers"])
                    continue
                assert node["align"]=="center"
                groups=[n for n in face["layers"] if n.get("group")==node.get("group") and node.get("group") and n["type"] in ("form","squircle")]
                expected=groups[0]["x"]+groups[0]["w"]/2 if groups else .5 if role in ("battery","storage","focus","resources") and node["x"]==.25 else .5 if node.get("group") else x+w/2
                assert abs(node["x"]+node["w"]/2-expected)<.001


def test_lyrics_are_independently_named_presentations():
    faces=WIDGET_FACES["lyrics"]
    assert len(set(LYRIC_MODES))==52
    assert {n["mode"] for face in faces.values() for n in face["layers"] if n.get("kind")=="lyrics"}==set(LYRIC_MODES)
    assert {"Transcript","Karaoke","Album & verse","Subtitle","Quotation"}<={face["name"] for face in faces.values()}
    for face in faces.values():
        assert not any(n.get("value")=="A little room for ideas" for n in face["layers"])


def test_starter_composition_is_centered_and_never_moves_existing_cards(qt_application_lifetime):
    from qsgen.ui.window import MainWindow

    window=MainWindow()
    try:
        window.add_starter_desktop()
        cards=window.project.desktopWidgets
        left=min(c.x for c in cards)
        right=max(c.x+c.width for c in cards)
        assert abs((left+right)/2-window.project.desktopWidth/2)<=1
        original=[(c.x,c.y,c.width,c.height) for c in cards]
        window.add_starter_desktop()
        assert original==[(c.x,c.y,c.width,c.height) for c in cards]
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()
