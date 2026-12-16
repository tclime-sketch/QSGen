import json
import re
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QCheckBox, QComboBox
from test_quickshell_runtime import floating_desktop, run_quickshell

from qsgen.desktop import place_widget
from qsgen.generator import generate
from qsgen.model import DESKTOP, WIDGETS, DesktopWidget, Project, Widget
from qsgen.themes import LAYOUTS, use_layout
from qsgen.ui.window import MainWindow


def test_three_slots_per_role_roundtrip_and_keep_identity():
    project=Project(widgets=[])
    for slot,style,appearance in [(1,"Inherit","square"),(2,"Filled","soft-square"),(3,"Outline","tide-quay")]:
        for role in WIDGETS:
            project.widgets.append(Widget(role,"left",instance=slot,itemStyle=style))
        for role in DESKTOP:
            place_widget(project,role,instance=slot).appearance=appearance
    restored=Project.from_json(project.to_json())
    assert restored==project
    output=generate(project)
    for card in project.desktopWidgets:
        body="Desktop"+WIDGETS[card.id]["component"][6:]+card.suffix
        assert f'{body} {{}}' in output["Desktop.qml"]
        assert f'cardAppearance: "{card.appearance}"' in output[body+".qml"]
    for item in project.widgets:
        assert output["Bar.qml"].count(f"id: {item.key}Item\n")==1
    use_layout(restored,next(iter(LAYOUTS)))
    assert {w.key for w in restored.widgets}=={w.key for w in project.widgets}
    assert all(not w.enabled for w in restored.widgets if w.instance>1)
    for slot in (False,0,4,"2"):
        with pytest.raises(ValueError):
            Widget("clock","left",instance=slot)
        with pytest.raises(ValueError):
            DesktopWidget("clock",instance=slot)
    with pytest.raises(ValueError):
        Project(desktopWidgets=[DesktopWidget("notes",instance=2),DesktopWidget("notes",instance=2)]).validate()


def test_editor_copy_selection_and_independent_styles(qt_application_lifetime):
    window=MainWindow()
    try:
        window.show()
        window.move_widget("media","left",0)
        window.findChild(QCheckBox,"preview-playback").click()
        assert window.preview.playback
        for _ in range(2):
            window.findChild(QAbstractButton,"add-widget-copy").click()
        assert not window.findChild(QAbstractButton,"add-widget-copy").isEnabled()
        window.move_widget("media_2","right",0)
        window.findChild(QComboBox,"bar-item-style").setCurrentText("Tonal")
        window.set_prop("preferredPlayer","Spotify")
        assert window.property_widget("media_2").props["preferredPlayer"]=="Spotify"
        assert not window.property_widget("media").props["preferredPlayer"]
        assert window.property_widget("media_2").itemStyle=="Tonal"
        window.workspace.setCurrentIndex(1)
        window.place_desktop("clock")
        library=window.desktop_library
        for style in ("soft-square","tide-dahlia"):
            library.tree.setCurrentItem(library.styles["clock",style])
            library.copy_button.click()
        assert window.selected=="clock_3" and not library.copy_button.isEnabled()
        first,second,third=window.project.desktopWidgets
        assert [w.appearance for w in (first,second,third)]==["square","soft-square","tide-dahlia"]
        assert len({(w.x,w.y) for w in (first,second,third)})==3
        QTest.qWait(120)
        rect=next(rect for rect,key in window.desktop_canvas.regions if key=="clock_2")
        QTest.mouseClick(window.desktop_canvas,Qt.LeftButton,pos=rect.center().toPoint())
        assert window.selected=="clock_2"
        library.tree.setCurrentItem(library.styles["clock","tide-bellflower"])
        library.add.click()
        assert second.appearance=="tide-bellflower" and first.appearance=="square"
        window.set_card_appearance("clock_2","cardOpacity",64)
        window.lock_desktop("clock_2",True)
        assert first.cardOpacity==-1 and not first.locked and second.locked
        window.set_enabled("clock_2",False)
        assert first.enabled and not second.enabled and third.enabled
        window.undo_project()
        assert window.property_widget("desktop:clock_2").enabled
        assert window.property_widget("desktop:clock_2").cardOpacity==64
        window.redo_project()
        assert not window.property_widget("desktop:clock_2").enabled
    finally:
        window.saved_snapshot=window.project.to_json()
        window.close()


