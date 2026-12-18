"""Preview-only placement bridge; original widget rendering remains unchanged."""
import json
import uuid

from .shadow import SHADOW, natural_size


def geometry(project):
    result = {}
    for card in project.desktopWidgets:
        if not card.enabled:
            continue
        value = dict(x=card.x,y=card.y,width=card.width,height=card.height,locked=card.locked)
        if card.id in SHADOW:
            w,h = natural_size(card)
            value["scale"] = min(card.width/w,card.height/h)
        result[card.key] = value
    return result


def structure(project):
    value = json.loads(project.to_json())
    for card in value["desktopWidgets"]:
        for key in ("x","y","width","height","locked"):
            card.pop(key,None)
    return value


def adapters(contents, project, token=None):
    token = token or uuid.uuid4().hex
    cards = [c for c in project.desktopWidgets if c.enabled and c.id not in SHADOW]
    key = "Desktop.qml"
    if key in contents:
        text = contents[key].replace("import Quickshell\n","import Quickshell\nimport Quickshell.Io\n",1)
        parts = text.split("    DesktopFrame {")
        for i in range(1,len(parts)):
            parts[i] = f"\n        id: editorCard{i}\n"+parts[i]
        text = "    DesktopFrame {".join(parts)
        refs = ",".join(json.dumps(c.key)+f":editorCard{i}" for i,c in enumerate(cards,1))
        bridge = """
    FileView {
        path: Quickshell.shellPath("editor-placement.json")
        watchChanges: true; preload: true; printErrors: false
        onFileChanged: reload()
        onLoaded: {
            const packet=JSON.parse(text());
            if (packet.token !== TOKEN) return;
            const frames=({REFS});
            for (const key of Object.keys(packet.cards || {})) {
                const frame=frames[key], g=packet.cards[key];
                if (!frame) continue;
                frame.layoutWidth=g.width; frame.layoutHeight=g.height;
                frame.layoutX=g.x; frame.layoutY=g.y; frame.placementLocked=g.locked;
            }
        }
    }
""".replace("TOKEN",json.dumps(token)).replace("REFS",refs)
        contents[key] = text.rsplit("}",1)[0]+bridge+"}\n"
    cards = [c for c in project.desktopWidgets if c.enabled and c.id in SHADOW]
    key = "DarkShadowShell/Widgets.qml"
    if key in contents:
        refs = ",".join(json.dumps(c.key)+f":win{i}" for i,c in enumerate(cards,1))
        bridge = """
    FileView {
        path: Quickshell.shellPath("editor-placement.json")
        watchChanges: true; preload: true; printErrors: false
        onFileChanged: reload()
        onLoaded: {
            const packet=JSON.parse(text());
            if (packet.token !== TOKEN) return;
            const frames=({REFS});
            for (const key of Object.keys(packet.cards || {})) {
                const frame=frames[key], g=packet.cards[key];
                if (!frame) continue;
                frame.sc=g.scale; frame.fw=g.width; frame.fh=g.height;
                frame.px=g.x; frame.py=g.y;
            }
        }
    }
""".replace("TOKEN",json.dumps(token)).replace("REFS",refs)
        contents[key] = contents[key].rsplit("}",1)[0]+bridge+"}\n"
    contents["editor-placement.json"] = json.dumps(dict(token=token,cards=geometry(project)))
    return token
