import json
import re
from collections import Counter

import pytest
from PySide6.QtGui import QColor

from qsgen.model import DesktopWidget, Project
from qsgen.themes import BAR_STYLES, THEMES, theme_matches, use_theme

ORIGINAL_THEMES = {
    "midnight", "nord", "rose", "tokyo", "paper", "ember", "mocha",
    "nord-night", "gruvbox", "dracula", "everforest", "oled", "sakura", "latte",
}
NEW_THEMES = {key for key in THEMES.keys() - ORIGINAL_THEMES if not key.startswith("wallhaven-")}


def luminance(value):
    channels = [int(value[i:i+2], 16)/255 for i in (1, 3, 5)]
    linear = [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in channels]
    return sum(c*w for c, w in zip(linear, (.2126, .7152, .0722)))


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high+.05)/(low+.05)


def test_catalog_adds_balanced_distinct_palettes_without_removing_originals():
    assert ORIGINAL_THEMES <= THEMES.keys()
    assert len(THEMES) == 46 and len(NEW_THEMES) == 24
    assert len({tuple(t["colors"].values()) for t in THEMES.values()}) == len(THEMES)
    assert len({t["label"] for t in THEMES.values()}) == len(THEMES)
    for light in (False, True):
        chosen = [THEMES[key] for key in NEW_THEMES
                  if (QColor(THEMES[key]["colors"]["background"]).lightnessF() > .6) == light]
        assert len(chosen) == 12
        assert Counter(t["barStyle"] for t in chosen) == {shape: 3 for shape in BAR_STYLES}


@pytest.mark.parametrize("theme_id", sorted(THEMES.keys() - ORIGINAL_THEMES))
def test_new_palette_roles_are_readable_on_opaque_base_and_default_cards(theme_id):
    colors = THEMES[theme_id]["colors"]
    assert all(re.fullmatch(r"#[0-9a-f]{6}", value) for value in colors.values())
    # Test the actual default card tint as well as the unmodified base.
    light = QColor(colors["background"]).lightnessF() > .6
    weight = .025 if light else .065
    channels = [[int(colors[role][i:i+2], 16) for i in (1, 3, 5)] for role in ("background", "accent")]
    card = "#" + "".join(f"{round(a*(1-weight)+b*weight):02x}" for a, b in zip(*channels))
    for background in (colors["background"], card):
        assert contrast(colors["foreground"], background) >= 7
        assert contrast(colors["accent"], background) >= 4.5
        assert contrast(colors["muted"], background) >= 4.5


@pytest.mark.parametrize("theme_id", sorted(THEMES.keys() - ORIGINAL_THEMES))
def test_new_themes_preserve_desktop_data_typography_and_surface_selection(theme_id):
    card = DesktopWidget("todos", appearance="sidebar", style="board", locked=True)
    card.props.update(initialTasks="Keep this task", fontFamily="Monospace", fontSize=19)
    card.backgroundColor, card.cornerRadius = "#223344", 8
    project = Project(desktopWidgets=[card])
    before = json.loads(project.to_json())["desktopWidgets"]
    use_theme(project, theme_id)
    assert json.loads(project.to_json())["desktopWidgets"] == before
    assert theme_matches(project, theme_id)
    restored = Project.from_json(project.to_json())
    assert restored.to_json() == project.to_json()
