import json

import pytest
from PySide6.QtGui import QImage
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.generator import generate
from qsgen.model import DESKTOP, Project
from qsgen.themes import use_theme


@pytest.mark.parametrize("layout", ["classic", "mirror", "dots"])
@pytest.mark.parametrize("light_minimum", [False, True])
def test_wave_only_for_every_appearance_even_with_surface_overrides(tmp_path, layout, light_minimum):
    project = Project(widgets=[], motion="Off")
    card = place_widget(project, "visualizer")
    card.props["captureAudio"] = False
    card.style = layout
    if light_minimum:
        use_theme(project, "paper")
    output = generate(project, preview=True)
    sample = ";".join(str(value) for value in [5, 12, 28, 50, 76, 90, 74, 44, 20, 14, 30, 56,
                                                82, 96, 78, 50, 22, 10, 18, 40, 64, 48, 24, 8])
    output["WidgetVisualizer.qml"] = output["WidgetVisualizer.qml"].replace(
        "Component.onCompleted: { ready=true; displayLevels=levels.slice(); }",
        "Component.onCompleted: { ready=true; acceptFrame("+json.dumps(sample)+"); }",
    )
    shell = ["import QtQuick", "import Quickshell", "ShellRoot {"]
    for appearance in ["global", *DESKTOP_APPEARANCES]:
        shell.append(f"""
    DesktopFrame {{
        widgetId: "visualizer"
        cardTitle: "Must not appear"
        appearanceName: {json.dumps(appearance)}
        initialWidth: {DESKTOP["visualizer"]["minWidth" if light_minimum else "width"]}
        initialHeight: {DESKTOP["visualizer"]["minHeight" if light_minimum else "height"]}
        customBackground: "#ff0000"; customBorder: "#00ff00"
        customRadius: 40; customBorderWidth: 12; customOpacity: 100
        bodyComponent: Component {{ DesktopVisualizer {{}} }}
    }}
""")
    output["shell.qml"] = "\n".join(shell)+"\n}"
    output = floating_desktop(output, """
    function checkNoChrome(item) {
        if (!item.visible) return;
        if (item.font && item.text) throw new Error("Visible text on wave");
        if (item.children) for (const child of item.children) checkNoChrome(child);
    }
    Timer {
        interval: 1000; running: true
        onTriggered: {
            if (!frame.frameless || header.visible || surface.border.width!==0 || surface.color.a!==0)
                throw new Error("Wave frame has chrome");
            if (inputRegion.item!==null || inputRegion.width!==0 || inputRegion.height!==0)
                throw new Error("Wave is not click-through");
            if (content.x!==0 || content.y!==0 || content.width!==frame.width || content.height!==frame.height)
                throw new Error("Wave retained card padding");
            checkNoChrome(surface);
            surface.grabToImage(result => {
                if (result.saveToFile(OUTPUT+frame.appearanceName+".png")) console.log("WAVE:"+frame.appearanceName);
            });
        }
    }
""".replace("OUTPUT", json.dumps(str(tmp_path)+"/")))
    log = run_quickshell(tmp_path, output)
    assert "Error:" not in log, log
    for appearance in ["global", *DESKTOP_APPEARANCES]:
        assert "WAVE:"+appearance in log, log
        image = QImage(str(tmp_path / (appearance+".png")))
        assert not image.isNull()
        assert all(image.pixelColor(x, 0).alpha() == image.pixelColor(x, image.height()-1).alpha() == 0
                   for x in range(image.width()))
        assert all(image.pixelColor(0, y).alpha() == image.pixelColor(image.width()-1, y).alpha() == 0
                   for y in range(image.height()))
        filled = sum(image.pixelColor(x, y).alpha()>0 for y in range(image.height()) for x in range(image.width()))
        # A soft halo/ribbon is still wave geometry, not an opaque card.
        assert 10 < filled < image.width()*image.height()*.5


def test_smoothing_settles_and_audio_off_clears_the_wave(tmp_path):
    project = Project(widgets=[], motion="Calm")
    place_widget(project, "visualizer").props["captureAudio"] = False
    output = floating_desktop(generate(project, preview=True), """
    Timer {
        id: continuousInput
        interval: 16; repeat: true; running: false
        onTriggered: content.item.acceptFrame(Array(24).fill(100).join(";"))
    }
    Timer {
        property int stage: 0
        interval: 300; repeat: true; running: true
        onTriggered: {
            const body=content.item;
            if (stage===0) {
                body.acceptFrame(Array(24).fill(100).join(";"));
                continuousInput.start();
                if (body.displayLevels.some(v => v!==0)) throw new Error("Smoothing jumped to target");
            }
            if (stage===1 && !body.displayLevels.every(v => v>0 && v<1))
                throw new Error("Smoothing did not interpolate real levels");
            if (stage===3) {
                continuousInput.stop();
                body.acceptFrame(Array(24).fill(0).join(";"));
            }
            if (stage===6 && !body.displayLevels.every(v => v===0))
                throw new Error("Silence did not settle to baseline");
            if (stage===7) { console.log("WAVE_SMOOTHING_OK"); stop(); }
            stage++;
        }
    }
""")
    assert "WAVE_SMOOTHING_OK" in run_quickshell(tmp_path, output)
