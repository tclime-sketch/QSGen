import hashlib
import json

import pytest

from qsgen.caelestia import COMMIT, SOURCE, configuration_files, provenance, verify_upstream
from qsgen.model import Project
from qsgen.settings import merge_settings


def test_actual_release_source_is_pinned_and_unchanged():
    assert provenance()["commit"] == COMMIT
    assert verify_upstream() == 491
    assert "GNU GENERAL PUBLIC LICENSE" in SOURCE.joinpath("LICENSE").read_text()
    for name in (
        "modules/bar/Bar.qml", "modules/bar/components/Tray.qml",
        "modules/notifications/Wrapper.qml", "modules/launcher/Wrapper.qml",
        "modules/nexus/Nexus.qml", "services/Notifs.qml",
        "plugin/src/Caelestia/Config/rootnodes.cpp",
    ):
        data = SOURCE.joinpath(name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == provenance()["files"][name]["sha256"]


def test_mode_and_native_configuration_roundtrip_without_losing_qsgen_layout():
    p = Project(shellMode="Caelestia", caelestiaConfig={"dashboard": {"enabled": False}})
    restored = Project.from_json(p.to_json())
    assert restored == p
    restored.shellMode = "QSGen"
    assert restored.widgets == p.widgets
    assert Project.from_json(restored.to_json()).caelestiaConfig == p.caelestiaConfig
    old = json.loads(p.to_json())
    for key in ("shellMode", "caelestiaConfig", "caelestiaTokens", "caelestiaState"):
        del old[key]
    assert Project.from_json(json.dumps(old)).shellMode == "QSGen"


@pytest.mark.parametrize("changes", [
    {"shellMode": "Fake Caelestia"},
    {"caelestiaConfig": {"unknown": {}}},
    {"caelestiaConfig": {"enabled": "yes"}},
    {"caelestiaConfig": {"dashboard": []}},
    {"caelestiaConfig": {"bar": {"persistent": False}}},
    {"caelestiaTokens": {"sizes": {"bar": {"innerWidth": 80}}}},
    {"caelestiaTokens": {"sizes": 5}},
    {"caelestiaTokens": {"appearance": {"rounding": float("nan")}}},
])
def test_invalid_or_locked_native_configuration_is_rejected(changes):
    with pytest.raises(ValueError):
        Project(**changes).validate()


def test_config_export_never_targets_live_home():
    p = Project(shellMode="Caelestia", caelestiaConfig={"services": {"clockFormat": "TwelveHour"}})
    result = configuration_files(p)
    assert set(result) == {
        "caelestia-config/caelestia/shell.json",
        "caelestia-config/caelestia/shell-tokens.json",
        "caelestia-config/caelestia/cli.json",
    }
    assert json.loads(result["caelestia-config/caelestia/shell.json"]) == p.caelestiaConfig
    assert not any(json.loads(result["caelestia-config/caelestia/cli.json"])["theme"].values())


@pytest.mark.parametrize("patch", [
    {"height": 80}, {"position": "bottom"}, {"bar.clock.enabled": False},
    {"bar.clock.prop.format": "HH:mm:ss"}, {"pulseBar": True}, {"barOrder": []},
])
def test_all_bar_edit_routes_rejected_atomically(patch):
    project = Project(shellMode="Caelestia")
    before = project.to_json()
    with pytest.raises(ValueError, match="owned by Caelestia"):
        merge_settings(project, project, patch)
    assert project.to_json() == before


def test_full_upstream_shell_is_composed_once_with_desktop_widgets():
    from qsgen.desktop import place_widget
    from qsgen.generator import generate
    project = Project(shellMode="Caelestia", compositor="Hyprland")
    place_widget(project, "notes")
    output = generate(project)
    entry = output["shell.qml"]
    assert entry.count("ShellRoot {") == 1
    for component in ("GSFLoader", "ServiceLoader", "Background", "Drawers", "AreaPicker",
                      "Lock", "Shortcuts", "BatteryMonitor", "IdleMonitors", "Desktop"):
        assert component+" {" in entry
    assert "    Bar {}" not in entry
    for name in provenance()["files"]:
        assert output["CaelestiaUpstream/"+name] == SOURCE.joinpath(name).read_bytes()
    assert "WlrLayer.Bottom" in output["DesktopFrame.qml"]
    assert "AltModifier" in output["DesktopFrame.qml"]
    assert "nState.currentPageIdx === 6" in output["modules/nexus/common/StackPage.qml"]
    assert "enabled: false" in output["modules/nexus/pages/PanelsPage.qml"]


def test_project_draft_state_and_config_rebase_and_conflict():
    import copy
    original = Project(shellMode="Caelestia")
    patch = {"caelestiaConfig": {"dashboard": {"enabled": False}},
             "caelestiaState": {"wallpaper/path.txt": "/pictures/wall.jpg"}}
    kept = merge_settings(original, original, patch)
    assert original.caelestiaConfig == {} and original.caelestiaState == {}
    assert kept.caelestiaConfig["dashboard"]["enabled"] is False
    assert Project.from_json(kept.to_json()) == kept
    current = copy.deepcopy(kept)
    current.caelestiaConfig = {"dashboard": {"enabled": True}}
    with pytest.raises(ValueError, match="also edited"):
        merge_settings(current, original, patch)


def test_caelestia_apply_is_atomic_and_never_spawns_processes(tmp_path, monkeypatch):
    import subprocess

    import qsgen.caelestia_runtime as runtime
    from qsgen.services import apply

    def forbidden(*args, **kwargs):
        raise AssertionError("Caelestia Apply must never run a process")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(runtime, "preflight", lambda p: None)
    project = Project(shellMode="Caelestia", compositor="Hyprland")
    target, backup = apply(project, tmp_path)
    assert backup is None
    (target/"user-file").write_text("preserve")
    project.caelestiaConfig = {"dashboard": {"showOnHover": False}}
    _, backup = apply(project, tmp_path)
    assert (backup/"user-file").read_text() == "preserve"
    assert (target/"qsgen-start.sh").is_file()
    assert json.loads((target/"caelestia-config/caelestia/shell.json").read_text()) == project.caelestiaConfig


def test_nexus_preview_entry_point_routes_back_to_existing_editor():
    from qsgen.generator import generate
    output = generate(Project(shellMode="Caelestia"), preview=True)
    script = output["qsgen-open-settings.sh"]
    assert "open-settings.json" in script and 'exec "${QSGEN_EXECUTABLE' not in script


def test_pulse_studio_also_locks_its_bar_switch(qt_application_lifetime):
    from qsgen.ui.pulse_studio import PulseStudio
    project = Project(shellMode="Caelestia")
    studio = PulseStudio(project)
    try:
        assert not studio.controls["pulseBar"].isEnabled()
        studio.preset("Club")
        studio.change("pulseBar", True)
        studio.commit(project)
        assert not project.pulseBar and project.pulseDesktop
    finally:
        studio.close()


def test_original_desktop_editor_drag_and_copies_in_caelestia_mode(
    qt_application_lifetime, monkeypatch, tmp_path,
):
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtTest import QTest

    from qsgen.desktop import place_widget
    from qsgen.shadow import natural_size
    from qsgen.ui.window import MainWindow

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path/"config"))
    window = MainWindow()
    try:
        window.project.shellMode = "Caelestia"
        window.project.compositor = "Hyprland"
        for slot, variant in enumerate(("stacked", "analog", "expressive"), 1):
            card = place_widget(window.project, "dssClock", 80+(slot-1)*560, 100, instance=slot)
            card.props["variant"] = variant
            card.width, card.height = natural_size(card)
        before = [(c.x,c.y,c.width,c.height) for c in window.project.desktopWidgets]
        bar = json.loads(window.project.to_json())["widgets"]
        window.refresh()
        window.show()
        window.workspace.setCurrentIndex(1)
        QTest.qWait(120)
        canvas = window.desktop_canvas
        canvas.snap = False
        rect = next(rect for rect,key in canvas.regions if key == "dssClock_2")
        start = rect.center()
        delta = QPointF(canvas.scale*64, canvas.scale*48)
        QTest.mousePress(canvas, Qt.LeftButton, pos=start.toPoint())
        QTest.mouseMove(canvas, (start+delta).toPoint())
        QTest.mouseRelease(canvas, Qt.LeftButton, pos=(start+delta).toPoint())
        first, moved, third = window.project.desktopWidgets
        assert moved.x > before[1][0] and moved.y > before[1][1]
        assert (moved.width,moved.height) == before[1][2:]
        assert (first.x,first.y,first.width,first.height) == before[0]
        assert (third.x,third.y,third.width,third.height) == before[2]
        assert [c.props["variant"] for c in (first,moved,third)] == ["stacked","analog","expressive"]
        assert json.loads(window.project.to_json())["widgets"] == bar
        assert Project.from_json(window.project.to_json()) == window.project
    finally:
        window.saved_snapshot = window.project.to_json()
        window.close()
