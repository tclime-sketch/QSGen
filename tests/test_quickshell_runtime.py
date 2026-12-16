"""Use the real QML engine offscreen, never the user's compositor or D-Bus session."""
import json
import os
import re
import shutil
import signal
import subprocess

import pytest

from qsgen.desktop import place_widget
from qsgen.generator import generate, write_files
from qsgen.model import DESKTOP, WIDGETS, Project, Widget
from qsgen.services import clean_process_environment
from qsgen.themes import BAR_STYLES, THEMES, use_theme


@pytest.mark.parametrize("style", BAR_STYLES)
def test_real_quickshell_offscreen(tmp_path, style):
    executable = shutil.which("quickshell")
    if not executable:
        pytest.skip("Quickshell not installed")
    project = Project(widgets=[Widget(k, v["zone"]) for k, v in WIDGETS.items()])
    project.barStyle = style
    output = generate(project)
    # Offscreen has no layer-shell backend. Swap ONLY the root surface and its
    # edge anchors; the entire generated layout, singleton and widgets are real.
    output["Bar.qml"] = re.sub(
        r"    anchors \{[^}]*\}\n", "",
        output["Bar.qml"].replace("PanelWindow {", "FloatingWindow {"), count=1,
    )
    output["Bar.qml"] = re.sub(r"    margins\.\w+:.*\n", "", output["Bar.qml"])
    output["Bar.qml"] = output["Bar.qml"].replace("FloatingWindow {", "FloatingWindow {\n    implicitWidth: 1280", 1)
    log = run_quickshell(tmp_path, output)
    assert "Configuration Loaded" in log or "Configuration loaded" in log, log


def run_quickshell(tmp_path, files,timeout=4):
    executable = shutil.which("quickshell")
    if not executable:
        pytest.skip("Quickshell not installed")
    write_files(tmp_path, files)
    runtime = tmp_path / "runtime"
    runtime.mkdir(mode=0o700, exist_ok=True)
    env = clean_process_environment() | {
        "QT_QPA_PLATFORM": "offscreen", "QSG_RHI_BACKEND": "software",
        "XDG_RUNTIME_DIR": str(runtime), "XDG_CONFIG_HOME": str(tmp_path / "config"),
        "XDG_CACHE_HOME": str(tmp_path / "cache"),
        "XDG_DATA_HOME": str(tmp_path / "data"), "HOME": str(tmp_path / "home"),
        "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
    }
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("DISPLAY", None)
    process = subprocess.Popen(
        [executable, "-p", str(tmp_path)], env=env, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, start_new_session=True,
    )
    try:
        try:
            output, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            output, _ = process.communicate(timeout=3)
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    assert "Failed to load configuration" not in output, output
    assert "TypeError:" not in output, output
    assert "ReferenceError:" not in output, output
    assert "Cannot assign" not in output, output
    return output


def floating_desktop(output, extra=""):
    output["shell.qml"] = output["shell.qml"].replace("    Bar {}\n", "")
    source = output["DesktopFrame.qml"].replace("PanelWindow {", "FloatingWindow {", 1)
    source = re.sub(r"    anchors \{[^}]*\}\n", "", source, count=1)
    source = re.sub(r"    (?:margins\.\w+|exclusionMode|WlrLayershell\.\w+):.*\n", "", source)
    if extra:
        body, tail = source.rsplit("}", 1)
        source = body + extra + "}" + tail
    output["DesktopFrame.qml"] = source
    return output


@pytest.mark.parametrize("preview", [False, True])
@pytest.mark.parametrize("card_style", ["Soft", "Glass", "Outline"])
def test_real_desktop_cards_render_and_save_placement_without_resizing(tmp_path, preview, card_style):
    from PySide6.QtGui import QImage
    project = Project(widgets=[])
    project.desktopStyle = card_style
    for key in DESKTOP:
        place_widget(project, key)
    output = floating_desktop(generate(project, preview=preview), """
    Timer {
        interval: 1300
        running: true
        onTriggered: {
            frame.moveCard(24, 16);
            if (frame.layoutWidth!==frame.initialWidth || frame.layoutHeight!==frame.initialHeight)
                throw new Error("Runtime changed the editor size");
            frame.savePlacement();
            surface.grabToImage(result => {
                if (result.saveToFile(OUTPUT_PREFIX + frame.widgetId + ".png"))
                    console.log("CARD_CAPTURED:" + frame.widgetId);
            });
        }
    }
""".replace("OUTPUT_PREFIX", json.dumps(str(tmp_path) + "/")))
    log = run_quickshell(tmp_path, output)
    for key in DESKTOP:
        assert f"CARD_CAPTURED:{key}" in log, log
        assert not QImage(str(tmp_path / (key + ".png"))).isNull()
        directory = tmp_path if preview else tmp_path / "data/qsgen/qsgen"
        saved = json.loads((directory / f"desktop-layout-{key}.json").read_text())
        assert saved["width"] >= DESKTOP[key]["minWidth"]
        assert saved["height"] >= DESKTOP[key]["minHeight"]
    if preview:
        assert not (tmp_path / "data").exists()


