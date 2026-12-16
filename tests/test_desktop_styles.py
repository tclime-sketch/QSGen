import json
from importlib.resources import files
from pathlib import Path

import pytest
from PySide6.QtCore import QMimeData, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES, DESKTOP_STYLES, style_template
from qsgen.generator import generate
from qsgen.model import DESKTOP, DesktopWidget, Project
from qsgen.ui.desktop_library import STYLE_MIME, decode_style
from qsgen.ui.window import MainWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(app):
    window = MainWindow()
    window.show()
    window.workspace.setCurrentIndex(1)
    app.processEvents()
    yield window
    window.saved_snapshot = window.project.to_json()
    window.close()
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)


def test_each_widget_has_its_own_template_folder_and_three_styles():
    assert DESKTOP_STYLES.keys() == DESKTOP.keys()
    for key, styles in DESKTOP_STYLES.items():
        assert len(styles) == 3 and "classic" in styles
        for style in styles:
            assert files("qsgen").joinpath("templates", style_template(key, style)).is_file()
    with pytest.raises(ValueError):
        style_template("clock", "../../bad")
    with pytest.raises(ValueError):
        DesktopWidget("clock", style="missing")


def test_styles_roundtrip_and_old_projects_keep_classic():
    project = Project()
    card = place_widget(project, "clock")
    card.style = "analog"
    assert Project.from_json(project.to_json()).desktopWidgets[0].style == "analog"
    data = json.loads(project.to_json())
    data["desktopWidgets"][0].pop("style")
    assert Project.from_json(json.dumps(data)).desktopWidgets[0].style == "classic"


def test_distinct_appearance_presets_and_backward_compatible_defaults():
    assert len(DESKTOP_APPEARANCES) == 52
    settings = {(p["radius"], p["opacity"], p["borderWidth"], p["background"], p["border"], p["header"], p["decoration"])
                for p in DESKTOP_APPEARANCES.values()}
    assert len(settings) == len(DESKTOP_APPEARANCES)
    assert {p.get("shape", "round") for p in DESKTOP_APPEARANCES.values()} == {"round", "offset", "ticket", "stack", "chamfer", "stamp"}
    project = Project()
    card = place_widget(project, "clock")
    card.style, card.appearance = "analog", "glass"
    restored = Project.from_json(project.to_json())
    assert (restored.desktopWidgets[0].style, restored.desktopWidgets[0].appearance) == ("analog", "glass")
    data = json.loads(project.to_json())
    data["desktopWidgets"][0].pop("appearance")
    assert Project.from_json(json.dumps(data)).desktopWidgets[0].appearance == "global"
    with pytest.raises(ValueError):
        DesktopWidget("clock", appearance="missing")


def test_appearance_presets_reset_surface_overrides_not_layout_or_content(window):
    window.place_desktop("todos", 64, 96)
    window.choose_desktop_style("todos", "board")
    window.set_prop("initialTasks", "Do not lose this task", "desktop:todos")
    window.set_prop("fontFamily", "Monospace", "desktop:todos")
    window.set_card_appearance("todos", "backgroundColor", "#224466")
    window.set_card_appearance("todos", "cornerRadius", 0)
    window.lock_desktop("todos", True)
    card = window.project.desktopWidgets[0]
    original = (card.x, card.y, card.width, card.height, dict(card.props))
    for appearance in DESKTOP_APPEARANCES:
        window.choose_desktop_appearance("todos", appearance)
        card = window.project.desktopWidgets[0]
        assert card.appearance == appearance and card.style == "board" and card.locked
        assert (card.x, card.y, card.width, card.height, card.props) == original
        assert card.backgroundColor == card.borderColor == ""
        assert card.cornerRadius == card.cardOpacity == card.cardBorderWidth == -1
    window.undo_project()
    assert window.project.desktopWidgets[0].appearance == list(DESKTOP_APPEARANCES)[-2]
    window.redo_project()
    assert window.project.desktopWidgets[0].appearance == list(DESKTOP_APPEARANCES)[-1]


