"""Serializable editor state. No Qt dependency and no executable QML in the schema."""

from __future__ import annotations

import copy
import json
import re
from dataclasses import asdict, dataclass, field
from importlib.resources import files
from pathlib import Path

from .desktop_styles import DESKTOP_APPEARANCES, DESKTOP_STYLES
from .hct import SCHEMES
from .shadow import SHADOW, natural_size
from .themes import BAR_STYLES, THEMES

SCHEMA = json.loads(files("qsgen").joinpath("schemas/widgets.json").read_text())
WIDGETS = {item["id"]: item for item in SCHEMA["widgets"]}
DESKTOP = json.loads(files("qsgen").joinpath("schemas/desktop.json").read_text())
DESKTOP_SPECS = DESKTOP | SHADOW
ZONES = ("left", "center", "right")
INSTANCE_SLOTS = (1, 2, 3)
ITEM_STYLES = ("Inherit", "Tonal", "Filled", "Outline", "Plain")
PULSE_STYLES = ("Silk", "Equalizer", "Halo")
PULSE_INPUTS = ("Automatic", "PipeWire", "PulseAudio")
COMPOSITORS = ("Hyprland", "Niri", "generic Wayland")
COLOR = re.compile(r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
PRESET = {
    "background": "#171c1b", "foreground": "#edf0ed",
    "accent": "#addbc5", "muted": "#9aa69f",
}


def properties(widget_id: str) -> dict:
    if widget_id in SHADOW:
        return SHADOW[widget_id]["props"]
    return SCHEMA["common"] | WIDGETS[widget_id]["props"]


def validate_value(value, spec: dict, key: str):
    kind = spec["type"]
    if kind == "integer":
        if type(value) is not int or not spec["min"] <= value <= spec["max"]:
            raise ValueError(f"{key} must be {spec['min']}–{spec['max']}")
    elif kind == "boolean":
        if type(value) is not bool:
            raise ValueError(f"{key} must be boolean")
    elif kind == "enum":
        if value not in spec["choices"]:
            raise ValueError(f"Invalid {key}")
    elif kind == "stringList":
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ValueError(f"{key} must be an array of strings")
    elif not isinstance(value, str) or (kind == "color" and value and not COLOR.fullmatch(value)):
        raise ValueError(f"Invalid {key}: use #RRGGBB or #AARRGGBB for colors")
    return value


class Instance:
    """Keep the original role as the first slot's identifier, even after reordering."""

    @property
    def suffix(self):
        return "" if self.instance == 1 else f"_{self.instance}"

    @property
    def key(self):
        return self.id + self.suffix

    def validate_instance(self):
        if type(self.instance) is not int or self.instance not in INSTANCE_SLOTS:
            raise ValueError("Widget instance must be 1, 2 or 3")


@dataclass
class Widget(Instance):
    id: str
    zone: str
    enabled: bool = True
    props: dict = field(default_factory=dict)
    instance: int = 1
    itemStyle: str = "Inherit"

    def __post_init__(self):
        self.validate_instance()
        if self.itemStyle not in ITEM_STYLES:
            raise ValueError("Invalid bar widget style")
        if not isinstance(self.id, str) or self.id not in WIDGETS or self.zone not in ZONES or type(self.enabled) is not bool:
            raise ValueError("Invalid widget, zone or enabled flag")
        specs = properties(self.id)
        if not isinstance(self.props, dict) or self.props.keys() - specs.keys():
            raise ValueError(f"Unknown properties for {self.id}")
        self.props = {
            key: validate_value(copy.deepcopy(self.props.get(key, spec["default"])), spec, key)
            for key, spec in specs.items()
        }


@dataclass
class DesktopWidget(Instance):
    id: str
    x: int = 64
    y: int = 96
    width: int = 0
    height: int = 0
    enabled: bool = True
    locked: bool = False
    props: dict = field(default_factory=dict)
    backgroundColor: str = ""
    borderColor: str = ""
    cornerRadius: int = -1
    cardOpacity: int = -1
    cardBorderWidth: int = -1
    style: str = "classic"
    appearance: str = "global"
    instance: int = 1

    @property
    def max_dimension(self):
        # A DarkShadowShell visualizer can span an entire output edge.
        return 8192 if self.id == "dssVisualizer" else 4096

    def __post_init__(self):
        self.validate_instance()
        if not isinstance(self.id, str) or self.id not in DESKTOP_SPECS:
            raise ValueError("This widget is not available on the desktop")
        shadow=self.id in SHADOW
        if not isinstance(self.style, str) or self.style not in (("classic",) if shadow else DESKTOP_STYLES[self.id]):
            raise ValueError(f"Unknown desktop style for {self.id}")
        if not isinstance(self.appearance, str) or self.appearance not in (("global",) if shadow else ("global", *DESKTOP_APPEARANCES)):
            raise ValueError("Unknown desktop appearance")
        spec = DESKTOP_SPECS[self.id]
        if type(self.width) is not int or type(self.height) is not int:
            raise ValueError("Desktop dimensions must be integers")
        if shadow:
            options=properties(self.id)
            if not isinstance(self.props,dict) or self.props.keys()-options.keys():
                raise ValueError(f"Unknown DarkShadowShell properties for {self.id}")
            self.props={k:validate_value(self.props.get(k,v["default"]),v,k) for k,v in options.items()}
            if not self.width and not self.height:
                self.width,self.height=natural_size(self)
        self.width = self.width or spec["width"]
        self.height = self.height or spec["height"]
        for key, low, high in [
            ("x", -8192, 8192), ("y", -8192, 8192),
            ("width", spec["minWidth"], self.max_dimension), ("height", spec["minHeight"], self.max_dimension),
        ]:
            if type(getattr(self, key)) is not int or not low <= getattr(self, key) <= high:
                raise ValueError(f"Desktop {key} must be {low}–{high}")
        if type(self.enabled) is not bool or type(self.locked) is not bool:
            raise ValueError("Desktop enabled/locked must be boolean")
        for key in ("backgroundColor", "borderColor"):
            validate_value(getattr(self, key), {"type": "color"}, key)
        for key, high in (("cornerRadius", 80), ("cardOpacity", 100), ("cardBorderWidth", 8)):
            value = getattr(self, key)
            if type(value) is not int or not -1 <= value <= high:
                raise ValueError(f"{key} must be -1 (global)–{high}")
        if not isinstance(self.props, dict):
            raise ValueError("Desktop properties must be an object")
        if shadow:
            return
        props = {"fontSize": spec["fontSize"]} | self.props
        if self.id == "lyrics" and "source" not in self.props:
            props["source"] = "Auto (LRCLIB)"
        self.props = Widget(self.id, "left", props=props).props


@dataclass
class Project:
    name: str = "qsgen"
    shellMode: str = "QSGen"
    caelestiaConfig: dict = field(default_factory=dict)
    caelestiaTokens: dict = field(default_factory=dict)
    caelestiaState: dict = field(default_factory=dict)
    compositor: str = "generic Wayland"
    screenName: str = ""
    position: str = "top"
    height: int = 56
    padding: int = 16
    spacing: int = 8
    radius: int = 28
    opacity: int = 97
    theme: str = "midnight"
    barStyle: str = "floating"
    margin: int = 12
    borderWidth: int = 0
    widgetPadding: int = 10
    barWidthPercent: int = 100
    barAlignment: str = "center"
    barVerticalPadding: int = 0
    barPillRadius: int = 60
    barBackgroundColor: str = ""
    barBorderColor: str = ""
    barAccentEdge: str = "Off"
    barAccentThickness: int = 2
    barReserveSpace: bool = True
    barHoverHighlights: bool = True
    barLeftSpacing: int = -1
    barCenterSpacing: int = -1
    barRightSpacing: int = -1
    font: str = "Sans Serif"
    fontSize: int = 14
    colors: dict = field(default_factory=lambda: PRESET.copy())
    widgets: list[Widget] = field(default_factory=lambda: [
        Widget("launcher", "left"), Widget("workspaces", "left"),
        Widget("activeWindow", "left"), Widget("clock", "center"),
        Widget("volume", "right"), Widget("battery", "right"),
        Widget("controlcenter", "right"),
    ])
    desktopWidth: int = 1920
    desktopHeight: int = 1080
    desktopStyle: str = "Soft"
    desktopRadius: int = 24
    desktopOpacity: int = 96
    motion: str = "Lively"
    motionDuration: int = 220
    desktopHoverAccent: bool = True
    desktopPadding: int = 24
    desktopDensity: str = "Comfortable"
    resizeHandleSize: int = 10
    desktopGridSize: int = 16
    desktopAllowOverflow: bool = False
    desktopDesignLanguage: str = "Material 3 Expressive"
    materialTone: str = "Light"
    materialScheme: str = "Expressive"
    materialSeed: str = "#a9b5ff"
    materialUsePalette: bool = True
    materialRoundness: int = 32
    materialMotion: int = 60
    materialAmbientMotion: bool = True
    materialAmbientPattern: str = "Shape flow"
    materialAmbientStrength: int = 90
    materialAmbientDuration: int = 6000
    pulseBar: bool = False
    pulseDesktop: bool = False
    pulseStyle: str = "Silk"
    pulseInput: str = "Automatic"
    pulseGain: int = 130
    pulseIntensity: int = 85
    pulseRelease: int = 190
    barMaterialSurface: str = "Tonal"
    barMaterialShape: str = "Capsule"
    barItemTreatment: str = "Tonal"
    barEmphasis: str = "Clock and launcher"
    barMotion: bool = True
    barComposition: str = "Command deck"
    barClockPresentation: str = "Stacked"
    barAmbientMotion: bool = True
    desktopWidgets: list[DesktopWidget] = field(default_factory=list)
    darkShadowLyrics: str = "Shell setting"

    def validate(self):
        if self.shellMode not in ("QSGen", "Caelestia"):
            raise ValueError("Unknown shell mode")
        from .caelestia import validate_config, validate_state
        validate_config(self.caelestiaConfig, self.caelestiaTokens)
        validate_state(self.caelestiaState)
        if not isinstance(self.name, str) or not NAME.fullmatch(self.name):
            raise ValueError("Config name: 1–64 letters, numbers, underscores or hyphens")
        if self.compositor not in COMPOSITORS or self.position not in ("top", "bottom"):
            raise ValueError("Invalid compositor or position")
        if self.barStyle not in BAR_STYLES or self.theme not in (*THEMES, "custom"):
            raise ValueError("Invalid bar style or theme")
        if self.barAlignment not in ("left", "center", "right") or self.barAccentEdge not in ("Off", "Top", "Bottom"):
            raise ValueError("Invalid bar alignment or accent edge")
        if type(self.barReserveSpace) is not bool or type(self.barHoverHighlights) is not bool:
            raise ValueError("Bar reserve space and hover highlights must be boolean")
        for key in ("barBackgroundColor", "barBorderColor"):
            validate_value(getattr(self,key), {"type":"color"},key)
        if self.desktopStyle not in ("Soft", "Glass", "Outline"):
            raise ValueError("Invalid desktop card style")
        if self.desktopDesignLanguage not in ("Material 3 Expressive","Original") or self.materialTone not in ("Auto","Light","Dark"):
            raise ValueError("Invalid desktop design language or Material tone")
        if self.materialScheme not in SCHEMES:
            raise ValueError("Unknown Material color scheme")
        if not isinstance(self.materialSeed,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",self.materialSeed):
            raise ValueError("Material seed must be #RRGGBB")
        if type(self.materialUsePalette) is not bool:
            raise ValueError("Material palette link must be boolean")
        if type(self.pulseBar) is not bool or type(self.pulseDesktop) is not bool:
            raise ValueError("Music response switches must be boolean")
        if self.pulseStyle not in PULSE_STYLES or self.pulseInput not in PULSE_INPUTS:
            raise ValueError("Invalid music response style or input")
        if type(self.materialAmbientMotion) is not bool:
            raise ValueError("Ambient motion must be boolean")
        from .intrinsic_motion import LEGACY_PATTERNS, MOTION_PATTERNS
        if self.materialAmbientPattern not in (*MOTION_PATTERNS,*LEGACY_PATTERNS):
            raise ValueError("Invalid ambient motion pattern")
        if self.barMaterialSurface not in ("Tonal","Surface","Primary","Secondary","Tertiary"):
            raise ValueError("Invalid Material bar surface")
        from .bar_design import BAR_COMPOSITIONS, BAR_SHAPES
        if self.barMaterialShape not in BAR_SHAPES or self.barItemTreatment not in ("None","Tonal","Filled","Connected"):
            raise ValueError("Invalid Material bar shape or item treatment")
        if self.barEmphasis not in ("None","Clock","Launcher","Clock and launcher") or type(self.barMotion) is not bool:
            raise ValueError("Invalid Material bar emphasis or motion")
        if not isinstance(self.barComposition,str) or self.barComposition not in BAR_COMPOSITIONS:
            raise ValueError("Invalid bar composition")
        if self.barClockPresentation not in ("Inline","Stacked","Orbit") or type(self.barAmbientMotion) is not bool:
            raise ValueError("Invalid bar clock or ambient motion")
        if self.motion not in ("Off", "Calm", "Lively") or self.desktopDensity not in ("Comfortable", "Compact"):
            raise ValueError("Invalid motion or desktop density")
        if type(self.desktopHoverAccent) is not bool or type(self.desktopAllowOverflow) is not bool:
            raise ValueError("Hover accent must be boolean")
        for key, low, high in [
            ("height", 24, 120), ("padding", 0, 100), ("spacing", 0, 100),
            ("radius", 0, 60), ("opacity", 0, 100),
            ("margin", 0, 80), ("borderWidth", 0, 4), ("widgetPadding", 0, 30),
            ("desktopWidth", 320, 8192), ("desktopHeight", 320, 8192),
            ("desktopRadius", 12, 40), ("desktopOpacity", 25, 100),
            ("fontSize", 8, 48),
            ("motionDuration", 80, 1000), ("desktopPadding", 12, 40),
            ("barWidthPercent", 20, 100), ("barVerticalPadding", 0, 30),
            ("barPillRadius", 0, 60), ("barAccentThickness", 1, 6),
            ("barLeftSpacing", -1, 100), ("barCenterSpacing", -1, 100), ("barRightSpacing", -1, 100),
            ("resizeHandleSize", 6, 20), ("desktopGridSize", 1, 128),
            ("materialRoundness",16,48),("materialMotion",0,100),
            ("materialAmbientStrength",20,100),("materialAmbientDuration",2000,16000),
            ("pulseGain",25,300),("pulseIntensity",1,100),("pulseRelease",60,500),
        ]:
            if type(getattr(self, key)) is not int or not low <= getattr(self, key) <= high:
                raise ValueError(f"{key} must be {low}–{high}")
        if not isinstance(self.font, str) or not self.font.strip():
            raise ValueError("Choose a font family")
        if not isinstance(self.screenName, str) or len(self.screenName) > 256 or any(ord(c) < 32 for c in self.screenName):
            raise ValueError("Invalid output name")
        if not isinstance(self.colors, dict) or self.colors.keys() != PRESET.keys() or not all(
            isinstance(c, str) and COLOR.fullmatch(c) for c in self.colors.values()
        ):
            raise ValueError("Theme requires background, foreground, accent and muted hex colors")
        if not isinstance(self.widgets, list) or not all(isinstance(w, Widget) for w in self.widgets):
            raise ValueError("Widgets must be a list of widget instances")
        seen = set()
        for widget in self.widgets:
            widget.__post_init__()
            if widget.key in seen:
                raise ValueError("Duplicate bar widget slot")
            seen.add(widget.key)
        if self.darkShadowLyrics not in ("Shell setting", "LRCLIB", "Off"):
            raise ValueError("Invalid DarkShadowShell lyrics source")
        if not isinstance(self.desktopWidgets, list) or not all(isinstance(w, DesktopWidget) for w in self.desktopWidgets):
            raise ValueError("Desktop widgets must be a list of desktop widget instances")
        seen = set()
        for widget in self.desktopWidgets:
            widget.__post_init__()
            if widget.key in seen:
                raise ValueError("Duplicate desktop widget slot")
            if not self.desktopAllowOverflow and (widget.x < 0 or widget.y < 0
                    or widget.x + widget.width > self.desktopWidth or widget.y + widget.height > self.desktopHeight):
                raise ValueError(f"Desktop {widget.id} is outside the reference screen")
            seen.add(widget.key)

    def to_json(self) -> str:
        self.validate()
        return json.dumps({"version": 3, **asdict(self)}, indent=2, ensure_ascii=False) + "\n"

    @classmethod
    def from_json(cls, text: str) -> Project:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("Project must be a JSON object")
        version = data.pop("version", None)
        if type(version) is not int or version not in (1, 2, 3):
            raise ValueError("Unsupported project version")
        # New projects use the command deck; existing projects keep their bar.
        data.setdefault("barComposition","Classic")
        data.setdefault("barClockPresentation","Inline")
        if version == 1:
            data.setdefault("barStyle", "flat")
            data.setdefault("margin", 0)
            data.setdefault("borderWidth", 0)
            data.setdefault("theme", "custom")
        try:
            if version < 3:
                for widget in data.get("widgets", []):
                    if widget.get("id") == "launcher":
                        widget.setdefault("props", {}).setdefault("mode", "External")
            data["widgets"] = [Widget(**w) for w in data.get("widgets", [])]
            data["desktopWidgets"] = [DesktopWidget(**w) for w in data.get("desktopWidgets", [])]
            project = cls(**data)
        except (TypeError, KeyError, AttributeError) as error:
            raise ValueError(f"Invalid project structure: {error}") from error
        project.validate()
        project.desktopDesignLanguage="Material 3 Expressive"
        return project


def import_palette(path: Path) -> dict:
    """Read pywal JSON, a flat palette, or matugen colors JSON (dark/default)."""
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError("Palette must be a JSON object")
    special = data.get("special", {})
    colors = data.get("colors", data)
    if not isinstance(special, dict) or not isinstance(colors, dict):
        raise ValueError("Palette colors must be a JSON object")
    if "dark" in colors:
        colors = colors["dark"]
    if not isinstance(colors, dict):
        raise ValueError("Palette dark colors must be a JSON object")
    def get(key, fallback):
        value = colors.get(key, fallback)
        return value.get("default", value.get("hex", fallback)) if isinstance(value, dict) else value
    result = {
        "background": special.get("background", get("background", PRESET["background"])),
        "foreground": special.get("foreground", get("on_surface", get("foreground", PRESET["foreground"]))),
        "accent": get("primary", get("color4", get("accent", PRESET["accent"]))),
        "muted": get("outline", get("color8", get("muted", PRESET["muted"]))),
    }
    if not all(isinstance(c, str) and COLOR.fullmatch(c) for c in result.values()):
        raise ValueError("Palette colors must be #RRGGBB or #AARRGGBB")
    return result