def test_desktop_placement_restores_and_new_editor_layout_wins(tmp_path):
    project = Project(widgets=[])
    card = place_widget(project, "notes", 64, 96)
    save = """
    Timer {
        interval: 900; running: true
        onTriggered: { frame.moveCard(80, 40); frame.savePlacement(); }
    }
"""
    run_quickshell(tmp_path, floating_desktop(generate(project), save))
    data = json.loads((tmp_path / "data/qsgen/qsgen/desktop-layout-notes.json").read_text())
    assert (data["x"], data["y"]) == (144, 136)
    # A legacy runtime resize must not override editor-authored dimensions.
    data.update(width=card.width+100, height=card.height+100)
    (tmp_path / "data/qsgen/qsgen/desktop-layout-notes.json").write_text(json.dumps(data))
    check = """
    Timer {
        interval: 900; running: true
        onTriggered: {
            if (frame.layoutWidth!==frame.initialWidth || frame.layoutHeight!==frame.initialHeight)
                throw new Error("Legacy runtime sizes overrode editor dimensions");
            console.log("RESTORED:" + frame.layoutX + "," + frame.layoutY);
        }
    }
"""
    assert "RESTORED:144,136" in run_quickshell(tmp_path, floating_desktop(generate(project), check))
    card.x = 200
    assert "RESTORED:200,96" in run_quickshell(tmp_path, floating_desktop(generate(project), check))


def test_builtin_launcher_executes_only_explicitly_selected_desktop_entry(tmp_path):
    appdir = tmp_path / "data/applications"
    appdir.mkdir(parents=True)
    flag = tmp_path / "launched"
    (appdir / "qsgen-test.desktop").write_text(
        f"[Desktop Entry]\nType=Application\nName=QSGen Launch Test\nExec={shutil.which('touch')} {flag}\n"
    )
    output = generate(Project(widgets=[Widget("launcher", "left")]))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetLauncher { id: launcher; panelOpen: true; mode: "Built-in" }
    Timer {
        interval: 1200; running: true
        onTriggered: {
            const entry = launcher.applications.find(e => e.name === "QSGen Launch Test");
            if (!entry) throw new Error("Desktop application was not discovered");
            launcher.launch(entry);
            console.log("EXPLICIT_LAUNCH_OK");
        }
    }
}
"""
    assert not flag.exists()
    log = run_quickshell(tmp_path, output)
    assert "EXPLICIT_LAUNCH_OK" in log, log
    assert flag.exists()


def test_bar_overflow_remains_reachable(tmp_path):
    project = Project(widgets=[
        Widget("clock", "left", props={"width": 500}),
        Widget("battery", "left", props={"width": 500}),
    ])
    output = generate(project)
    bar = re.sub(r"    anchors \{[^}]*\}\n", "", output["Bar.qml"], count=1)
    bar = re.sub(r"    margins\.\w+:.*\n", "", bar)
    bar = bar.replace("PanelWindow {", "FloatingWindow {\n    implicitWidth: 400", 1)
    body, tail = bar.rsplit("}", 1)
    output["Bar.qml"] = body + """
    Timer {
        interval: 1000; running: true
        onTriggered: {
            leftScroll.contentX = leftScroll.contentWidth - leftScroll.width;
            if (!leftScroll.interactive || leftScroll.contentX <= 0) throw new Error("Overflow is unreachable");
            console.log("OVERFLOW_REACHABLE");
        }
    }
}
""" + tail
    assert "OVERFLOW_REACHABLE" in run_quickshell(tmp_path, output)


@pytest.mark.parametrize("theme_id", THEMES)
def test_theme_renders_real_symbols_and_nonoverlapping_zones(tmp_path, theme_id):
    from PySide6.QtGui import QImage
    project = Project()
    use_theme(project, theme_id)
    for key, appearance in (("clock", "rounded"), ("notes", "cut-corner"), ("todos", "sidebar")):
        card = place_widget(project, key)
        card.appearance = appearance
        card.props["useThemeColors"] = True
        card.width, card.height = DESKTOP[key]["minWidth"], DESKTOP[key]["minHeight"]
    next(w for w in project.desktopWidgets if w.id == "notes").props["initialText"] = "A thought worth keeping."
    next(w for w in project.desktopWidgets if w.id == "todos").props["initialTasks"] = "Plan the day\nMake something useful"
    output = generate(project)
    bar = re.sub(r"    anchors \{[^}]*\}\n", "", output["Bar.qml"], count=1)
    bar = re.sub(r"    margins\.\w+:.*\n", "", bar)
    bar = bar.replace("PanelWindow {", "FloatingWindow {\n    implicitWidth: 1280", 1)
    # Quickshell's native contentItem has no QQmlEngine. Capture an ordinary
    # QML Item containing the unmodified background and zone items instead.
    bar = bar.replace("    BarSurface {", "    Item {\n        id: captureRoot\n        anchors.fill: parent\n    BarSurface {", 1)
    timer = """
    Timer {
        interval: 1200
        running: true
        onTriggered: {
            if (leftZone.x + leftZone.width > centerZone.x + 0.1
                || centerZone.x + centerZone.width > rightZone.x + 0.1)
                throw new Error("Overlapping bar zones");
            if (leftRow.implicitWidth > leftZone.width + 0.1
                || centerRow.implicitWidth > centerZone.width + 0.1
                || rightRow.implicitWidth > rightZone.width + 0.1)
                throw new Error("Default widgets unexpectedly clipped");
            captureRoot.grabToImage(result => {
                if (result.saveToFile(OUTPUT_FILE)) console.log("BAR_CAPTURED");
            });
        }
    }