def test_appearance_and_layout_selectors_are_independent(window, app):
    from PySide6.QtWidgets import QComboBox
    window.place_desktop("clock")
    layout = window.inspector.findChild(QComboBox, "desktop-card-style")
    layout.setCurrentIndex(layout.findData("analog"))
    appearance = window.inspector.findChild(QComboBox, "desktop-card-appearance")
    assert appearance.count() == len(DESKTOP_APPEARANCES) + 1
    appearance.setCurrentIndex(appearance.findData("square-outline"))
    card = window.project.desktopWidgets[0]
    assert card.appearance == "square-outline" and card.style == "analog"
    window.reset_widget_appearance("desktop:clock")
    assert card.appearance == "global" and card.style == "analog"


def test_custom_surface_values_override_selected_preset_at_runtime(tmp_path):
    project = Project(widgets=[])
    card = place_widget(project, "clock")
    card.appearance = "glass"
    card.cornerRadius, card.cardOpacity, card.cardBorderWidth = 5, 88, 3
    card.backgroundColor, card.borderColor = "#123456", "#ff00ff"
    output = floating_desktop(generate(project, preview=True), """
    Timer {
        interval: 800; running: true
        onTriggered: {
            if (!frame.bespoke || content.item.surfaceRadius!==5 || content.item.surfaceBorderWidth!==3
                || content.item.surfaceOpacity!==88 || content.item.surfaceBackground!=="#123456"
                || content.item.surfaceBorder!=="#ff00ff" || surface.color.a!==0)
                throw new Error("Custom appearance overrides were ignored");
            console.log("CUSTOM_PRESET_OVERRIDES_OK");
        }
    }
""")
    assert "CUSTOM_PRESET_OVERRIDES_OK" in run_quickshell(tmp_path, output)


def test_folder_selection_switches_only_style_and_supports_undo(window, app):
    window.place_desktop("todos", 64, 96)
    window.set_prop("initialTasks", "Do not lose this task", "desktop:todos")
    window.set_prop("fontFamily", "Monospace", "desktop:todos")
    window.lock_desktop("todos", True)
    card = window.project.desktopWidgets[0]
    original = (card.x, card.y, card.width, card.height, dict(card.props))
    original_appearance = card.appearance
    library = window.desktop_library
    assert library.tree.topLevelItemCount() == len(DESKTOP) + 1
    assert library.folders["todos"].childCount() == len(DESKTOP_APPEARANCES)
    library.tree.setCurrentItem(library.styles["todos", "glass"])
    app.processEvents()
    QTest.mouseClick(library.add, Qt.LeftButton)
    card = window.project.desktopWidgets[0]
    assert card.appearance == "glass"
    assert card.style == "classic"
    assert (card.x, card.y, card.width, card.height, card.props) == original
    assert card.locked
    window.undo_project()
    assert window.project.desktopWidgets[0].appearance == original_appearance
    window.redo_project()
    assert window.project.desktopWidgets[0].appearance == "glass"


def test_folder_search_filters_styles_and_new_style_adds_card(window):
    window.search.setText("clock")
    library = window.desktop_library
    assert not library.folders["clock"].isHidden()
    assert library.folders["clock"].isExpanded()
    assert not library.styles["clock", "square"].isHidden()
    assert not library.styles["clock", "pill"].isHidden()
    assert library.folders["battery"].isHidden()
    library.tree.setCurrentItem(library.styles["clock", "pill"])
    library.activate()
    assert window.project.desktopWidgets[0].appearance == "pill"
    assert window.project.widgets[3].id == "clock" and window.project.widgets[3].props["format"] == "HH:mm"
    assert not library.preview.pixmap().isNull()