def test_three_actual_notes_keep_separate_data_and_placement(tmp_path):
    project=Project(widgets=[],motion="Off")
    for slot,appearance in enumerate(("square","soft-square","tide-quay"),1):
        place_widget(project,"notes",instance=slot).appearance=appearance
    output=floating_desktop(generate(project,preview=True),"""
    Timer {
        running:true; interval:1000
        onTriggered:{
            const note=content.item.children.find(c=>c.noteText!==undefined);
            if(!note || !note.canSave)throw new Error("Missing writable note");
            note.noteText="Text for "+frame.instanceKey;
            note.saveNote();
            frame.savePlacement();
        }
    }
""")
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log,log
    for card in project.desktopWidgets:
        assert json.loads((tmp_path/f"desktop-{card.key}.json").read_text())=="Text for "+card.key
        placement=json.loads((tmp_path/f"desktop-layout-{card.key}.json").read_text())
        assert placement["width"]==card.width


@pytest.mark.skipif(not Path("/usr/lib/qt6/qml/QtTest/qmldir").is_file(),reason="QtTest needed for pointer checks")
@pytest.mark.parametrize("preview,playback",[(False,False),(True,False),(True,True)])
def test_real_transport_buttons_target_active_player(tmp_path,preview,playback):
    project=Project(widgets=[Widget("media","left",instance=2,itemStyle="Outline")],motion="Off")
    place_widget(project,"media",instance=2)
    place_widget(project,"lyrics",instance=3).props["source"]="Off"
    output=generate(project,preview=preview,preview_playback=playback)
    # Inject two players through the real selection binding. Keep the actual
    # generated components, button handlers, preview gates and desktop frames.
    for name in ("WidgetMedia.qml","WidgetLyrics.qml"):
        output[name]=output[name].replace("Mpris.players.values","[browser,stream]").replace("    id: root","""
    id: root
    property alias selectedStream: stream
    QtObject {
        id: browser
        property string identity: "Browser"
        property bool isPlaying: false
        property bool canControl: false
    }
    QtObject {
        id: stream
        property string identity: "Spotify"
        property string trackTitle: "Sample"
        property string trackAlbum: ""
        property string trackArtist: "Test"
        property bool isPlaying: true
        property bool canControl: true
        property bool canPlay: true
        property bool canPause: true
        property bool canTogglePlaying: false
        property bool canGoNext: true
        property bool canGoPrevious: true
        property real position: 0
        property real length: 60
        property string events: ""
        function previous(){events+="prev,";}
        function next(){events+="next,";}
        function play(){events+="play,";isPlaying=true;}
        function pause(){events+="pause,";isPlaying=false;}
    }
""",1)
    check="""
    TestEvent { id: pointer }
    function find(item,name) {
        if(item.objectName===name)return item;
        for(const child of item.children || []){
            const result=find(child,name);
            if(result)return result;
        }
        return null;
    }
    Timer {
        running:true;interval:900
        onTriggered:{
            const view=VIEW, backend=BACKEND;
            if(backend.player!==backend.selectedStream)throw new Error("Stopped player selected");
            const actions=["play","play","previous","next"];
            for(const action of actions){
                const button=find(view,"PREFIX"+action);
                if(!button || !button.visible)throw new Error("Missing "+action);
                pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton,Qt.NoModifier,10);
            }
            const expected=ALLOWED ? "pause,play,prev,next," : "";
            if(backend.selectedStream.events!==expected)throw new Error("Wrong actions: "+backend.selectedStream.events);
            backend.preferredPlayer="bRowSer";
            if(backend.player.identity!=="Browser")throw new Error("Player override ignored");
            console.log("TRANSPORT_OK:"+KEY);
        }
    }
""".replace("ALLOWED",json.dumps(not preview or playback))
    desktop=check.replace("VIEW","content.item").replace("BACKEND","view.children.find(c=>c.selectedStream)").replace("KEY","frame.instanceKey").replace("PREFIX","face-action-")
    output["DesktopFrame.qml"]=floating_desktop(output.copy(),desktop)["DesktopFrame.qml"].replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1)
    bar=re.sub(r"    anchors \{[^}]*\}\n","",output["Bar.qml"],count=1)
    bar=re.sub(r"    margins\.\w+:.*\n","",bar).replace("PanelWindow {","FloatingWindow {\n    implicitWidth: 960",1)
    check=check.replace("VIEW","media_2Item").replace("BACKEND","view").replace("KEY",'"bar"').replace("PREFIX","media-")
    output["Bar.qml"]=bar.rsplit("}",1)[0].replace("import QtQuick\n","import QtQuick\nimport QtTest\n",1)+check+"}\n"
    log=run_quickshell(tmp_path,output)
    assert "Error:" not in log and log.count("TRANSPORT_OK:")==3,log