"""
    destination = tmp_path / "bar.png"
    body, tail = bar.rsplit("}", 1)
    output["Bar.qml"] = body + "\n    }\n" + timer.replace("OUTPUT_FILE", json.dumps(str(destination))) + "}" + tail
    frame = output["DesktopFrame.qml"].replace("PanelWindow {", "FloatingWindow {", 1)
    frame = re.sub(r"    anchors \{[^}]*\}\n", "", frame, count=1)
    frame = re.sub(r"    (?:margins\.\w+|exclusionMode|WlrLayershell\.\w+):.*\n", "", frame)
    body, tail = frame.rsplit("}", 1)
    output["DesktopFrame.qml"] = body + """
    Timer {
        interval: 1200; running: true
        onTriggered: surface.grabToImage(result => {
            if (result.saveToFile(OUTPUT + "desktop-" + frame.widgetId + ".png"))
                console.log("THEMED_CARD:" + frame.widgetId);
        })
    }
}
""".replace("OUTPUT", json.dumps(str(tmp_path) + "/")) + tail
    log = run_quickshell(tmp_path, output)
    assert "BAR_CAPTURED" in log, log
    assert "Error:" not in log, log
    image = QImage(str(destination))
    assert not image.isNull()
    assert image.width() == 1280 and image.height() == project.height
    assert len({image.pixel(x, image.height() // 2) for x in range(image.width())}) > 8
    for key in ("clock", "notes", "todos"):
        assert "THEMED_CARD:" + key in log, log
        card_image = QImage(str(tmp_path / f"desktop-{key}.png"))
        assert not card_image.isNull()
        assert (card_image.width(), card_image.height()) == (DESKTOP[key]["minWidth"], DESKTOP[key]["minHeight"])
        if key == "notes":
            # The replacement HUD has an intentional bracket at (2,2).
            # The native window's unpainted outer corner must still be clear.
            assert card_image.pixelColor(0, 0).alpha() == 0


@pytest.mark.parametrize("preview", [False, True])
def test_utility_windows_persistence_and_lyrics(tmp_path, preview):
    project = Project(widgets=[Widget(k, "left") for k in ("notes", "todos", "lyrics", "calendar", "focus", "session")])
    output = generate(project, preview=preview)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetNotes { id: notes; panelOpen: true; initialText: "Starter" }
    WidgetTodos { id: todos; panelOpen: true; initialTasks: "First\\nSecond" }
    WidgetCalendar { id: calendar; panelOpen: true }
    WidgetSession { panelOpen: true }
    WidgetLyrics { id: lyrics; source: "Off" }
    WidgetFocus { id: focus; workMinutes: 1 }
    Timer {
        interval: 800
        running: true
        onTriggered: {
            notes.noteText = "A persistent note ☕";
            notes.saveNote();
            todos.updateTask(0, false);
            todos.saveTasks();
            lyrics.parseLyrics("[00:01.00]First line\\n[00:02.50]Second line", "");
            if (lyrics.lines.length !== 2 || lyrics.lines[1].time !== 2.5)
                throw new Error("LRC parsing failed");
            calendar.year = 2024;
            calendar.month = 1;
            if (calendar.dayCount !== 29) throw new Error("Leap-year calendar failed");
            focus.toggle();
            focus.reset();
            if (focus.active || focus.secondsLeft !== 60) throw new Error("Focus reset failed");
            console.log("FUNCTIONAL_WIDGET_CHECKS_OK");
        }
    }
}
"""
    log = run_quickshell(tmp_path, output)
    assert "FUNCTIONAL_WIDGET_CHECKS_OK" in log, log
    data = tmp_path if preview else tmp_path / "data/qsgen/qsgen"
    assert json.loads((data / "notes.json").read_text()) == "A persistent note ☕", log
    assert json.loads((data / "todos.json").read_text()) == [
        {"text": "First", "done": True}, {"text": "Second", "done": False},
    ], log
    if preview:
        assert not (tmp_path / "data").exists()


