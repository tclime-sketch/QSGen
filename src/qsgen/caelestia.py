"""Pinned Caelestia source and project configuration, never a reimplementation."""
from __future__ import annotations

import hashlib
import json
import math
from functools import lru_cache
from importlib.resources import files

TAG = "v2.5.0"
COMMIT = "d999d4878ee4cec134168e60d913714566a8cfa6"
SOURCE = files("qsgen").joinpath("Caelestia")
SECTIONS = frozenset((
    "enabled", "appearance", "general", "background", "bar", "border", "dashboard",
    "launcher", "lock", "nexus", "notifs", "osd", "services", "session", "sidebar",
    "utilities", "paths",
))
BAR_KEYS = frozenset((
    "position", "height", "padding", "spacing", "radius", "opacity", "barStyle",
    "margin", "borderWidth", "widgetPadding", "barWidthPercent", "barAlignment",
    "barVerticalPadding", "barPillRadius", "barBackgroundColor", "barBorderColor",
    "barAccentEdge", "barAccentThickness", "barReserveSpace", "barHoverHighlights",
    "barLeftSpacing", "barCenterSpacing", "barRightSpacing", "barMaterialSurface",
    "barMaterialShape", "barItemTreatment", "barEmphasis", "barMotion",
    "barComposition", "barClockPresentation", "barAmbientMotion", "pulseBar",
))


def validate_json(value, depth=0):
    """Portable JSON only; reject NaN, unbounded nesting, and non-string keys."""
    if depth > 24:
        raise ValueError("Caelestia configuration is nested too deeply")
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float and math.isfinite(value):
        return
    if isinstance(value, list):
        for item in value:
            validate_json(item, depth+1)
        return
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        for item in value.values():
            validate_json(item, depth+1)
        return
    raise ValueError("Caelestia configuration must contain finite JSON values")


def validate_config(config, tokens):
    if not isinstance(config, dict) or config.keys()-SECTIONS:
        raise ValueError("Unknown Caelestia configuration section")
    if not isinstance(tokens, dict) or tokens.keys()-{"appearance", "sizes"}:
        raise ValueError("Unknown Caelestia token section")
    validate_json(config)
    validate_json(tokens)
    if "enabled" in config and type(config["enabled"]) is not bool:
        raise ValueError("Caelestia enabled must be boolean")
    for key in tokens:
        if not isinstance(tokens[key], dict):
            raise ValueError(f"Caelestia token {key} must be an object")
    if len(json.dumps([config, tokens])) > 2*1024*1024:
        raise ValueError("Caelestia configuration is too large")
    # The user explicitly locked both QSGen's and Nexus's bar editors.
    if config.get("bar"):
        raise ValueError("The Caelestia taskbar is not editable in QSGen")
    if tokens.get("sizes", {}).get("bar"):
        raise ValueError("Caelestia taskbar size tokens are locked")
    for key in SECTIONS-{"enabled"}:
        if key in config and not isinstance(config[key], dict):
            raise ValueError(f"Caelestia {key} must be an object")


STATE_FILES = frozenset(("scheme.json", "wallpaper/path.txt"))


def validate_state(state):
    if (not isinstance(state, dict) or state.keys()-STATE_FILES
            or any(not isinstance(value, str) or len(value) > 1024*1024 for value in state.values())):
        raise ValueError("Invalid Caelestia project appearance state")
    if "scheme.json" in state:
        try:
            data = json.loads(state["scheme.json"])
        except ValueError as error:
            raise ValueError("Invalid Caelestia colour scheme") from error
        if not isinstance(data, dict):
            raise ValueError("Invalid Caelestia colour scheme")
        validate_json(data)


@lru_cache(maxsize=1)
def provenance():
    data = json.loads(files("qsgen").joinpath("caelestia-source.json").read_text())
    if data["commit"] != COMMIT or data["tag"] != TAG:
        raise ValueError("The Caelestia source pin has changed")
    return data


def verify_upstream():
    for name, info in provenance()["files"].items():
        if hashlib.sha256(SOURCE.joinpath(name).read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError("Caelestia source differs from upstream: "+name)
    return len(provenance()["files"])


def configuration_files(project):
    """Paths consumed by the private runtime, never the user's live config."""
    validate_config(project.caelestiaConfig, project.caelestiaTokens)
    validate_state(project.caelestiaState)
    # The upstream CLI's app-theme propagation is deliberately off in this
    # project-specific cli.json. Shell colours still use the real upstream CLI.
    targets = ("Term", "Hypr", "Discord", "Spicetify", "Pandora", "Fuzzel", "Btop",
               "Nvtop", "Htop", "Gtk", "Qt", "Warp", "Chromium", "Zed", "Cava")
    return {
        "caelestia-config/caelestia/shell.json": json.dumps(project.caelestiaConfig, indent=2)+"\n",
        "caelestia-config/caelestia/shell-tokens.json": json.dumps(project.caelestiaTokens, indent=2)+"\n",
        "caelestia-config/caelestia/cli.json": json.dumps({"theme": {"enable"+k: False for k in targets}}, indent=2)+"\n",
    } | {"caelestia-storage/state/"+name: value for name, value in project.caelestiaState.items()}
