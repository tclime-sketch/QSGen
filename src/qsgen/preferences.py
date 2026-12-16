"""Editor preferences live outside portable projects and shell configurations."""
import json
import os
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile, Qt
from PySide6.QtGui import QKeySequence

SHORTCUTS = {
    "open": ("Open project", "Ctrl+O"),
    "save": ("Save project", "Ctrl+S"),
    "saveAs": ("Save project as", "Ctrl+Shift+S"),
    "export": ("Export project", "Ctrl+Shift+E"),
    "undo": ("Undo project edit", "Ctrl+Z"),
    "redo": ("Redo project edit", "Ctrl+Shift+Z"),
    "redoAlt": ("Redo · alternate", "Ctrl+Y"),
    "settings": ("QSGen Settings", "Ctrl+,"),
    "preview": ("Start or stop Live preview", "F5"),
    "bar": ("Bar workspace", "Ctrl+1"),
    "desktop": ("Desktop workspace", "Ctrl+2"),
    "themes": ("Themes workspace", "Ctrl+3"),
    "search": ("Search the widget library", "Ctrl+F"),
    "pulse": ("Pulse Studio", "Ctrl+Shift+M"),
    "dark": ("Toggle dark mode", "Ctrl+Shift+D"),
    "diagnostics": ("Toggle diagnostics", "F12"),
}
DEFAULTS = {
    "snap": True, "previewDelay": 600, "stars": True,
    **{"key."+key: binding for key, (_, binding) in SHORTCUTS.items()},
}


def path():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"qsgen/editor.json"


def preferences(values):
    if not isinstance(values, dict) or values.keys() - DEFAULTS.keys():
        raise ValueError("Invalid editor preferences")
    result = DEFAULTS | values
    for key in ("snap", "stars"):
        if type(result[key]) is not bool:
            raise ValueError(f"Invalid {key} setting")
    if type(result["previewDelay"]) is not int or not 150 <= result["previewDelay"] <= 3000:
        raise ValueError("Preview refresh delay must be 150–3000 ms")
    used = {}
    for action, (label, _) in SHORTCUTS.items():
        name = "key."+action
        text = result[name]
        if text == "":
            continue
        sequence = QKeySequence.fromString(text) if isinstance(text, str) else QKeySequence()
        if sequence.count() != 1 or not sequence.toString() or sequence[0].key() == Qt.Key_unknown:
            raise ValueError(f"{label}: choose one key combination")
        key = sequence[0]
        if not (key.keyboardModifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)
                or Qt.Key_F1 <= key.key() <= Qt.Key_F35):
            raise ValueError(f"{label}: use Ctrl, Alt, Meta or a function key")
        canonical = sequence.toString()
        if canonical in used:
            raise ValueError(f"{canonical} is assigned to both {used[canonical]} and {label}")
        used[canonical] = label
        result[name] = canonical
    return result


def load_preferences():
    try:
        return preferences(json.loads(path().read_text()))
    except (OSError, ValueError):
        return DEFAULTS.copy()


def save_preferences(values):
    data = (json.dumps(preferences(values), indent=2) + "\n").encode()
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    output = QSaveFile(str(target))
    if not output.open(QIODevice.WriteOnly) or output.write(data) != len(data) or not output.commit():
        raise OSError(output.errorString())
