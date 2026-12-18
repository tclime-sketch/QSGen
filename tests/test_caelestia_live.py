import json
from types import SimpleNamespace

from qsgen.caelestia_live import adapters
from qsgen.desktop import place_widget
from qsgen.generator import generate, write_files
from qsgen.model import Project
from qsgen.preview import Preview


def test_geometry_update_never_regenerates_or_restarts_qml(tmp_path, monkeypatch):
    p = Project(shellMode="Caelestia",compositor="Hyprland")
    place_widget(p,"notes",180,160)
    place_widget(p,"dssClock",600,200)
    contents = generate(p,preview=True)
    token = adapters(contents,p)
    write_files(tmp_path,contents)
    preview = Preview()
    preview.directory = tmp_path
    preview.process = SimpleNamespace(poll=lambda: None)
    preview._mode = "Caelestia"
    preview._placement_token = token
    from qsgen.caelestia_live import structure
    preview._structure = (structure(p),False)
    before = (tmp_path/"Desktop.qml").read_bytes()

    def forbidden(*args, **kwargs):
        raise AssertionError("Moving a widget regenerated the full shell")

    monkeypatch.setattr("qsgen.preview.generate",forbidden)
    p.desktopWidgets[0].x = 240
    preview.start(p)
    assert (tmp_path/"Desktop.qml").read_bytes() == before
    packet = json.loads((tmp_path/"editor-placement.json").read_text())
    assert packet["cards"]["notes"]["x"] == 240
    assert preview.update_geometry(p,("dssClock",700,240,235,110))
    packet = json.loads((tmp_path/"editor-placement.json").read_text())
    assert packet["cards"]["dssClock"]["scale"] == .5
    assert packet["cards"]["dssClock"]["x"] == 700
    assert p.desktopWidgets[1].x == 600, "Transient drag changed saved project"
    assert "frame.px=g.x" in (tmp_path/"DarkShadowShell/Widgets.qml").read_text()


def test_geometry_packets_are_generation_scoped():
    p = Project(shellMode="Caelestia",compositor="Hyprland")
    place_widget(p,"notes")
    output = generate(p,preview=True)
    token = adapters(output,p)
    assert token in output["Desktop.qml"]
    assert json.loads(output["editor-placement.json"])["token"] == token
    assert "frame.layoutWidth=g.width" in output["Desktop.qml"]
