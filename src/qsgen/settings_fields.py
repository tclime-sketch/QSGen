"""Controls shared by the Settings UI and its project patch validator."""
from functools import lru_cache

from .bar_design import BAR_COMPOSITIONS, BAR_PRESET_ORDER, BAR_SHAPES
from .desktop_styles import DESKTOP_STYLES
from .faces import WIDGET_FACES
from .hct import SCHEMES
from .intrinsic_motion import MOTION_PATTERNS
from .material import material_bar_values
from .model import (
    COMPOSITORS,
    DESKTOP_SPECS,
    INSTANCE_SLOTS,
    ITEM_STYLES,
    PRESET,
    PULSE_INPUTS,
    PULSE_STYLES,
    SCHEMA,
    WIDGETS,
    ZONES,
    DesktopWidget,
    Widget,
    properties,
)
from .preferences import DEFAULTS, SHORTCUTS
from .shadow import SHADOW
from .themes import BAR_STYLES, LAYOUTS, THEMES


def field(key, label, kind="string", desc="", **options):
    return dict(key=key, label=label, type=kind, desc=desc, **options)


def toggle(key, label, desc=""):
    return field(key, label, "boolean", desc)


def choice(key, label, values, desc=""):
    labels = list(values.values()) if isinstance(values, dict) else list(values)
    return field(key, label, "enum", desc, choices=list(values), labels=labels)


def number(key, label, low, high, unit=" px", desc=""):
    return field(key, label, "integer", desc, min=low, max=high, unit=unit)


