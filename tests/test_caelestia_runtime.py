"""Use actual private native plugins offscreen, with no host buses/compositor."""
import json
import os
import shutil
import signal
import subprocess

import pytest

from qsgen.caelestia_runtime import environment, runtime_root
from qsgen.generator import write_files
from qsgen.model import Project
from qsgen.settings import project_settings


def run_native_settings(directory, project, script):
    root = runtime_root()
    if root is None:
        pytest.skip("Private Caelestia native modules are not built")
    output = project_settings(project)
    # Offscreen has no layer-shell backend. Swap only the two inactive dummy
    # service surfaces; Nexus pages, controls and native storage are real.
    for name in ("services/NotifData.qml", "services/IdleInhibitor.qml"):
        output[name] = output[name].replace("PanelWindow {", "FloatingWindow {")
    output["shell.qml"] = output["shell.qml"].replace("import Quickshell\n", "import Quickshell\nimport Caelestia.Config\n", 1)
    output["shell.qml"] = output["shell.qml"].replace("    color: \"transparent\"", script+"\n    color: \"transparent\"", 1)
    write_files(directory, output)
    runtime = directory/"runtime"
    runtime.mkdir(mode=0o700, exist_ok=True)
    env = environment(directory, settings=True) | {
        "QT_QPA_PLATFORM": "offscreen", "QSG_RHI_BACKEND": "software",
        "XDG_RUNTIME_DIR": str(runtime), "XDG_CONFIG_HOME": str(directory/"config"),
        "XDG_CACHE_HOME": str(directory/"cache"), "XDG_DATA_HOME": str(directory/"data"),
        "XDG_STATE_HOME": str(directory/"state"), "HOME": str(directory/"home"),
        "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
        "DBUS_SYSTEM_BUS_ADDRESS": "unix:path=/nonexistent",
    }
    for key in ("WAYLAND_DISPLAY", "DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE"):
        env.pop(key, None)
    exe = str(root/"bin/qs") if (root/"bin/qs").is_file() else shutil.which("qs")
    process = subprocess.Popen([exe, "-n", "-p", str(directory)], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, start_new_session=True)
    try:
        text, _ = process.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        text, _ = process.communicate()
        pytest.fail("Native Settings timed out:\n"+text)
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    (directory/"native-settings.log").write_text(text)
    for error in ("Failed to load configuration", "TypeError:", "ReferenceError:", "Cannot assign"):
        assert error not in text, text
    return text


def test_real_nexus_pages_and_native_project_draft(tmp_path):
    text = run_native_settings(tmp_path, Project(shellMode="Caelestia", compositor="Hyprland"), """
    Timer {
        interval: 400; running: true
        onTriggered: { win.page=13; GlobalConfig.dashboard.enabled=false }
    }
    Timer {
        interval: 2200; running: true
        onTriggered: {
            if (!win.changes.caelestiaConfig || win.changes.caelestiaConfig.dashboard.enabled !== false)
                throw new Error("Native Nexus draft was not captured");
            console.log("NATIVE_NEXUS_PROJECT_DRAFT_OK");
            Qt.quit();
        }
    }
""")
    assert "NATIVE_NEXUS_PROJECT_DRAFT_OK" in text, text
    assert json.loads((tmp_path/"caelestia-config/caelestia/shell.json").read_text())["dashboard"]["enabled"] is False
    assert not (tmp_path/"config/caelestia").exists()


def test_original_page_navigation_and_taskbar_guards(tmp_path):
    log = run_native_settings(tmp_path, Project(shellMode="Caelestia", compositor="Hyprland"), """
    Timer {
        interval: 600; running: true
        onTriggered: {
            const host = win.findField(win.contentItem,"caelestia-nexus-host");
            if (!host) throw new Error("Missing actual Nexus host");
            host.stateModel.currentPageIdx=6;
        }
    }
    Timer {
        interval: 1200; running: true
        onTriggered: {
            const host = win.findField(win.contentItem,"caelestia-nexus-host");
            for (const idx of [2,6,7,8,9,10]) host.stateModel.openSubPage(idx);
            if (host.stateModel.subPageIdxStack.length)
                throw new Error("Nexus taskbar navigation was not blocked");
            host.stateModel.openSubPage(1);
        }
    }
    Timer {
        interval: 1900; running: true
        onTriggered: {
            const host = win.findField(win.contentItem,"caelestia-nexus-host");
            if (host.stateModel.subPageIdxStack[0] !== 1)
                throw new Error("Original Dashboard page navigation was replaced or blocked");
            host.grabToImage(result => {
                if (!result.saveToFile(win.directory+"/nexus-in-settings.png"))
                    throw new Error("Could not capture embedded original Nexus controls");
                console.log("ORIGINAL_NEXUS_NAVIGATION_AND_BAR_GUARD_OK");
                Qt.quit();
            });
        }
    }
""")
    assert "ORIGINAL_NEXUS_NAVIGATION_AND_BAR_GUARD_OK" in log, log
    assert "unavailable" not in log and "Could not load" not in log, log
    assert (tmp_path/"nexus-in-settings.png").is_file()
