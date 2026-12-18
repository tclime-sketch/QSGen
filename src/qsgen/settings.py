"""Adapt DarkShadowShell's Settings UI to a private, validated QSGen draft."""
import copy
import json
from importlib.resources import files

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from . import __version__
from .caelestia import BAR_KEYS, configuration_files
from .caelestia_runtime import ready
from .desktop import clamp_geometry, place_widget, resize_desktop, visualizer_edge
from .model import DESKTOP_SPECS, INSTANCE_SLOTS, PRESET, WIDGETS, Project, validate_value
from .preferences import DEFAULTS
from .settings_fields import (
    KEYS,
    PAGES,
    global_values,
    make_widget,
    presets,
    widget_catalog,
    widget_fields,
    widget_values,
)
from .shadow import SHADOW, natural_size
from .shadow_export import replace

SOURCE = files("qsgen").joinpath("ShadowSettings")
LOGO = files("qsgen").joinpath("assets/qsgen.svg")
SURFACES = {"bar": ("widgets", WIDGETS), "desktop": ("desktopWidgets", DESKTOP_SPECS)}


def check_conflict(key, current, previous, value):
    if current != previous and current != value:
        raise ValueError(f"{key} was also edited in QSGen. Reopen Settings to review it.")


def edit_widget(candidate, original, surface, key, edits):
    attr, roles = SURFACES[surface]
    role, _, suffix = key.partition("_")
    slot = next((i for i in INSTANCE_SLOTS if suffix == str(i)), 1)
    if role not in roles or key != make_widget(surface, role, slot).key:
        raise ValueError("Invalid widget copy")
    fields = widget_fields(surface, role)
    if edits.keys() - fields.keys():
        raise ValueError(f"Unknown settings for {key}")
    widgets = getattr(candidate, attr)
    current = next((w for w in widgets if w.key == key), None)
    old = next((w for w in getattr(original, attr) if w.key == key), None)
    if (current is None) != (old is None):
        raise ValueError(f"{key} was also edited in QSGen. Reopen Settings to review it.")
    if current is None:
        if surface == "bar":
            current = make_widget(surface, role, slot)
            widgets.append(current)
        else:
            current = place_widget(candidate, role, instance=slot)
            current.enabled = False
            if role not in SHADOW:
                current.appearance = "nocturne"
    before = widget_values(current, fields)
    previous = widget_values(old, fields) if old else before
    for k, value in edits.items():
        validate_value(value, fields[k], k)
        check_conflict(key+" · "+k, before[k], previous[k], value)
    geometry = edits.keys() & {"x", "y", "width", "height"}
    if geometry and before["locked"] and edits.get("locked", True):
        raise ValueError(f"Unlock {key} before editing its placement")
    if role == "dssClock":
        scale = current.width / natural_size(current)[0]
    for k, value in edits.items():
        if k.startswith("prop."):
            current.props[k[5:]] = value
        else:
            setattr(current, k, value)
    if surface == "bar":
        return
    x, y, width, height = current.x, current.y, current.width, current.height
    if role in SHADOW and role != "dssVisualizer":
        w, h = natural_size(current)
        if "width" in edits and "height" not in edits:
            height = round(width*h/w)
        elif "height" in edits and "width" not in edits:
            width = round(height*w/h)
        elif role == "dssClock" and "prop.variant" in edits and not current.locked and not geometry:
            width, height = round(w*scale), round(h*scale)
        elif not geometry:
            return
    elif role == "dssVisualizer" and "prop.edge" in edits and not current.locked and not geometry:
        x, y, width, height = visualizer_edge(candidate, current)
    elif not geometry:
        return
    current.x, current.y, current.width, current.height = clamp_geometry(candidate, current, x, y, width, height)


