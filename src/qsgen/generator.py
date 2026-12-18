"""Render modular, editable QML from validated schema data."""

from __future__ import annotations

import hashlib
import json
import re
from importlib.resources import files
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from . import __version__
from .bar_design import (
    BAR_COMPOSITIONS,
    bar_geometry,
    compact_label,
    edge_path,
    item_corner,
    item_ink,
    item_profile,
    item_role,
    rail_profile,
)
from .clock_dials import DIALS, PALETTES
from .desktop_styles import DESKTOP_APPEARANCES, style_template
from .faces import WIDGET_FACES
from .intrinsic_motion import motion_pattern
from .material import expressive_faces, material_tokens, resolved_face
from .material_shapes import outline
from .model import DESKTOP, WIDGETS, ZONES, Project
from .shadow import SHADOW, natural_size
from .shadow_export import export_shadow
from .spectra import SPECTRA
from .visuals import ICONS


def cava_config(backend):
    method = {"Automatic": "", "PipeWire": "method = pipewire\n", "PulseAudio": "method = pulse\n"}[backend]
    return (
        "[general]\nframerate = 40\nbars = 24\nlower_cutoff_freq = 40\nupper_cutoff_freq = 16000\n"
        f"[input]\n{method}source = auto\n"
        "[output]\nmethod = raw\nchannels = mono\nmono_option = average\nraw_target = /dev/stdout\n"
        "data_format = ascii\nascii_max_range = 100\n[smoothing]\nnoise_reduction = 25\n"
    )


def qml_literal(value) -> str:
    # JSON string quoting is valid QML/JS quoting; U+2028/U+2029 need escaping too.
    return json.dumps(value, ensure_ascii=True, allow_nan=False)


def export_faces(roundness,roles):
    """Include every appearance for exported roles, sharing contour data."""
    catalog=expressive_faces({k:v for k,v in WIDGET_FACES.items() if k in roles},roundness)
    contours={}
    for faces in catalog.values():
        for face in faces.values():
            for node in face["layers"]:
                if node["type"]!="form":
                    continue
                paths={key:node.pop(key) for key in ("path","morphPath","motionPath")}
                if contours.setdefault(node["shape"],paths)!=paths:
                    raise ValueError(f"Conflicting paths for {node['shape']}")
    return catalog,contours