def test_every_folder_has_searchable_appearance_styles(window):
    assert window.desktop_library.tree.topLevelItemCount() == len(DESKTOP) + 1
    for folder in window.desktop_library.folders.values():
        assert folder.childCount() == len(DESKTOP_APPEARANCES)
    window.search.setText("transparent")
    for key in DESKTOP:
        assert not window.desktop_library.styles[key, "glass"].isHidden()
        assert not window.desktop_library.styles[key, "outline"].isHidden()
        assert window.desktop_library.styles[key, "square"].isHidden()


@pytest.mark.parametrize("widget_id", DESKTOP)
@pytest.mark.parametrize("minimum_light", [False, True])
def test_all_appearances_render_with_expected_surface_properties(tmp_path, widget_id, minimum_light):
    import hashlib

    from PySide6.QtGui import QImage

    from qsgen.themes import use_theme

    project = Project(widgets=[])
    place_widget(project, widget_id).appearance = "square"
    if minimum_light:
        use_theme(project, "paper")
    # This is the static appearance/surface contract, not the motion regression.
    # Keep all independent windows deterministic during software captures.
    project.motion="Off"
    output = generate(project, preview=True)
    component = "Desktop" + widget_id[0].upper() + widget_id[1:]
    shell = ["import QtQuick", "import Quickshell", "ShellRoot {"]
    for appearance in DESKTOP_APPEARANCES:
        shell.append(f"""
    DesktopFrame {{
        widgetId: {json.dumps(widget_id + "-" + appearance)}
        cardTitle: {json.dumps(widget_id)}
        frameless: {str(widget_id == "visualizer").lower()}
        appearanceName: {json.dumps(appearance)}
        initialWidth: {DESKTOP[widget_id]["minWidth" if minimum_light else "width"]}
        initialHeight: {DESKTOP[widget_id]["minHeight" if minimum_light else "height"]}
        minimumWidth: {DESKTOP[widget_id]["minWidth"]}
        minimumHeight: {DESKTOP[widget_id]["minHeight"]}
        bodyComponent: Component {{ {component} {{}} }}
    }}
""")
    shell.append("}")
    output["shell.qml"] = "\n".join(shell)
    output = floating_desktop(output, """
    Timer {
        interval: 1100; running: true
        onTriggered: {
            const preset = Theme.appearancePresets[frame.appearanceName];
            if (frame.noChrome ? surface.radius!==0 || surface.border.width!==0 || surface.backgroundColor.a!==0
                : surface.radius !== preset.radius || surface.border.width !== preset.borderWidth
                || Math.abs(surface.backgroundColor.a - preset.opacity / 100) > 0.01)
                throw new Error("Appearance was not applied: " + frame.appearanceName);
            if (content.item.cardAppearance !== frame.appearanceName)
                throw new Error("Appearance did not reach the inner widget");
            if (content.width <= 100 || content.height < frame.height - 90
                || content.x < 0 || content.y < 0 || content.x + content.width > frame.width
                || content.y + content.height > frame.height)
                throw new Error("Appearance left invalid content geometry: " + frame.appearanceName);
            surface.grabToImage(result => {
                if (result.saveToFile(OUTPUT + frame.widgetId + ".png")) console.log("APPEARANCE:" + frame.appearanceName);
            });
        }
    }
""".replace("OUTPUT", json.dumps(str(tmp_path) + "/")))
    log = run_quickshell(tmp_path, output,timeout=10 if widget_id=="calendar" else 4)
    assert "Error:" not in log, log
    fingerprints = set()
    for appearance in DESKTOP_APPEARANCES:
        assert "APPEARANCE:" + appearance in log, log
        image = QImage(str(tmp_path / f"{widget_id}-{appearance}.png"))
        assert not image.isNull()
        if appearance == "cut-corner":
            # Controls with zero-radius translucent rectangles can trigger a
            # Qt software-renderer opaque-clear bug. Cutouts must stay clear.
            assert image.pixelColor(0, 0).alpha() == 0
        if appearance == "ticket":
            assert image.pixelColor(1, 64).alpha() == 0
        fingerprints.add(hashlib.sha256(bytes(image.constBits())).hexdigest())
    if widget_id != "visualizer":
        assert len(fingerprints) == len(DESKTOP_APPEARANCES), "Appearance presets rendered identical images"


