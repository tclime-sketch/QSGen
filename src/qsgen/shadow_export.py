"""Export upstream components in their own QML namespace, without restyling.

The vendored tree stays byte-for-byte upstream. The generated copy redirects
helper commands and storage, and honours QSGen's preview playback permission.
"""
import json

from .shadow import SHADOW, SOURCE


def replace(source,old,new):
    if old not in source:
        raise ValueError(f"DarkShadowShell adapter is out of sync: {old}")
    return source.replace(old,new)


def adapt(name,source,preview):
    if name=="Sfx.qml":
        source=replace(source,'Quickshell.env("HOME") + "/.local/share/rice/sounds/sfx/"',
                       'Bridge.directory + "/sounds/sfx/"')
    if name=="Tr.qml":
        source=replace(source,'tr.home + "/.config/quickshell/rice-desktop/lang/"','Bridge.directory + "/lang/"')
    if name=="NotesWidget.qml":
        source=replace(source,'readonly property string file: Quickshell.env("HOME") + "/.config/rice/note.txt"',
                       'property string storeKey: "notes"\n    readonly property string file: Bridge.folder(storeKey) + "/note.txt"')
        source=replace(source,r'["bash", "-c", "cat \"$HOME/.config/rice/note.txt\" 2>/dev/null"]',
                       r'["bash", "-c", "cat \"$1\" 2>/dev/null", "_", file]')
        source=replace(source,r'\"$HOME/.config/rice\"',r'\"$2\"')
        source=replace(source,r'\"$HOME/.config/rice/note.txt\"", "_", edit.text]',
                       r'\"$2/note.txt\"", "_", edit.text, Bridge.folder(storeKey)]')
    if name=="TodoWidget.qml":
        source=replace(source,'readonly property string tool: Quickshell.env("HOME") + "/.local/bin/rice-todo"',
                       'property string storeKey: "todo"\n    readonly property var tool: Bridge.command("todo",storeKey)')
        source=replace(source,"[td.tool].concat","td.tool.concat")
        source=replace(source,'[td.tool, "list"]','td.tool.concat(["list"])')
        source=replace(source,'Quickshell.env("HOME") + "/.config/rice/todo.json"','Bridge.folder(td.storeKey) + "/.config/rice/todo.json"')
    if name=="BatteryWidget.qml":
        source=replace(source,r'["bash", "-c", "\"$HOME/.local/bin/rice-battery\""]','Bridge.command("battery")')
    for helper in ("cava","stats","weather","lyrics"):
        start=f'[Quickshell.env("HOME") + "/.local/bin/rice-{helper}"'
        if start not in source:
            continue
        args=""
        if helper=="weather":
            source=source.replace("Item {", 'Item {\n    property string qsPlace: ""\n    property string storeKey: "weather"',1)
            args=",storeKey,qsPlace"
        cmd=f'Bridge.command("{helper}"{args})'
        if start+"]" in source:
            source=replace(source,start+"]",cmd)
        else:
            source=replace(source,start+", ",cmd+".concat([")
            source="\n".join(line+")" if cmd+".concat([" in line else line for line in source.split("\n"))
    if preview and name=="Player.qml":
        source=replace(source,"if (p && p.can","if (p && Bridge.allowPlayback() && p.can")
    if preview and name=="MediaWidget.qml":
        source=replace(source,"onClicked: me.player.","onClicked: if (Bridge.allowPlayback()) me.player.")
    if preview and name=="FocusWidget.qml":
        source=replace(source,"Quickshell.execDetached(", "if (!Bridge.preview) Quickshell.execDetached(")
    if preview and name=="Sfx.qml":
        source=replace(source,"if (!loaded ||", "if (Bridge.preview || !loaded ||")
        source=replace(source,"const c = Qt.createComponent", "if (Bridge.preview) return\n        const c = Qt.createComponent")
    return source


def helper(name, source):
    """Keep the live desktop config read-only and scope new caches to the project."""
    if name=="bin/rice-cava":
        # Keep the real HOME for PulseAudio's cookie and the live FPS setting.
        return replace(source, "$HOME/.cache/rice", "$QS_CACHE")
    if name=="bin/rice-weather":
        source=replace(source,'"$HOME/.config/rice/region.json"','"$QS_SETTINGS/region.json"')
        # Place comes from a distinct argv/environment entry, never shell text.
        source=replace(source,'loc="$(weather_place)"','loc="${QS_PLACE:-$(weather_place)}"')
        source=replace(source,'CFG="$HOME/.config/rice/weather.json"','CFG="$QS_SETTINGS/weather.json"')
        # This is the lookup path only; do not migrate or write the user's config.
        return source[:source.index("save_place()")] + 'case "${1:-}" in\n' + source[source.index("  *)\n    loc="):]
    if name=="bin/rice-lyrics":
        # Missing preferences must not auto-enable a lookup because another
        # project setting previously populated the private cache.
        source=replace(source,'CFG = os.path.expanduser("~/.config/rice/lyrics.json")',
                       'CFG = os.path.join(os.environ["QS_SETTINGS"], "lyrics.json")')
        begin=source.index("def enabled():")
        end=source.index("def get(")
        source=source[:begin]+'''def enabled():
    mode = os.environ["QS_LYRICS"]
    if mode != "Shell setting":
        return mode == "LRCLIB"
    try:
        with open(CFG) as stream:
            return json.load(stream).get("enabled", False) is True
    except (OSError, ValueError, AttributeError):
        return False


'''+source[end:]
        # Metadata, even an artist named "on" or "off", is not a CLI command.
        begin=source.index('    if len(a) > 1 and a[1] in ("on", "off"):')
        end=source.index('    if len(a) < 3',begin)
        return source[:begin]+source[end:]
    return source


def export_shadow(env,context,cards):
    data={}
    directory=["module DarkShadowShell"]
    for name in json.loads(SOURCE.joinpath("source.json").read_text())["sha256"]:
        if name.endswith(".wav"):
            data[name]=SOURCE.joinpath(name).read_bytes()
            continue
        text=helper(name,SOURCE.joinpath(name).read_text())
        if name.endswith(".qml"):
            kind="singleton " if text.startswith("pragma Singleton") else ""
            directory.append(f"{kind}{name[:-4]} 1.0 {name}")
            text=adapt(name,text,context["preview"])
            if name=="WidgetWindow.qml" and context["project"].desktopAllowOverflow:
                # Opt-in signed placement clips at the output instead of
                # automatically moving this window back on screen.
                text=replace(text,"if (dragging || bw <= 0 || bh <= 0) return","return // QSGen: allow overflow")
        data[name]=text
    data["source.json"]=SOURCE.joinpath("source.json").read_text()
    data["Bridge.qml"]=env.get_template("ShadowBridge.qml.j2").render(**context)
    data["Widgets.qml"]=env.get_template("ShadowWidgets.qml.j2").render(**context,cards=cards,catalog=SHADOW)
    directory.extend(["singleton Bridge 1.0 Bridge.qml","Widgets 1.0 Widgets.qml"])
    data["qmldir"]="\n".join(directory)+"\n"
    return {"DarkShadowShell/"+name:text for name,text in data.items()}
