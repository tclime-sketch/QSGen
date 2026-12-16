import json
import re

import pytest
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.generator import generate
from qsgen.model import DESKTOP, Project, Widget


def test_typography_and_card_overrides_roundtrip_and_legacy_defaults():
    project = Project(font="Monospace", fontSize=19)
    project.widgets[0].props.update(fontFamily="Serif", fontSize=23, textStyle="Bold", italic=True, letterSpacing=2, showIcon=False)
    card = place_widget(project, "notes")
    card.backgroundColor = "#80112233"
    card.borderColor = "#eeaabb"
    card.cornerRadius = 0
    card.cardOpacity = 72
    card.cardBorderWidth = 3
    restored = Project.from_json(project.to_json())
    assert restored.to_json() == project.to_json()
    data = json.loads(Project().to_json())
    data.pop("fontSize")
    for widget in data["widgets"]:
        widget["props"] = {"fontSize": 17}
    old = Project.from_json(json.dumps(data))
    assert old.fontSize == 14
    assert all(w.props["fontSize"] == 17 and w.props["fontFamily"] == "" for w in old.widgets)


@pytest.mark.parametrize("props", [
    {"italic": 1}, {"showIcon": "false"}, {"symbolSize": 100}, {"textStyle": "unknown"},
    {"fontFamily": []}, {"letterSpacing": -1},
])
def test_invalid_typography_is_rejected(props):
    with pytest.raises(ValueError):
        Widget("clock", "center", props=props)


@pytest.mark.parametrize("key,value", [
    ("backgroundColor", "red"), ("borderColor", "#ab"), ("cornerRadius", -2),
    ("cardOpacity", 101), ("cardBorderWidth", True),
])
def test_invalid_card_overrides_are_rejected(key, value):
    project = Project()
    card = place_widget(project, "notes")
    setattr(card, key, value)
    with pytest.raises(ValueError):
        project.to_json()


def test_generated_bar_uses_actual_font_and_inherited_size(tmp_path):
    custom = Widget("clock", "center", props={
        "fontFamily": "Monospace", "fontSize": 23, "textStyle": "Bold",
        "italic": True, "letterSpacing": 2, "showIcon": False,
    })
    project = Project(font="Serif", fontSize=19, widgets=[custom, Widget("battery", "right")])
    output = generate(project)
    source = output["Bar.qml"].replace("PanelWindow {", "FloatingWindow {\n    implicitWidth: 1280", 1)
    source = re.sub(r"    anchors \{[^}]*\}\n", "", source, count=1)
    source = re.sub(r"    margins\.\w+:.*\n", "", source)
    output["WidgetBase.qml"] = output["WidgetBase.qml"].replace("id: caption\n", 'id: caption\n        objectName: "caption"\n')
    body, tail = source.rsplit("}", 1)
    output["Bar.qml"] = body + """
    Timer {
        interval: 600; running: true
        onTriggered: {
            const customClock=clockItem,inheritedBattery=batteryItem;
            const text = customClock.children.find(c => c.objectName === "caption");
            if (!text || text.font.family !== "Monospace" || text.font.pixelSize !== 23
                || !text.font.italic || text.font.weight !== Font.Bold || text.font.letterSpacing !== 2)
                throw new Error("Custom typography did not reach actual caption");
            if (customClock.symbolWidth !== 0) throw new Error("Hidden icon leaves a gap");
            const inherited = inheritedBattery.children.find(c => c.objectName === "caption");
            if (inherited.font.family !== "Serif" || inherited.font.pixelSize !== 19)
                throw new Error("Global typography did not reach caption");
            console.log("TYPOGRAPHY_RENDERED");
        }
    }
}
""" + tail
    assert "TYPOGRAPHY_RENDERED" in run_quickshell(tmp_path, output)


def test_all_desktop_bodies_render_custom_typography_and_surfaces(tmp_path):
    from PySide6.QtGui import QImage

    project = Project(widgets=[])
    for key in DESKTOP:
        card = place_widget(project, key)
        card.props.update(fontFamily="Monospace", fontSize=20, textStyle="Bold", italic=True, letterSpacing=1)
        card.backgroundColor = "#213045"
        card.borderColor = "#edb1c7"
        card.cornerRadius = 8
        card.cardOpacity = 80
        card.cardBorderWidth = 3
        if key == "notes":
            card.props["initialText"] = "Customized notes"
        elif key == "todos":
            card.props["initialTasks"] = "Customized task"
    output = floating_desktop(generate(project), """
    function hasStyledText(item) {
        if (item.visible && item.font && item.font.family === "Monospace"
            && item.font.italic && item.font.weight === Font.Bold && item.font.pixelSize > 0) return true;
        return item.children && Array.from(item.children).some(child => hasStyledText(child));
    }
    Timer {
        interval: 900; running: true
        onTriggered: {
            if (frame.frameless ? surface.border.width!==0 || surface.color.a!==0
                : content.item.surfaceRadius !== 8 || content.item.surfaceBorderWidth !== 3
                    || content.item.surfaceOpacity !== 80 || content.item.surfaceBackground !== "#213045")
                throw new Error("Card surface override not rendered");
            if (!frame.frameless && !hasStyledText(content.item)) throw new Error("Typography missing for " + frame.widgetId);
            surface.grabToImage(result => {
                if (result.saveToFile(OUTPUT + frame.widgetId + ".png")) console.log("CUSTOM_CARD:" + frame.widgetId);
            });
        }
    }
""".replace("OUTPUT", json.dumps(str(tmp_path) + "/")))
    log = run_quickshell(tmp_path, output)
    for key in DESKTOP:
        assert f"CUSTOM_CARD:{key}" in log, log
        assert not QImage(str(tmp_path / (key + ".png"))).isNull()


def test_large_font_utility_buttons_grow_to_fit_text(tmp_path):
    output = generate(Project(widgets=[Widget("session", "right")]), preview=True)
    output["WidgetSession.qml"] = output["WidgetSession.qml"].replace(
        '            text: "Confirm action"', '            id: confirmButton\n            text: "Confirm action"', 1,
    ).replace("    panelContent: [", """
    function checkLargeFont() {
        if (confirmButton.font.pixelSize !== 48 || !confirmButton.font.italic
            || confirmButton.height < confirmButton.contentItem.implicitHeight)
            throw new Error("Large utility button text is clipped");
        console.log("LARGE_FONT_BUTTON_OK");
    }
    panelContent: [
""", 1)
    output["shell.qml"] = """
import QtQuick
import Quickshell
ShellRoot {
    WidgetSession { id: session; fontSize: 48; italic: true }
    Timer { interval: 600; running: true; onTriggered: session.checkLargeFont() }
}
"""
    assert "LARGE_FONT_BUTTON_OK" in run_quickshell(tmp_path, output)