@pytest.mark.parametrize("data", [
    b"invalid json", b'{"widget":"clock","style":"invalid"}',
    b'{"widget":[],"style":"analog"}', b'{"widget":"clock","style":{}}',
])
def test_style_drop_rejects_malformed_or_unknown_data(data):
    mime = QMimeData()
    mime.setData(STYLE_MIME, data)
    assert decode_style(mime) is None


def test_style_drop_decodes_trusted_choices_only():
    mime = QMimeData()
    mime.setData(STYLE_MIME, b'{"widget":"clock","style":"glass"}')
    assert decode_style(mime) == ("clock", "glass")


def test_actual_style_drop_uses_resized_card_dimensions(window, app):
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QDragEnterEvent, QDropEvent
    window.place_desktop("clock")
    window.set_desktop_geometry("clock", 64, 96, 500, 300)
    window.desktop_snap.setChecked(False)
    app.processEvents()
    canvas = window.desktop_canvas
    point = canvas.map_point(900, 600)
    mime = QMimeData()
    mime.setData(STYLE_MIME, b'{"widget":"clock","style":"glass"}')
    enter = QDragEnterEvent(point.toPoint(), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
    QApplication.sendEvent(canvas, enter)
    assert enter.isAccepted()
    event = QDropEvent(QPointF(point), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
    QApplication.sendEvent(canvas, event)
    assert event.isAccepted()
    card = window.project.desktopWidgets[0]
    assert card.appearance == "glass"
    assert abs(card.x - 650) <= 1 and abs(card.y - 450) <= 1
    assert (card.width, card.height) == (500, 300)


def test_keyboard_style_activation_is_single_and_hidden_choice_is_disabled(window, app):
    library = window.desktop_library
    library.tree.setCurrentItem(library.styles["battery", "outline"])
    library.tree.setFocus()
    app.processEvents()
    QTest.keyClick(library.tree, Qt.Key_Return)
    assert len(window.project.desktopWidgets) == 1
    assert window.project.desktopWidgets[0].appearance == "outline"
    assert len(window.history.snapshots) == 2  # one undoable operation
    window.search.setText("clock")
    assert library.choice is None and not library.add.isEnabled()


def test_double_click_style_activates_once(window, app):
    from PySide6.QtTest import QSignalSpy
    library = window.desktop_library
    library.folders["clock"].setExpanded(True)
    item = library.styles["clock", "glass"]
    library.tree.setCurrentItem(item)
    app.processEvents()
    spy = QSignalSpy(library.chosen)
    QTest.mouseClick(library.tree.viewport(), Qt.LeftButton, pos=library.tree.visualItemRect(item).center())
    QTest.mouseDClick(library.tree.viewport(), Qt.LeftButton, pos=library.tree.visualItemRect(item).center())
    assert spy.count() == 1
    assert window.project.desktopWidgets[0].appearance == "glass"


def test_saved_notes_tasks_survive_changing_visual_styles(tmp_path):
    project = Project(widgets=[])
    note = place_widget(project, "notes")
    todo = place_widget(project, "todos")
    note.style, todo.style = "ruled", "compact"
    output = generate(project, preview=True)
    output["WidgetNotes.qml"] = output["WidgetNotes.qml"].replace("    id: root", '    id: root\n    objectName: "noteBody"', 1)
    output["WidgetTodos.qml"] = output["WidgetTodos.qml"].replace("    id: root", '    id: root\n    objectName: "todoBody"', 1)
    helper = """
    function findBody(item, name) {
        if (item.objectName === name) return item;
        for (const child of item.children || []) {
            const result = findBody(child, name);
            if (result) return result;
        }
        return null;
    }
    Timer {
        interval: 800; running: true
        onTriggered: {
            const body = findBody(content.item, frame.widgetId === "notes" ? "noteBody" : "todoBody");
            if (!body) throw new Error("Missing utility body");
            ACTION
        }
    }
"""
    action = """
            if (frame.widgetId === "notes") { body.noteText = "Style-independent note"; body.saveNote(); }
            else { body.tasks = [{text: "Style-independent task", done: true}]; body.saveTasks(); }
"""
    run_quickshell(tmp_path, floating_desktop(output, helper.replace("ACTION", action)))
    note.style, todo.style = "sticky", "board"
    output = generate(project, preview=True)
    output["WidgetNotes.qml"] = output["WidgetNotes.qml"].replace("    id: root", '    id: root\n    objectName: "noteBody"', 1)
    output["WidgetTodos.qml"] = output["WidgetTodos.qml"].replace("    id: root", '    id: root\n    objectName: "todoBody"', 1)
    action = """
            if (frame.widgetId === "notes" && body.noteText !== "Style-independent note") throw new Error("Note lost on restyle");
            if (frame.widgetId === "todos" && (body.tasks.length !== 1 || !body.tasks[0].done)) throw new Error("Task lost on restyle");
            console.log("RESTYLE_RESTORED:" + frame.widgetId);
"""
    log = run_quickshell(tmp_path, floating_desktop(output, helper.replace("ACTION", action)))
    assert "RESTYLE_RESTORED:notes" in log and "RESTYLE_RESTORED:todos" in log


@pytest.mark.parametrize("style_index", [1, 2])
@pytest.mark.parametrize("minimum", [False, True])
def test_all_alternative_styles_render_in_real_quickshell(tmp_path, style_index, minimum):
    from PySide6.QtGui import QImage

    project = Project(widgets=[])
    for key, styles in DESKTOP_STYLES.items():
        card = place_widget(project, key)
        card.style = list(styles)[style_index]
        if minimum:
            card.width = DESKTOP[key]["minWidth"]
            card.height = DESKTOP[key]["minHeight"]
        if key == "notes":
            card.props["initialText"] = "A persistent thought."
        elif key == "todos":
            card.props["initialTasks"] = "Plan the day\nTest the widget"
    output = floating_desktop(generate(project, preview=True), """
    Timer {
        interval: 1100; running: true
        onTriggered: surface.grabToImage(result => {
            if (result.saveToFile(OUTPUT + frame.widgetId + ".png")) console.log("STYLE_CAPTURE:" + frame.widgetId);
        })
    }
""".replace("OUTPUT", json.dumps(str(tmp_path) + "/")))
    log = run_quickshell(tmp_path, output)
    assert "Error:" not in log, log
    for key in DESKTOP:
        assert f"STYLE_CAPTURE:{key}" in log, log
        image = QImage(str(tmp_path / (key + ".png")))
        assert not image.isNull()


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(), reason="QtTest QML module needed")
@pytest.mark.parametrize("language",["Material 3 Expressive","Original"])
@pytest.mark.parametrize("style", ["classic", "analog", "split"])
def test_each_clock_style_opens_calendar_on_its_visible_body(tmp_path, style, language):
    project = Project(widgets=[],desktopDesignLanguage=language)
    place_widget(project, "clock").style = style
    output = generate(project, preview=True)
    output["WidgetClock.qml"] = output["WidgetClock.qml"].replace(
        "id: calendar;", 'id: calendar; objectName: "calendarPopover";', 1,
    )
    output["DesktopClock.qml"] = output["DesktopClock.qml"].replace(
        "import QtQuick\n", "import QtQuick\nimport QtTest\n", 1,
    ).replace("    id: root", """
    id: root
    TestEvent { id: pointer }
    function tapClock() {
        if (!pointer.mouseClick(root, root.width/2, root.height/2, Qt.LeftButton, Qt.NoModifier, 10))
            throw new Error("Clock pointer event failed");
    }
    function checkCalendar() {
        const calendar = CLOCK_BACKEND.children.find(c => c.objectName === "calendarPopover");
        if (!calendar || !calendar.panelVisible || calendar.popupWindow.anchor.item !== root)
            throw new Error("Calendar did not anchor to the styled clock");
        console.log("STYLED_CLOCK_CALENDAR_OK");
    }
""".replace("CLOCK_BACKEND","backend"), 1)
    output = floating_desktop(output, """
    Timer {
        property int stage: 0
        interval: 600; running: true; repeat: true
        onTriggered: {
            if (stage === 0) content.item.tapClock();
            if (stage === 1) { content.item.checkCalendar(); stop(); }
            stage++;
        }
    }
""")
    assert "STYLED_CLOCK_CALENDAR_OK" in run_quickshell(tmp_path, output)


@pytest.mark.parametrize("style", ["badge", "banner"])
@pytest.mark.parametrize("language",["Material 3 Expressive","Original"])
def test_small_weather_style_has_readable_nonoverlapping_temperature(tmp_path, style, language):
    project = Project(widgets=[],desktopDesignLanguage=language)
    card = place_widget(project, "weather")
    card.style = style
    card.width, card.height = 260, 170
    output = generate(project, preview=True)
    output["DesktopWeather.qml"] = output["DesktopWeather.qml"].replace(
        "            text: data.text;", "            id: primaryText\n            text: data.text;", 1,
    )
    before, tail = output["DesktopWeather.qml"].rsplit("}", 1)
    output["DesktopWeather.qml"] = before + """
    function findTemperature(item) {
        if(item.node && item.node.value==="$temperature" && item.font)return item;
        for(const child of item.children || []){const match=findTemperature(child);if(match)return match;}
        return null;
    }
    function checkText() {
        const temperature=TEMPERATURE;
        if(!temperature)throw new Error("Missing actual temperature text");
        if (temperature.height < 36 || temperature.wrapMode !== Text.NoWrap || temperature.fontSizeMode !== Text.Fit)
            throw new Error("Temperature is cropped at the minimum card size");
        if(temperature.width<=0 || temperature.font.pixelSize<12)throw new Error("Unreadable temperature");
        console.log("SMALL_WEATHER_TEXT_OK");
    }
}
""".replace("TEMPERATURE","findTemperature(root)") + tail
    output = floating_desktop(output, """
    Timer { interval: 800; running: true; onTriggered: content.item.checkText() }
""")
    assert "SMALL_WEATHER_TEXT_OK" in run_quickshell(tmp_path, output)


@pytest.mark.parametrize("language",["Material 3 Expressive","Original"])
def test_appearance_changes_propagate_to_inner_controls_and_reset_inherit(tmp_path,language):
    project = Project(widgets=[],desktopDesignLanguage=language)
    place_widget(project, "todos")
    output = floating_desktop(generate(project, preview=True), """
    function findStyledWidget(item) {
        if (item.skin && item.tasks !== undefined) return item;
        for (const child of item.children || []) {
            const result = findStyledWidget(child);
            if (result) return result;
        }
        return null;
    }
    function findComposition(item) {
        if(item.role==="todos" && item.dataModel)return item;
        for(const child of item.children || []){const result=findComposition(child);if(result)return result;}
        return null;
    }
    Timer {
        property int stage: 0
        interval: 400; running: true; repeat: true
        onTriggered: {
            const body = findStyledWidget(content.item);
            if (!body) throw new Error("Missing styled task body");
            if(Theme.expressive){
                const face=findComposition(content.item);
                if(!face || face.family!=="Roboto Flex" || body.skin.radius!==Theme.materialRoundness || body.skin.open)
                    throw new Error("Style escaped Material design");
                if(stage===0)frame.appearanceName="square-outline";
                if(stage===1){
                    if(face.appearance!=="square-outline" || body.appearanceName!=="square-outline")throw new Error("Material appearance not propagated");
                    frame.appearanceName="pill";
                }
                if(stage===2){
                    if(face.appearance!=="pill")throw new Error("Material restyle failed");
                    frame.appearanceName="global";
                }
                if(stage===3){
                    if(body.appearanceName!=="global" || face.appearance!=="square")throw new Error("Global did not resolve Material face");
                    console.log("INNER_SKIN_BINDING_OK");stop();
                }
                stage++;return;
            }
            if (stage === 0) frame.appearanceName = "square-outline";
            if (stage === 1) {
                if (body.appearanceName !== "square-outline" || body.skin.radius !== 0 || !body.skin.open)
                    throw new Error("Outer preset did not reach task controls");
                frame.appearanceName = "pill";
            }
            if (stage === 2) {
                if (body.skin.radius !== 28 || body.skin.open) throw new Error("Task skin did not update after restyle");
                frame.appearanceName = "global";
            }
            if (stage === 3) {
                if (body.appearanceName !== "global" || body.skin.radius !== 12) throw new Error("Global appearance did not restore");
                console.log("INNER_SKIN_BINDING_OK"); stop();
            }
            stage++;
        }
    }
""")
    assert "INNER_SKIN_BINDING_OK" in run_quickshell(tmp_path, output)


def test_minimum_media_card_keeps_playback_buttons_inside_content(tmp_path):
    project = Project(widgets=[])
    card = place_widget(project, "media")
    card.width, card.height = 300, 220
    card.appearance = "accent"
    output = generate(project, preview=True)
    before, tail = output["DesktopMedia.qml"].rsplit("}", 1)
    output["DesktopMedia.qml"] = before + """
    function checkBounds() {
        for (const child of root.children) {
            if (child.visible && child.y + child.height > root.height + 0.1)
                throw new Error("Media controls exceed the minimum-size body");
        }
        console.log("MEDIA_CONTROLS_FIT");
    }
}
""" + tail
    output = floating_desktop(output, """
    Timer { interval: 800; running: true; onTriggered: content.item.checkBounds() }
""")
    assert "MEDIA_CONTROLS_FIT" in run_quickshell(tmp_path, output)


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(), reason="QtTest QML module needed")
@pytest.mark.parametrize("appearance", ["sidebar", "editorial", "terminal"])
def test_repositioned_headers_lock_and_drag_without_resizing(tmp_path, appearance):
    project = Project(widgets=[])
    place_widget(project, "clock").appearance = appearance
    output = generate(project, preview=True)
    output["DesktopFrame.qml"] = output["DesktopFrame.qml"].replace("import QtQuick\n", "import QtQuick\nimport QtTest\n", 1)
    output = floating_desktop(output, """
    TestEvent { id: pointer }
    function dragHeader() {
        pointer.mousePress(surface,100,60,Qt.LeftButton,Qt.AltModifier,10);
        pointer.mouseMove(surface,112,70,10,Qt.LeftButton,Qt.AltModifier);
        pointer.mouseRelease(surface,112,70,Qt.LeftButton,Qt.AltModifier,10);
    }
    Timer {
        property int stage: 0
        property real originalX: 0
        property real originalWidth: 0
        interval: 450; running: true; repeat: true
        onTriggered: {
            if (stage === 0) {
                if (!store.ready) return;
                originalX=frame.layoutX; originalWidth=frame.layoutWidth;
                if (header.visible || !frame.bespoke) throw new Error("Shared header was not removed");
                frame.placementLocked=true;
            }
            if (stage === 1) {
                if (!frame.placementLocked) throw new Error("Header lock click missed");
                dragHeader();
                if (frame.layoutX !== originalX) throw new Error("Locked card moved");
                frame.placementLocked=false;
            }
            if (stage === 2) {
                if (frame.placementLocked) throw new Error("Header unlock click missed");
                dragHeader();
                if (frame.layoutX <= originalX) throw new Error("Relocated header cannot drag");
                if (frame.layoutWidth !== originalWidth) throw new Error("Dragging resized the card");
                console.log("RELOCATED_HEADER_INPUT_OK"); stop();
            }
            stage++;
        }
    }
""")
    assert "RELOCATED_HEADER_INPUT_OK" in run_quickshell(tmp_path, output)


