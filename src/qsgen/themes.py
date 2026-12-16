"""Bar appearance presets and small, non-destructive layout starting points."""
import copy
import json
from importlib.resources import files

THEMES = json.loads(files("qsgen").joinpath("schemas/themes.json").read_text())
WALLPAPERS = json.loads(files("qsgen").joinpath("schemas/wallpapers.json").read_text())
BAR_STYLES = ("flat", "floating", "islands", "pills")
LAYOUTS = {
    "Everyday": {
        "left": ["launcher", "workspaces", "activeWindow"],
        "center": ["clock"],
        "right": ["network", "volume", "battery"],
    },
    "Deep work": {
        "left": ["launcher", "workspaces"],
        "center": ["focus", "clock"],
        "right": ["todos", "notes", "volume", "battery"],
    },
    "Now playing": {
        "left": ["launcher", "workspaces"],
        "center": ["lyrics"],
        "right": ["media", "volume"],
    },
    "Minimal": {
        "left": ["workspaces"], "center": ["clock"], "right": ["volume", "battery"],
    },
}


def theme_matches(project, theme_id):
    """Old saved palettes must not masquerade as a newly redesigned preset."""
    theme = THEMES.get(theme_id)
    return bool(theme) and all(
        getattr(project, key) == value
        for key, value in theme.items() if key not in ("label", "description")
    )


def use_theme(project, theme_id):
    if theme_id not in THEMES:
        raise ValueError("Unknown theme")
    for key, value in THEMES[theme_id].items():
        if key not in ("label", "description"):
            setattr(project, key, copy.deepcopy(value))
    project.theme = theme_id
    project.validate()


def use_layout(project, name):
    from .model import Widget
    existing = {w.key: w for w in project.widgets}
    widgets = []
    for zone, ids in LAYOUTS[name].items():
        for widget_id in ids:
            widget = copy.deepcopy(existing.get(widget_id)) or Widget(widget_id, zone)
            widget.zone = zone
            widget.enabled = True
            widgets.append(widget)
    # Keep other widgets and their properties, but disable them.
    included = {w.id for w in widgets}
    for widget in project.widgets:
        if widget.key not in included:
            old = copy.deepcopy(widget)
            old.enabled = False
            widgets.append(old)
    project.widgets = widgets
    project.validate()