def merge_settings(project, original, changes):
    """Rebase only edited fields; reject stale or unrecognized paths atomically."""
    if not isinstance(changes, dict):
        raise ValueError("Invalid Settings result")
    candidate = copy.deepcopy(project)
    grouped = {}
    for key, value in changes.items():
        group, _, subkey = key.partition(".")
        if key in ("caelestiaConfig", "caelestiaTokens", "caelestiaState"):
            check_conflict(key, getattr(project, key), getattr(original, key), value)
            setattr(candidate, key, copy.deepcopy(value))
        elif key in KEYS:
            check_conflict(key, getattr(project, key), getattr(original, key), value)
            setattr(candidate, key, value)
        elif group == "colors" and subkey in PRESET:
            check_conflict(key, project.colors[subkey], original.colors[subkey], value)
            candidate.colors[subkey] = value
        elif group in SURFACES:
            identifier, _, setting = subkey.partition(".")
            grouped.setdefault((group, identifier), {})[setting] = value
        elif key != "barOrder":
            raise ValueError("Unknown QSGen setting: "+key)
    if changes.get("shellMode") == "Caelestia" and "compositor" not in changes:
        candidate.compositor = "Hyprland"
    resize = bool({"desktopWidth", "desktopHeight", "desktopAllowOverflow"} & changes.keys())
    # Validate project fields before geometry math, but don't clamp existing
    # cards yet: their original values are still needed for conflict checks.
    if resize:
        cards, candidate.desktopWidgets = candidate.desktopWidgets, []
        candidate.validate()
        candidate.desktopWidgets = cards
    else:
        candidate.validate()
    for (surface, key), edits in grouped.items():
        if candidate.shellMode == "Caelestia" and surface == "bar":
            raise ValueError("The bar is owned by Caelestia in this mode")
        edit_widget(candidate, original, surface, key, edits)
    if candidate.shellMode == "Caelestia":
        if changes.keys() & BAR_KEYS or "barOrder" in changes:
            raise ValueError("The bar is owned by Caelestia in this mode")
    if resize:
        resize_desktop(candidate, candidate.desktopWidth, candidate.desktopHeight)
    if "barOrder" in changes:
        order = changes["barOrder"]
        allowed = {role+("" if i == 1 else f"_{i}") for role in WIDGETS for i in INSTANCE_SLOTS}
        if (not isinstance(order, list) or not all(isinstance(k, str) for k in order)
                or set(order) != allowed or len(order) != len(allowed)):
            raise ValueError("Invalid bar widget order")
        if [w.key for w in project.widgets] != [w.key for w in original.widgets]:
            raise ValueError("Bar order was also edited in QSGen. Reopen Settings to review it.")
        candidate.widgets.sort(key=lambda w: order.index(w.key))
    candidate.validate()
    return candidate


def section(text, start, end):
    begin = text.index(start)
    return text[begin:text.index(end, begin)]


def cut(text, start, end, substitute=""):
    return replace(text, section(text, start, end), substitute)


def source(name):
    return SOURCE.joinpath(name).read_text(encoding="utf-8")


def branding():
    return {
        "qsgen.svg": LOGO.read_text(),
        "LICENSE": files("qsgen").joinpath("DarkShadowShell/LICENSE").read_text(),
        "source.json": source("source.json"),
        "MoonLogo.qml": """import QtQuick
Item {
    property real size: 128
    property bool running: true
    width: size; height: size
    Image {
        anchors.centerIn: parent
        width: parent.width * .78; height: width
        source: "qsgen.svg"; sourceSize.width: 384; smooth: true; mipmap: true
        Accessible.name: "QSGen"
    }
}
""",
    }


