"""Serializable editor state. No Qt dependency and no executable QML in the schema."""

from __future__ import annotations

import copy
import json
import re
from dataclasses import asdict, dataclass, field
from importlib.resources import files
from pathlib import Path

from .themes import BAR_STYLES, THEMES

SCHEMA = json.loads(files("qsgen").joinpath("schemas/widgets.json").read_text())
WIDGETS = {item["id"]: item for item in SCHEMA["widgets"]}
DESKTOP = json.loads(files("qsgen").joinpath("schemas/desktop.json").read_text())
ZONES = ("left", "center", "right")
COMPOSITORS = ("Hyprland", "Niri", "generic Wayland")
COLOR = re.compile(r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
PRESET = {
    "background": "#171c1b", "foreground": "#edf0ed",
    "accent": "#addbc5", "muted": "#9aa69f",
}


def properties(widget_id: str) -> dict:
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


@dataclass
class Widget:
    id: str
    zone: str
    enabled: bool = True
    props: dict = field(default_factory=dict)

    def __post_init__(self):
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
class DesktopWidget:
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

    def __post_init__(self):
        if not isinstance(self.id, str) or self.id not in DESKTOP:
            raise ValueError("This widget is not available on the desktop")
        spec = DESKTOP[self.id]
        if type(self.width) is not int or type(self.height) is not int:
            raise ValueError("Desktop dimensions must be integers")
        self.width = self.width or spec["width"]
        self.height = self.height or spec["height"]
        for key, low, high in [
            ("x", 0, 8192), ("y", 0, 8192),
            ("width", spec["minWidth"], 4096), ("height", spec["minHeight"], 4096),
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
        props = {"fontSize": spec["fontSize"]} | self.props
        self.props = Widget(self.id, "left", props=props).props


@dataclass
class Project:
    name: str = "qsgen"
    compositor: str = "generic Wayland"
    position: str = "top"
    height: int = 36
    padding: int = 16
    spacing: int = 18
    radius: int = 10
    opacity: int = 97
    theme: str = "midnight"
    barStyle: str = "floating"
    margin: int = 12
    borderWidth: int = 1
    widgetPadding: int = 10
    font: str = "Sans Serif"
    fontSize: int = 13
    colors: dict = field(default_factory=lambda: PRESET.copy())
    widgets: list[Widget] = field(default_factory=lambda: [
        Widget("launcher", "left"), Widget("workspaces", "left"),
        Widget("activeWindow", "left"), Widget("clock", "center"),
        Widget("volume", "right"), Widget("battery", "right"),
    ])
    desktopWidth: int = 1920
    desktopHeight: int = 1080
    desktopStyle: str = "Soft"
    desktopRadius: int = 24
    desktopOpacity: int = 96
    desktopWidgets: list[DesktopWidget] = field(default_factory=list)

    def validate(self):
        if not isinstance(self.name, str) or not NAME.fullmatch(self.name):
            raise ValueError("Config name: 1–64 letters, numbers, underscores or hyphens")
        if self.compositor not in COMPOSITORS or self.position not in ("top", "bottom"):
            raise ValueError("Invalid compositor or position")
        if self.barStyle not in BAR_STYLES or self.theme not in (*THEMES, "custom"):
            raise ValueError("Invalid bar style or theme")
        if self.desktopStyle not in ("Soft", "Glass", "Outline"):
            raise ValueError("Invalid desktop card style")
        for key, low, high in [
            ("height", 24, 120), ("padding", 0, 100), ("spacing", 0, 100),
            ("radius", 0, 60), ("opacity", 0, 100),
            ("margin", 0, 80), ("borderWidth", 0, 4), ("widgetPadding", 0, 30),
            ("desktopWidth", 800, 8192), ("desktopHeight", 600, 8192),
            ("desktopRadius", 12, 40), ("desktopOpacity", 25, 100),
            ("fontSize", 8, 48),
        ]:
            if type(getattr(self, key)) is not int or not low <= getattr(self, key) <= high:
                raise ValueError(f"{key} must be {low}–{high}")
        if not isinstance(self.font, str) or not self.font.strip():
            raise ValueError("Choose a font family")
        if not isinstance(self.colors, dict) or self.colors.keys() != PRESET.keys() or not all(
            isinstance(c, str) and COLOR.fullmatch(c) for c in self.colors.values()
        ):
            raise ValueError("Theme requires background, foreground, accent and muted hex colors")
        if not isinstance(self.widgets, list) or not all(isinstance(w, Widget) for w in self.widgets):
            raise ValueError("Widgets must be a list of widget instances")
        seen = set()
        for widget in self.widgets:
            widget.__post_init__()
            if widget.id in seen:
                raise ValueError("One instance of each widget is supported")
            seen.add(widget.id)
        if not isinstance(self.desktopWidgets, list) or not all(isinstance(w, DesktopWidget) for w in self.desktopWidgets):
            raise ValueError("Desktop widgets must be a list of desktop widget instances")
        seen = set()
        for widget in self.desktopWidgets:
            widget.__post_init__()
            if widget.id in seen:
                raise ValueError("One instance of each desktop widget is supported")
            if widget.x + widget.width > self.desktopWidth or widget.y + widget.height > self.desktopHeight:
                raise ValueError(f"Desktop {widget.id} is outside the reference screen")
            seen.add(widget.id)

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