PAGES = {
    "Appearance": [
        choice("materialTone", "Color mode", ("Auto", "Light", "Dark"), "Editor, bar and desktop"),
        choice("materialScheme", "Dynamic color scheme", SCHEMES),
        toggle("materialUsePalette", "Use the palette accent", "Generate Material colors from the theme"),
        field("materialSeed", "Custom Material seed", "color", "Enter #RRGGBB to use a custom accent"),
        number("materialRoundness", "Panel corners", 16, 48),
        field("font", "Font family", "font"),
        number("fontSize", "Text size", 8, 48, desc="Default bar typography"),
    ],
    "Desktop": [
        choice("desktopStyle", "Card surface", ("Soft", "Glass", "Outline")),
        number("desktopRadius", "Corner radius", 12, 40),
        number("desktopOpacity", "Opacity", 25, 100, "%"),
        number("desktopPadding", "Inner padding", 12, 40),
        choice("desktopDensity", "Density", ("Compact", "Comfortable")),
        toggle("desktopHoverAccent", "Hover highlights"),
        toggle("desktopAllowOverflow", "Allow cards beyond the screen", "Turn off to fit cards onto the output"),
        number("desktopGridSize", "Placement grid", 1, 128, desc="Snap distance in the editor"),
        number("resizeHandleSize", "Resize handles", 6, 20, desc="Editor only"),
        choice("darkShadowLyrics", "DarkShadow lyrics", ("Shell setting", "LRCLIB", "Off"),
               "LRCLIB sends track and artist online"),
    ],
    "Bar layout": [
        choice("position", "Bar position", ("top", "bottom")),
        number("height", "Height", 24, 120),
        number("barWidthPercent", "Width", 20, 100, "%"),
        choice("barAlignment", "Alignment", ZONES),
        number("margin", "Screen margin", 0, 80),
        toggle("barReserveSpace", "Reserve space", "Keep other windows clear of the bar"),
        number("padding", "Horizontal padding", 0, 100),
        number("barVerticalPadding", "Vertical padding", 0, 30),
        number("widgetPadding", "Widget padding", 0, 30),
        number("spacing", "Widget spacing", 0, 100),
        *(number("bar"+zone.title()+"Spacing", zone.title()+" zone spacing", -1, 100,
                 desc="−1 inherits widget spacing") for zone in ZONES),
    ],
    "Bar design": [
        choice("barComposition", "Bar architecture", BAR_COMPOSITIONS.keys()),
        choice("barStyle", "Bar style", BAR_STYLES),
        choice("barMaterialSurface", "Material surface", ("Tonal", "Surface", "Primary", "Secondary", "Tertiary")),
        choice("barMaterialShape", "Bar shape", BAR_SHAPES, "Round, square, chamfered, pointed or slanted edges"),
        number("radius", "Custom radius", 0, 60, desc="For the Custom bar shape"),
        number("barPillRadius", "Pill and hover corners", 0, 60),
        number("opacity", "Opacity", 0, 100, "%"),
        number("borderWidth", "Border thickness", 0, 4),
        field("barBackgroundColor", "Background override", "color", "Clear to inherit"),
        field("barBorderColor", "Border override", "color", "Clear to inherit"),
        choice("barAccentEdge", "Accent edge", ("Off", "Top", "Bottom")),
        number("barAccentThickness", "Accent thickness", 1, 6),
        choice("barItemTreatment", "Button surfaces", ("None", "Tonal", "Filled", "Connected")),
        choice("barEmphasis", "Emphasis", ("None", "Clock", "Launcher", "Clock and launcher")),
        choice("barClockPresentation", "Bar clock", ("Inline", "Stacked", "Orbit")),
        toggle("barHoverHighlights", "Hover highlights"),
    ],
    "Motion": [
        choice("motion", "Motion", ("Off", "Calm", "Lively"), "Applies to QSGen widgets"),
        number("motionDuration", "Transitions", 80, 1000, " ms"),
        number("materialMotion", "Expressiveness", 0, 100, "%"),
        toggle("materialAmbientMotion", "Desktop movement"),
        choice("materialAmbientPattern", "Movement pattern", MOTION_PATTERNS),
        number("materialAmbientDuration", "Cycle time", 2000, 16000, " ms", "Rotating petals take four cycles"),
        number("materialAmbientStrength", "Movement strength", 20, 100, "%"),
        toggle("barMotion", "Bar transitions"),
        toggle("barAmbientMotion", "Bar movement", "Independent of desktop movement"),
    ],
    "Pulse Studio": [
        toggle("pulseBar", "Bar response", "Requires bar movement and CAVA"),
        toggle("pulseDesktop", "Desktop response", "Requires desktop movement and CAVA"),
        choice("pulseStyle", "Music response style", PULSE_STYLES),
        choice("pulseInput", "Audio source", PULSE_INPUTS, "Current output monitor"),
        number("pulseGain", "Input gain", 25, 300, "%"),
        number("pulseIntensity", "Intensity", 1, 100, "%"),
        number("pulseRelease", "Release", 60, 500, " ms"),
    ],
    "Project": [
        field("name", "Project name", desc="Letters, numbers, underscores and hyphens"),
        choice("compositor", "Compositor", COMPOSITORS, "Workspace integration for this project"),
        field("screenName", "Output name", desc="Leave blank to follow the default display"),
        number("desktopWidth", "Reference width", 320, 8192),
        number("desktopHeight", "Reference height", 320, 8192),
    ],
    "Themes": [
        choice("theme", "Palette preset", {**{k: t["label"] for k, t in THEMES.items()}, "custom": "Custom"},
               "A preset also sets the bar geometry"),
        *(field("colors."+k, k.title(), "color", "Palette · #RRGGBB or #AARRGGBB") for k in PRESET),
    ],
    "Bar widgets": [],
    "Desktop widgets": [],
    "Editor & preview": [
        toggle("preview", "Live preview", "Run this draft in a private Quickshell preview"),
        toggle("playback", "Control music in preview", "Allow playback and seeking on the real player for this session"),
        number("previewDelay", "Preview refresh delay", 150, 3000, " ms"),
        toggle("snap", "Snap to grid", "Align desktop widgets while moving or resizing"),
        toggle("stars", "Falling stars", "Settings window decoration"),
    ],
    "Shortcuts": [
        field("key."+key, label, "shortcut", "Default · "+binding)
        for key, (label, binding) in SHORTCUTS.items()
    ],
    "Caelestia": [
        choice("shellMode", "Active shell", ("QSGen", "Caelestia"),
               "Caelestia v2.5.0 requires its private runtime and Hyprland. The QSGen bar is preserved but inactive."),
    ],
}
KEYS = {row["key"] for rows in PAGES.values() for row in rows if "." not in row["key"]}
KEYS -= DEFAULTS.keys() | {"preview", "playback"}