def project_settings(project, *, preferences=None, preview=False, playback=False, selected=None):
    """Existing Settings chrome, with the original Nexus bodies when available."""
    widgets = ("Blob Btn Fonts I18n Icon M3 PageScroll PageSlot Prefs SectionTitle "
               "Seg SegRow SettingRow Slide StarField T Tog WheelScroll")
    out = {name+".qml": source(name+".qml") for name in widgets.split()}
    out.update(branding())
    out.update(configuration_files(project))
    caelestia_ready = ready()
    if caelestia_ready:
        from .caelestia_export import export_modules
        out.update(export_modules())
        out["CaelestiaSettings.qml"] = files("qsgen").joinpath("templates/CaelestiaSettings.qml.j2").read_text()
    out["I18nData.qml"] = "pragma Singleton\nimport Quickshell\nSingleton { readonly property var d: ({}) }\n"
    out["Prefs.qml"] = out["Prefs.qml"].split("    function save(")[0] + "    function save(k,v) {}\n}\n"
    out["Sfx.qml"] = "pragma Singleton\nimport Quickshell\nSingleton { function play(key) {} }\n"
    out["M3.qml"] = cut(out["M3.qml"], "    FileView {", "    function rgb(")
    out["Fonts.qml"] = out["Fonts.qml"].split("    function apply(")[0] + "}\n"
    main = source("shell.qml")
    home = source("HomePage.qml")
    header = section(main, "import Quickshell", "    // While the size changes")
    nav = section(main, "    // the navigation rail:", "    // the tour:")
    nav += section(main, "    function railOf(", "    Component.onCompleted: { openFor(page)")
    search = section(main, "    // pages are made", "    readonly property string presetTool:")
    search = replace(search, "? itemAt(slot,", "? win.itemAt(slot,")
    search = replace(search, "            walk(sl, [])", """            if (sl.idx === 9 || sl.idx === 10)
                win.indexWidgets(out, sl.idx)
            else walk(sl, [])""")
    search = replace(search, "        page = r.page", """        if (r.widget) win.pick(r.page, r.widget)
        page = r.page""")
    search = replace(search, "jumpTo.path = r.path;", "jumpTo.path = r.path; jumpTo.field = r.field || '';")
    search = replace(search, "        property int pg: -1", '        property string field: ""\n        property int pg: -1')
    search = replace(search, "const it = slot && jumpTo.path ?", "const it = jumpTo.field ? win.findField(slot, jumpTo.field) : slot && jumpTo.path ?")
    body = section(main, "    Rectangle {\n        id: card", "        // you: your picture")
    body += """        MoonLogo {
            size: 62; x: (win.railW - width) / 2; y: 12
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.page = 0 }
        }
"""
    body += section(main, "        Flickable {\n            id: navFlick", "        // Expressive or Standard motion")
    body = replace(body, "motionSeg.x", "commit.x")
    tabs = section(main, "        // ---------- search anything", "            PageSlot { nav: win; idx: 0;")
    tabs = replace(tabs, "height: pane.y + pane.height - y - 8", "height: pane.y + pane.height - y - 58")
    results = section(main, "        // results: the setting", "        // ---------- your profile picture")
    hero = section(home, "            // ---------- hello:", "                    T { text: I18n.t(\"WELCOME BACK\")")
    env = Environment(loader=FileSystemLoader(str(files("qsgen").joinpath("templates"))),
                      undefined=StrictUndefined, autoescape=False, trim_blocks=True, lstrip_blocks=True)
    env.filters["qml"] = json.dumps
    defaults = global_values(Project()) | DEFAULTS | {"preview": False, "playback": False}
    initial = global_values(project) | (preferences or DEFAULTS) | {
        "preview": preview, "playback": playback,
        "caelestiaConfig": project.caelestiaConfig, "caelestiaTokens": project.caelestiaTokens,
        "caelestiaState": project.caelestiaState,
    }
    catalog = widget_catalog(project, initial)
    for name in ("SettingField.qml", "WidgetSettings.qml", "SettingsChoice.qml"):
        out[name] = env.get_template(name+".j2").render()
    out["shell.qml"] = env.get_template("ProjectSettings.qml.j2").render(
        header=header.replace("Rice Settings", "QSGen Settings"), nav=nav, search=search, body=body,
        tabs=tabs, results=results, hero=hero, rows=PAGES, version=__version__, initial=initial,
        defaults=defaults, catalog=catalog, presets=presets(), selected=selected,
        caelestia_ready=caelestia_ready,
        bar_keys=sorted(BAR_KEYS),
    )
    return out
