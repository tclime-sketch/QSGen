import json
import shutil
import subprocess
from pathlib import Path

import pytest

from qsgen.generator import generate, qml_literal, write_files
from qsgen.model import COMPOSITORS, PRESET, WIDGETS, Project, Widget, import_palette
from qsgen.themes import BAR_STYLES, THEMES, use_theme


def all_widgets(compositor="generic Wayland"):
    return Project(compositor=compositor, widgets=[Widget(k, v["zone"]) for k, v in WIDGETS.items()])


def test_round_trip():
    project = all_widgets()
    assert Project.from_json(project.to_json()).to_json() == project.to_json()


def test_version_one_projects_migrate_without_changing_original_bar_geometry():
    data = json.loads(Project().to_json())
    data["version"] = 1
    for key in ("theme", "barStyle", "margin", "borderWidth", "widgetPadding"):
        data.pop(key)
    project = Project.from_json(json.dumps(data))
    assert project.barStyle == "flat"
    assert project.margin == 0
    assert project.borderWidth == 0
    assert json.loads(project.to_json())["version"] == 3


@pytest.mark.parametrize("theme_id", THEMES)
def test_theme_generates_shapes_and_round_trips(theme_id):
    project = all_widgets()
    use_theme(project, theme_id)
    output = generate(project)
    assert f'barStyle: "{project.barStyle}"' in output["Theme.qml"]
    assert f"borderWidth: {project.borderWidth}" in output["Theme.qml"]
    assert "stroke: Theme.borderWidth" in output["Bar.qml"]
    assert Project.from_json(project.to_json()).to_json() == project.to_json()


@pytest.mark.parametrize("style", BAR_STYLES)
def test_bar_shape_templates(style):
    project = all_widgets()
    project.barStyle = style
    bar = generate(project)["Bar.qml"]
    assert "id: clockItem" in bar  # Every Material bar shape now has stateful item containers.
    assert 'objectName: "bar-container-clock"' in bar


def test_preview_storage_is_isolated_and_session_actions_are_guarded():
    project = all_widgets()
    preview = generate(project, preview=True)
    assert "previewMode: true" in preview["Theme.qml"]
    assert "previewMode: false" in generate(project)["Theme.qml"]
    assert 'if (Theme.previewMode) return;' in preview["WidgetSession.qml"]
    assert "Theme.dataDirectory" in preview["WidgetStore.qml"]


def test_old_desktop_projects_gain_style_defaults_without_replacement():
    data = json.loads(Project().to_json())
    for key in ("desktopStyle", "desktopRadius", "desktopOpacity"):
        data.pop(key)
    restored = Project.from_json(json.dumps(data))
    assert restored.desktopStyle == "Soft"
    assert restored.desktopRadius == 24
    assert restored.desktopOpacity == 96


@pytest.mark.parametrize("name", ["../shell", ".", "", "a/b", "a;rm", "-bad", "a" * 65])
def test_reject_unsafe_names(name):
    with pytest.raises(ValueError):
        generate(Project(name=name))


@pytest.mark.parametrize("props", [{"fontSize": 100}, {"width": True}, {"color": "red; evil()"}, {"unknown": "value"}, {"arguments": "not an array"}])
def test_reject_bad_props(props):
    with pytest.raises(ValueError):
        Widget("launcher", "left", props=props)


def test_duplicate_rejected():
    with pytest.raises(ValueError):
        generate(Project(widgets=[Widget("clock", "left"), Widget("clock", "right")]))


@pytest.mark.parametrize("data", [
    [], {"version": 1, "colors": []}, {"version": 1, "widgets": "clock"},
    {"version": 1, "widgets": [{"id": [], "zone": "left"}]},
    {"version": 1, "widgets": [{"id": "clock", "zone": "left", "props": []}]},
    {"version": 1, "extraField": 123},
])
def test_malformed_project_is_rejected(data):
    with pytest.raises(ValueError):
        Project.from_json(json.dumps(data))


def test_literals_cannot_inject_code():
    value = '"; Component.onCompleted: evil(); //\n\u2028\\'
    assert json.loads(qml_literal(value)) == value
    project = Project(widgets=[Widget("launcher", "left", props={"label": value})])
    assert f"label: {qml_literal(value)}" in generate(project)["Bar.qml"]


@pytest.mark.parametrize("compositor", COMPOSITORS)
def test_every_template_is_modular(compositor):
    output = generate(all_widgets(compositor))
    for schema in WIDGETS.values():
        name = schema["component"]
        assert name + ".qml" in output
        assert f"{name} 1.0 {name}.qml" in output["qmldir"]
    assert "singleton Theme 1.0 Theme.qml" in output["qmldir"]
    assert "background:" in output["Theme.qml"]
    workspace = output["WidgetWorkspaces.qml"]
    assert ("import Quickshell.Hyprland" in workspace) == (compositor == "Hyprland")
    assert ('"niri"' in workspace) == (compositor == "Niri")


def test_disabled_and_order():
    project = Project(widgets=[
        Widget("clock", "right"), Widget("battery", "right"),
        Widget("launcher", "left", enabled=False),
    ])
    output = generate(project)
    assert "WidgetLauncher.qml" not in output
    assert output["Bar.qml"].index("WidgetClock {") < output["Bar.qml"].index("WidgetBattery {")


@pytest.mark.parametrize("palette,accent", [
    ({"special": {"background": "#111111", "foreground": "#eeeeee"}, "colors": {"color4": "#123456", "color8": "#888888"}}, "#123456"),
    ({"colors": {"dark": {"primary": {"default": "#abcdef"}, "background": {"default": "#111111"}, "on_surface": {"default": "#ffffff"}}}}, "#abcdef"),
    (PRESET, PRESET["accent"]),
])
def test_palette(tmp_path, palette, accent):
    path = tmp_path / "palette.json"
    path.write_text(json.dumps(palette))
    assert import_palette(path)["accent"] == accent


def test_qt6_qml_syntax(tmp_path):
    # Qt 6 tooling also reports Quickshell's native types as uncreatable on some
    # versions; those are not syntax errors. Actual engine loading is tested separately.
    tool = next((p for p in ("/usr/lib/qt6/bin/qmllint", shutil.which("qmllint6")) if p and Path(p).is_file()), None)
    if not tool:
        pytest.skip("Qt 6 qmllint not installed")
    for compositor in COMPOSITORS:
        folder = tmp_path / compositor
        write_files(folder, generate(all_widgets(compositor)))
        result = subprocess.run([tool, *map(str, folder.glob("*.qml"))], capture_output=True, text=True)
        assert "Unknown option" not in result.stderr
        assert "Syntax error" not in result.stderr
        assert "Expected token" not in result.stderr