def generate(project: Project, *, preview: bool = False, preview_playback: bool = False) -> dict[str, str | bytes]:
    project.validate()
    env = Environment(
        loader=FileSystemLoader(str(files("qsgen").joinpath("templates"))),
        undefined=StrictUndefined, autoescape=False, keep_trailing_newline=True,
        trim_blocks=True, lstrip_blocks=True,
    )
    env.filters["qml"] = qml_literal
    env.filters["native_scale"] = lambda card: min(card.width/natural_size(card)[0],card.height/natural_size(card)[1])
    active = [w for w in project.widgets if w.enabled]
    desktop = [w for w in project.desktopWidgets if w.enabled and w.id not in SHADOW]
    native = [w for w in project.desktopWidgets if w.enabled and w.id in SHADOW]
    required = {w.id for w in [*active, *desktop]}
    if "controlcenter" in required:
        required.update(("media","volume","battery","brightness","resources","network","bluetooth","calendar","notes","todos","session"))
    if "clock" in required:
        required.add("calendar")
    if "media" in required:
        required.add("lyrics")
    source_widgets = [key for key in WIDGETS if key in required]
    revision = hashlib.sha256(json.dumps([
        project.screenName, project.desktopWidth, project.desktopHeight,
        [[w.key, w.x, w.y, w.width, w.height, w.locked] for w in desktop],
    ]).encode()).hexdigest()[:16]
    # An empty project doubles as a component sandbox for standalone QML.
    catalog,contours=export_faces(project.materialRoundness,required if native else required or WIDGET_FACES)
    geometry = bar_geometry(project)
    context = {"project": project, "zones": ZONES, "widgets": active, "desktop": desktop,
               "schemas": WIDGETS, "desktop_schemas": DESKTOP, "preview": preview, "layout_revision": revision,
                 "appearance_presets": DESKTOP_APPEARANCES,
                 "spectra": SPECTRA,
                 "widget_faces": catalog, "contours":contours,
                 "motion_pattern": motion_pattern(project.materialAmbientPattern),
                 "preview_playback": preview_playback,
                 "material_tokens": material_tokens(project),
                 "palette_material_tokens": material_tokens(project,seed=project.colors["accent"]),
                  "bar_design": BAR_COMPOSITIONS[project.barComposition],
                   "bar_geometry": geometry,
                   "compact_label": compact_label,
                  "bar_paths": {z: edge_path(project.barMaterialShape, z) for z in ("plate", *ZONES)},
                  "bar_radii": {k: item_corner(project, k, geometry[k]) for k in ("clock","button")},
                  "item_profile":item_profile,
                  "rail_profile":rail_profile,
                  "item_roles":{w.key:[role,item_ink(role)] for w in active
                                if (role:=item_role(project,w.id,w.itemStyle))},
                 "bar_petal_path": outline("flower"),
                 "bar_petal_morph": outline("flower",True),
                 "clock_dials": DIALS if "clock" in catalog else {}, "dial_palettes": PALETTES,
                 "native": native, "version": __version__}
    rendered = {
        name: env.get_template(name + ".j2").render(**context)
        for name in ("shell.qml", "Bar.qml", "Theme.qml", "WidgetBase.qml", "WidgetPanel.qml", "WidgetStore.qml", "WidgetButton.qml", "WidgetSymbol.qml", "WidgetIconButton.qml", "WidgetMeter.qml", "CardDecoration.qml", "DesktopScene.qml", "WidgetSlider.qml",
                     "FaceComposition.qml", "ClockDial.qml", "FaceDrawing.qml", "FaceNotes.qml", "FaceTasks.qml", "FaceCalendar.qml", "FaceLyrics.qml", "FaceLyricArt.qml", "AlbumCover.qml", "FaceMedia.qml","ExpressiveButton.qml","MaterialStateLayer.qml","MaterialTile.qml","WidgetMotion.js")
    }
    for widget_id in source_widgets:
        schema = WIDGETS[widget_id]
        rendered[schema["component"] + ".qml"] = env.get_template(schema["template"]).render(**context, widget_id=widget_id)
    components = ["Bar", "WidgetBase", "WidgetPanel", "WidgetStore", "WidgetButton", "WidgetSymbol", "WidgetIconButton", "WidgetMeter", "CardDecoration", "DesktopScene", "WidgetSlider", *(WIDGETS[key]["component"] for key in source_widgets)]
    components += ["FaceComposition","ClockDial","FaceDrawing","FaceNotes","FaceTasks","FaceCalendar","FaceLyrics","FaceLyricArt","AlbumCover","FaceMedia","ExpressiveButton","MaterialStateLayer","MaterialTile"]
    if desktop:
        for name in ("Desktop.qml", "DesktopFrame.qml"):
            rendered[name] = env.get_template(name + ".j2").render(**context)
            components.append(name[:-4])
        for widget in desktop:
            name = "Desktop" + WIDGETS[widget.id]["component"][6:] + widget.suffix
            template = "DesktopFaceBody.qml.j2" if widget.id!="visualizer" else style_template(widget.id, widget.style)
            body = env.get_template(template).render(**context, widget=widget, face_appearance=resolved_face(widget))
            rendered[name + ".qml"] = re.sub(
                r"(?m)^([A-Z]\w*) \{",
                lambda match: match.group(0) + "\n    property string cardAppearance: " + qml_literal(widget.appearance),
                body, count=1,
            )
            components.append(name)
    rendered["PlaybackControls.qml"] = env.get_template("PlaybackControls.qml.j2").render(**context)
    components.append("PlaybackControls")
    rendered["Playback.js"] = files("qsgen").joinpath("templates/Playback.js.j2").read_text()
    for name in ("Pulse.qml", "PulseTap.qml", "PulsePaint.js", "RollingTime.qml", "WaveSeek.qml",
                 "BarSurface.qml", "BarPath.js", "KaraokeLine.qml", "LyricLookup.qml"):
        rendered[name] = env.get_template(name + ".j2").render(**context)
    components += ["PulseTap", "RollingTime", "WaveSeek", "BarSurface", "KaraokeLine"]
    rendered["Symbols.js"] = (
        "// Shared 24px stroke geometry. Generated as data, not executable user input.\n"
        ".pragma library\n\nvar icons = {\n"
        + ",\n".join(f"    {qml_literal(key)}: {qml_literal(value)}" for key, value in ICONS.items())
        + "\n};\n"
    )
    rendered["qmldir"] = (
        "module QSGen\nsingleton Theme 1.0 Theme.qml\n"
        "singleton Pulse 1.0 Pulse.qml\n"
        "singleton LyricLookup 1.0 LyricLookup.qml\n"
        + "".join(f"{name} 1.0 {name}.qml\n" for name in components)
    )
    rendered["qsgen-project.json"] = project.to_json()
    if native:
        rendered.update(export_shadow(env,context,native))
    rendered["RobotoFlex.ttf"]=files("qsgen").joinpath("assets/RobotoFlex.ttf").read_bytes()
    rendered["RobotoFlex-OFL.txt"]=files("qsgen").joinpath("assets/RobotoFlex-OFL.txt").read_text()
    if "visualizer" in required or project.pulseBar or project.pulseDesktop:
        rendered["cava.conf"] = cava_config(project.pulseInput)
    rendered["README.txt"] = (
        f"Generated by QSGen {__version__} — MIT licensed output.\n"
        "Entry point: shell.qml. Edit Theme.qml for colors; Bar.qml for layout.\n"
        "Typography: Theme.fontFamily/fontSize are defaults; widgets can override fontFamily/fontSize/textStyle/italic/letterSpacing.\n"
        "Desktop.qml holds per-card surface overrides. Roboto Flex is bundled under the included SIL OFL; install other selected fonts separately.\n"
        "Desktop styles are selected in QSGen's widget folders and rendered into Desktop<Name>.qml; changing style keeps the same data keys.\n"
        "Start manually: quickshell -p /path/to/this/folder\n"
        "Apply does not install autostart. Add that command to your compositor's startup config.\n"
        "Launcher needs its configured program; brightness needs brightnessctl.\n"
        "Generic Wayland has no portable workspace API: its workspace widget is a label.\n"
        "Niri workspaces use the niri CLI; system statistics read Linux /proc files.\n"
        "Only enable one tray provider per session. Preview may compete with an existing tray.\n"
        "Notes/tasks are saved under $XDG_DATA_HOME/qsgen/<name>/ (not in this config).\n"
        "Lyrics: new desktop widgets use automatic LRCLIB (track metadata is sent online); Local LRC/Off skip lyrics lookup. Show album cover may load the player's remote image URL.\n"
        "Network uses nmcli; Bluetooth uses BlueZ. Click actions may need optional programs.\n"
        "Session actions require confirmation and are disabled in preview.\n"
        "QSGen desktop widgets: resize/lock in the editor. Material compositions support Alt+drag. Overflow surfaces clip rather than relocating widgets.\n"
        "Material face compositions are in Theme.widgetFaces. useThemeColors derives tonal roles from the palette accent.\n"
        "Theme.qml exports Material bar surface/shape/item/emphasis/motion controls and tonal roles; Bar.qml and MaterialStateLayer.qml remain editable.\n"
        "Motion Off disables decoration; barMotionEnabled controls bar/popover animation separately. Focus progress follows its real deadline.\n"
        "Pulse Studio and visualizers share one optional cava process per shell. Configure the output monitor in cava.conf.\n"
        "Runtime placement is saved separately; a newly generated layout revision overrides old positions.\n"
    )
    if native:
        rendered["README.txt"]+=(
            "DarkShadowShell 7.23 desktop components © 2026 shadowww-dev (MIT). See DarkShadowShell/LICENSE and source.json.\n"
            "QSGen adapts paths, preview controls and storage. Install python3, bash, Google Sans Flex, Material Symbols Rounded and JetBrainsMono Nerd Font.\n"
            "DarkShadowShell/Widgets.qml uses the original motion and sizing. Its visualizers share their own rice-cava feed (cava and pactl or wpctl).\n"
            "DarkShadowShell lyrics follow the shared lookup setting; weather requires a location and curl. Notes and tasks use darkshadow/<instance>/.\n"
        )
    if "controlcenter" in required:
        rendered["README.txt"] += (
            "Control center → Settings edits this project in QSGen. In an export install the qsgen command "
            "or set QSGEN_EXECUTABLE to the absolute path of your QSGen AppImage.\n"
        )
    if project.shellMode == "Caelestia":
        from .caelestia_export import export
        rendered.update(export(project, rendered["shell.qml"], preview))
        rendered["qmldir"] += "CaelestiaFonts 1.0 CaelestiaFonts.qml\n"
        rendered["README.txt"] = rendered["README.txt"].replace(
            "MIT licensed output.", "QSGen MIT components combined with GPLv3 Caelestia; see CaelestiaUpstream/LICENSE."
        )
        rendered["README.txt"] += (
            "Caelestia mode uses the real v2.5.0 shell and its native runtime, on Hyprland.\n"
            "The QSGen bar is inactive; its project layout remains saved for switching back.\n"
            "Both QSGen and Nexus taskbar editors are locked. Desktop controls and Alt+drag remain available.\n"
            "Start this mode manually with: sh qsgen-start.sh (requires qsgen and its private runtime).\n"
            "Do not use the plain quickshell command above: it lacks the private native import and project paths.\n"
            "Stop your previous shell manually first; QSGen never terminates or restarts it.\n"
        )
    return rendered


def write_files(directory: Path, contents: dict[str, str | bytes]):
    directory.mkdir(parents=True, exist_ok=True)
    for name, text in contents.items():
        # All names are internal, never supplied by a project.
        path = directory / name
        path.parent.mkdir(parents=True,exist_ok=True)
        if isinstance(text,bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding="utf-8")