def test_corrupt_notes_are_not_overwritten(tmp_path):
    data = tmp_path / "data/qsgen/qsgen"
    data.mkdir(parents=True)
    original = "{invalid saved data"
    (data / "notes.json").write_text(original)
    output = generate(Project(widgets=[Widget("notes", "left")]))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetNotes { id: notes }
    Timer {
        interval: 800
        running: true
        onTriggered: { notes.noteText = "Do not replace corrupted data"; notes.saveNote(); }
    }
}
"""
    run_quickshell(tmp_path, output)
    assert (data / "notes.json").read_text() == original


def test_local_lrc_file_is_loaded_without_a_network_provider(tmp_path):
    path = tmp_path / "song.lrc"
    path.write_text("[offset:100]\n[00:01.00][00:03.50]Repeated line\n[00:02.00]Second")
    output = generate(Project(widgets=[Widget("lyrics", "left")]))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetLyrics { id: lyrics; filePath: FILE_PATH }
    Timer {
        interval: 900
        running: true
        onTriggered: {
            if (lyrics.lines.length !== 3 || Math.abs(lyrics.lines[0].time - 0.9) > 0.001)
                throw new Error("Local LRC timestamps were not loaded");
            console.log("LOCAL_LRC_OK");
        }
    }
}
""".replace("FILE_PATH", json.dumps(str(path)))
    assert "LOCAL_LRC_OK" in run_quickshell(tmp_path, output)


def test_resource_samples_are_valid_and_counter_resets_are_safe(tmp_path):
    output = generate(Project(widgets=[Widget("resources", "left")]))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetResources { id: stats; interval: 60 }
    Timer {
        interval: 600; running: true
        onTriggered: {
            if (stats.ram === "—" || stats.previousTotal <= 0 || stats.previousTime <= 0)
                throw new Error("Resource baselines not preloaded");
            stats.previousTotal = 0;
            stats.acceptCpu("cpu 100 0 0 100 0 0 0 0 999 999");
            stats.acceptCpu("cpu 150 0 0 150 0 0 0 0 999 999");
            if (stats.cpu !== "50%") throw new Error("CPU calculation includes guest time");
            stats.acceptCpu("cpu 1 0 0 1");
            if (stats.cpu !== "—") throw new Error("CPU reset produced invalid usage");
            stats.acceptMemory("MemTotal: 1000 kB\\nMemAvailable: 250 kB");
            if (stats.ram !== "75%") throw new Error("Memory parsing failed");
            stats.previousTime = 0;
            stats.acceptNetwork("head\\nhead\\nlo: 9999 0\\neth0: 1000 0\\nwlan0: 2000 0", 1000);
            stats.acceptNetwork("head\\nhead\\nlo: 99999 0\\neth0: 2000 0\\nwlan0: 3000 0", 2000);
            if (stats.network !== "2.0K/s") throw new Error("Network calculation failed");
            stats.acceptNetwork("head\\nhead\\neth0: 0 0", 3000);
            if (stats.network !== "0.0K/s") throw new Error("Negative network rate after interface removal");
            console.log("RESOURCE_SAMPLES_OK");
        }
    }
}
"""
    assert "RESOURCE_SAMPLES_OK" in run_quickshell(tmp_path, output)


def test_notes_tasks_save_commits_only_the_saved_revision(tmp_path):
    output = generate(Project(widgets=[Widget("notes", "left"), Widget("todos", "right")]))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetNotes { id: notes }
    WidgetTodos { id: todos; initialTasks: "First" }
    Timer {
        property int stage: 0
        interval: 500; running: true; repeat: true
        onTriggered: {
            if (stage === 0) {
                notes.noteText = "saved version";
                notes.saveNote();
                todos.updateTask(0, false);
                todos.saveTasks();
            }
            if (stage === 1) {
                if (notes.dirty || todos.dirty) throw new Error("First save did not clear dirty state");
                notes.noteText = "second saved version";
                notes.saveNote();
                notes.noteText = "newer unsaved version";
                todos.updateTask(0, false);
                todos.saveTasks();
                todos.tasks = [{text: "newer unsaved task", done: false}];
            }
            if (stage === 2) {
                if (!notes.dirty || !todos.dirty) throw new Error("Save marked newer edits as saved");
                notes.saveNote();
                todos.saveTasks();
            }
            if (stage === 3) {
                if (notes.dirty || todos.dirty) throw new Error("Repeated save did not clear dirty state");
                console.log("SAVE_REVISION_OK");
                stop();
            }
            stage++;
        }
    }
}
"""
    assert "SAVE_REVISION_OK" in run_quickshell(tmp_path, output)
    directory = tmp_path / "data/qsgen/qsgen"
    assert json.loads((directory / "notes.json").read_text()) == "newer unsaved version"
    assert json.loads((directory / "todos.json").read_text()) == [{"text": "newer unsaved task", "done": False}]