def global_values(project):
    return {k: getattr(project, k) for k in sorted(KEYS)} | {"colors."+k: v for k, v in project.colors.items()}


def presets():
    themes = {}
    for key, theme in THEMES.items():
        values = {k: v for k, v in theme.items() if k not in ("label", "description", "colors")}
        themes[key] = values | {"colors."+k: v for k, v in theme["colors"].items()}
    bars = {name: material_bar_values(name) for name in BAR_PRESET_ORDER}
    return dict(themes=themes, bars=bars, layouts=LAYOUTS)


def make_widget(surface, role, slot):
    if surface == "bar":
        return Widget(role, WIDGETS[role]["zone"], enabled=False, instance=slot)
    return DesktopWidget(role, enabled=False, instance=slot,
                         appearance="global" if role in SHADOW else "nocturne")


@lru_cache(maxsize=None)
def widget_fields(surface, role):
    desktop = surface == "desktop"
    widget = make_widget(surface, role, 1)
    fields = [toggle("enabled", "Show this copy", "Enable to add it to the project")]
    if not desktop:
        fields.extend([choice("zone", "Zone", ZONES), choice("itemStyle", "Item style", ITEM_STYLES)])
    else:
        spec = DESKTOP_SPECS[role]
        fields.extend([
            toggle("locked", "Lock placement"),
            number("x", "Left", -8192, 8192), number("y", "Top", -8192, 8192),
            number("width", "Card width", spec["minWidth"], widget.max_dimension),
            number("height", "Card height", spec["minHeight"], widget.max_dimension),
        ])
        if role not in SHADOW:
            fields += [
                choice("appearance", "Appearance", {"global": "Use layout variant", **{
                    k: v["name"] for k, v in WIDGET_FACES[role].items()}}),
                choice("style", "Layout variant", {k: v["label"] for k, v in DESKTOP_STYLES[role].items()},
                       "Used when Appearance follows the layout"),
            ]
            if role != "visualizer":
                fields += [
                    field("backgroundColor", "Card background", "color", "Clear to inherit"),
                    field("borderColor", "Border color", "color", "Clear to inherit"),
                    number("cornerRadius", "Corners", -1, 80, desc="−1 inherits the theme"),
                    number("cardOpacity", "Card opacity", -1, 100, "%", "−1 inherits the theme"),
                    number("cardBorderWidth", "Border width", -1, 8, desc="−1 inherits the theme"),
                ]
    for row in fields:
        row["default"] = getattr(widget, row["key"])
    for key, spec in properties(role).items():
        if not desktop and (key == "useThemeColors" or key.startswith("dial")):
            continue
        if role == "lyrics" and key == "pulseBand":
            continue
        if role == "visualizer" and key in SCHEMA["common"] and key not in ("color", "useThemeColors"):
            continue
        if desktop and (key in ("width", "icon", "maxWidth", "symbolSize") or
                        key == "alignment" and role not in ("clock", "weather", "battery", "storage", "lyrics")):
            continue
        fields.append(dict(spec, key="prop."+key, default=widget.props[key], desc=spec.get("tooltip", "")))
    return {row["key"]: row for row in fields}


def widget_values(widget, fields):
    return {k: widget.props[k[5:]] if k.startswith("prop.") else getattr(widget, k) for k in fields}


def widget_catalog(project, initial):
    catalog = {}
    for surface, roles, widgets in (("bar", WIDGETS, project.widgets),
                                    ("desktop", DESKTOP_SPECS, project.desktopWidgets)):
        existing = {w.key: w for w in widgets}
        order = list(existing)
        entries = {}
        for role in roles:
            fields = widget_fields(surface, role)
            label = (SHADOW if role in SHADOW else WIDGETS)[role]["label"]
            entries[role] = dict(label=("DarkShadow · " if role in SHADOW else "") + label,
                                 fields=list(fields.values()))
            for slot in INSTANCE_SLOTS:
                w = make_widget(surface, role, slot)
                if w.key not in existing:
                    order.append(w.key)
                prefix = surface+"."+w.key+"."
                for k, v in widget_values(existing.get(w.key, w), fields).items():
                    initial[prefix+k] = v
        catalog[surface] = entries
        initial[surface+"Order"] = order
    return catalog