def test_custom_corners_can_restore_a_regular_surface_after_shaped_preset(tmp_path):
    project = Project(widgets=[])
    card = place_widget(project, "clock")
    card.appearance = "ticket"
    card.cornerRadius = 12
    output = floating_desktop(generate(project, preview=True), """
    Timer {
        interval: 800; running: true
        onTriggered: {
            if (!frame.bespoke || surface.color.a!==0 || content.item.surfaceRadius!==12)
                throw new Error("Surface overrides did not reach the authored composition");
            frame.customRadius = -1;
            if (content.item.surfaceRadius!==-1) throw new Error("Inherit did not restore authored corners");
            console.log("CUSTOM_SHAPE_OVERRIDE_OK");
        }
    }
""")
    assert "CUSTOM_SHAPE_OVERRIDE_OK" in run_quickshell(tmp_path, output)


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(), reason="QtTest QML module needed")
@pytest.mark.parametrize("appearance", ["sidebar", "editorial", "cut-corner"])
def test_new_frame_compositions_do_not_block_task_input_and_save(tmp_path, appearance):
    project = Project(widgets=[])
    card = place_widget(project, "todos")
    card.appearance = appearance
    card.width, card.height = DESKTOP["todos"]["minWidth"], DESKTOP["todos"]["minHeight"]
    output = generate(project, preview=True)
    output["FaceTasks.qml"] = output["FaceTasks.qml"].replace("import QtQuick\n", "import QtQuick\nimport QtTest\n", 1)
    output["FaceTasks.qml"] = output["FaceTasks.qml"].replace("    id: root", """
    id: root
    TestEvent { id: pointer }
    function typeAndAddTask() {
        return pointer.mouseClick(input,input.width/2,input.height/2,Qt.LeftButton,Qt.NoModifier,10)
            && pointer.keyClickChar("a",Qt.NoModifier,10)
            && pointer.mouseClick(addButton,addButton.width/2,addButton.height/2,Qt.LeftButton,Qt.NoModifier,10);
    }
    function clickSave() {
        return pointer.mouseClick(saveButton,saveButton.width/2,saveButton.height/2,Qt.LeftButton,Qt.NoModifier,10);
    }
""", 1)
    output = floating_desktop(output, """
    function findFront(item) {
        if(item.typeAndAddTask!==undefined)return item;
        for(const child of item.children || []){const found=findFront(child);if(found)return found;}
        return null;
    }
    Timer {
        property int stage: 0
        interval: 600; running: true; repeat: true
        onTriggered: {
            const front=findFront(content.item);
            if (!front) throw new Error("Missing authored task editor");
            if (stage === 0 && !front.typeAndAddTask()) throw new Error("Task input was obstructed");
            if (stage === 1) {
                if (front.model.tasks.length !== 1 || front.model.tasks[0].text !== "a")
                    throw new Error("Task add failed in relocated content");
                if (!front.clickSave()) throw new Error("Task save was obstructed");
                console.log("COMPOSED_TASK_INPUT_OK"); stop();
            }
            stage++;
        }
    }
""")
    assert "COMPOSED_TASK_INPUT_OK" in run_quickshell(tmp_path, output)
    assert json.loads((tmp_path / "desktop-todos.json").read_text()) == [{"text": "a", "done": False}]