def test_weather_refreshes_location_discards_stale_results_and_switches_units(tmp_path):
    import sys
    requests = tmp_path / "requests"
    helper = tmp_path / "weather-helper"
    helper.write_text(
        f"#!{sys.executable}\n"
        "import json, sys, time\n"
        f"with open({str(requests)!r}, 'a') as log: log.write(sys.argv[-1] + '\\n')\n"
        "time.sleep(0.5)\n"
        "print(json.dumps({'current_condition': [{'temp_C': '20', 'temp_F': '68', "
        "'weatherDesc':[{'value':'Light rain'}], 'humidity':'75', 'windspeedKmph':'18'}], "
        "'weather': [{'date':'2026-03-01','maxtempC':'22','mintempC':'-2','maxtempF':'72','mintempF':'28'}]}))\n"
    )
    helper.chmod(0o700)
    output = generate(Project(widgets=[Widget("weather", "left")]))
    output["WidgetWeather.qml"] = output["WidgetWeather.qml"].replace('"curl"', json.dumps(str(helper)))
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetWeather { id: weather }
    Timer { interval: 400; running: true; onTriggered: weather.location = "First city" }
    Timer { interval: 800; running: true; onTriggered: weather.location = "Second city" }
    Timer {
        interval: 2100; running: true
        onTriggered: {
            if (weather.conditions !== "20°C") throw new Error("Updated location did not load");
            if (weather.symbol!=="rain" || !weather.detail.includes("75%") || !weather.detail.includes("18 km/h")
                || !weather.forecast(0).includes("22° / -2°") || weather.forecast(2)!=="—")
                throw new Error("Incomplete weather report");
            weather.units = "Fahrenheit";
            if (weather.conditions !== "68°F") throw new Error("Unit change needs another network request");
            if (!weather.forecast(0).includes("72° / 28°")) throw new Error("Stale forecast units");
            weather.location = "";
            if (weather.conditions !== "" || weather.text !== "Set location" || weather.detail || weather.outlook.length)
                throw new Error("Location reset failed");
            console.log("WEATHER_REFRESH_OK");
        }
    }
}
"""
    assert "WEATHER_REFRESH_OK" in run_quickshell(tmp_path, output)
    urls = requests.read_text().splitlines()
    assert len(urls) == 2
    assert "First%20city" in urls[0]
    assert "Second%20city" in urls[1]


@pytest.mark.parametrize("card_height", [400, 420])
def test_desktop_calendar_footer_fits_minimum_and_default_height(tmp_path, card_height):
    output = generate(Project(widgets=[Widget("calendar", "left")]))
    output["WidgetCalendar.qml"] = output["WidgetCalendar.qml"].replace(
        '            text: "Today"', '            id: todayButton\n            text: "Today"', 1,
    ).replace("    panelContent: [", """
    function checkFooter() {
        const bottom = todayButton.mapToItem(root, 0, todayButton.height).y;
        if (bottom > root.height) throw new Error("Calendar footer clipped: " + bottom + " > " + root.height);
        console.log("CALENDAR_FOOTER_FITS");
    }
    panelContent: [
""", 1)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow {
        implicitWidth: 360; implicitHeight: CARD_HEIGHT
        WidgetCalendar { id: calendar; x: 24; y: 64; width: 312; height: CARD_HEIGHT - 88; embedded: true }
        Timer { interval: 600; running: true; onTriggered: calendar.checkFooter() }
    }
}
""".replace("CARD_HEIGHT", str(card_height))
    assert "CALENDAR_FOOTER_FITS" in run_quickshell(tmp_path, output)
