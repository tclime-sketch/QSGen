# QSGen

**Build your Quickshell desktop visually.**

Create a customizable bar and draggable desktop widgets, preview them with the
real Quickshell engine, and export readable QML you can keep editing yourself.

**Linux · Python + PySide6 · MIT License · v0.7.0**

![QSGen visual editor](docs/screenshots/layout.png)

## Features

- **Visual bar editor** — drag widgets between left, center and right zones;
  choose a top or bottom bar and flat, floating, islands or pills styling.
- **11 desktop cards** — freely place, resize and lock cards, with grid snapping
  and exact geometry controls.
- **14 themes** — searchable presets with light/dark and bar-shape filters,
  custom colors, and pywal/matugen JSON palette imports.
- **Typography controls** — global font and default text size, plus independent
  widget fonts, sizes, weights, italic style and letter spacing.
- **Individual styling** — text colors, icon visibility, bar-symbol sizes and
  prefixes; per-card backgrounds, borders, corners and opacity.
- **Anchored popovers** — built-in apps, calendar, notes, tasks and session
  controls open beside their bar buttons instead of as normal tiled windows.
- **Real preview** — run generated QML in a temporary configuration, with an
  explicit Stop button.
- **Editable output** — modular QML, project JSON, and optional `qmllint`
  diagnostics.
- **Project workflow** — Save/Open, Save As, undo/redo, and backed-up atomic
  Apply/export.

### Desktop widgets

![Actual generated Quickshell cards](docs/screenshots/rendered-cards.png)

Clock, calendar, notes, tasks, CPU/RAM/network statistics, media, lyrics,
weather, battery, storage and focus timer.

The image above is actual Quickshell rendering with sample notes/tasks.
The editor canvas is a layout illustration, **not** a live QML renderer.

### Themes

![Theme gallery](docs/screenshots/themes.png)

Obsidian · Glacier · Rosewood · Ultraviolet · Porcelain · Terracotta ·
Mocha · Nord Night · Gruvbox · Dracula · Everforest · OLED · Sakura · Latte

Desktop surfaces offer **Soft**, **Glass** and **Outline** styles.
Glass means translucency; QSGen does not configure compositor blur.

## Installation

### AppImage — Linux x86_64

Download the AppImage and matching SHA-256 file from this repository's
**Releases** page, then run:

```sh
sha256sum --check QSGen-0.7.0-x86_64.AppImage.sha256
chmod +x QSGen-0.7.0-x86_64.AppImage
./QSGen-0.7.0-x86_64.AppImage
```

If FUSE is unavailable:

```sh
./QSGen-0.7.0-x86_64.AppImage --appimage-extract-and-run
```

The editor bundles Python and Qt, but **Quickshell is installed separately**.
Compatibility depends on the build environment: the locally prepared Arch
AppImage has not been verified on older distributions. The included CI workflow
targets Ubuntu 22.04 and includes clean-container checks; consult the release
notes for the specific artifact's validation.

### Run from source

Requires Linux, Python **3.11+**, and a supported PySide6 wheel.
From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
qsgen
```

Quickshell and a Wayland session with layer-shell support are needed for live
preview and running the generated configuration, **not** for editing or export.
Hyprland and Niri have compositor-specific workspace support; generic Wayland
does not provide portable workspace switching.

Arch and Nix packaging are included in
[`packaging/arch/PKGBUILD`](packaging/arch/PKGBUILD) and [`flake.nix`](flake.nix).
See the [detailed guide](docs/GUIDE.md) for setup and runtime dependencies.

## Getting started

1. **Build your bar.** Drag widgets from the library into a zone, or load a
   starter layout.
2. **Choose a theme.** Open Themes to select a preset or edit the Palette.
3. **Customize widgets.** Select one and use Properties for fonts, text size,
   colors, icons and widget-specific settings.
4. **Add desktop cards.** Open Desktop, set your monitor's logical reference
   resolution, then drag in cards or use **Add starter desktop**.
5. **Preview.** Use Live preview to inspect actual rendering and system data.
6. **Save your project.** Export QML to a chosen folder, or Apply to your named
   Quickshell configuration.

### Fonts and widget appearance

| What to change | Where |
|---|---|
| Global font and default text size | Palette → Global typography |
| Individual font, size, weight, italic and spacing | Select widget → Properties → Appearance |
| Text color, prefix and icon visibility | Select widget → Properties → Appearance |
| Card background, border, corners and opacity | Desktop → select card → This card's surface |
| Shared desktop surface style | Desktop toolbar; Bar settings for shared corners/opacity |

Choose **Global** to inherit typography or surface settings. Existing projects
keep their explicit text sizes; **Use global size for all bar widgets** opts
them into the global default. Install selected fonts separately and increase
bar/card dimensions when using large text.

**Reset widget appearance** keeps notes, tasks, card placement and widget-specific
settings. Bar and desktop versions of a widget have independent settings.

### Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+O` | Open project |
| `Ctrl+S` | Save project |
| `Ctrl+Shift+S` | Save project as |
| `Ctrl+Z` | Undo project edit |
| `Ctrl+Shift+Z` / `Ctrl+Y` | Redo project edit |

On the desktop canvas, arrow keys nudge selected cards and Delete disables them.
Undo/redo does not revert filesystem Apply/export operations.

## Preview, Apply and Export

| Action | Behavior |
|---|---|
| **Preview** | Launches an owned Quickshell process using a private temporary configuration. Notes, tasks and positions are isolated from persistent data. |
| **Apply** | Writes to `$XDG_CONFIG_HOME/quickshell/<name>/` (normally `~/.config/quickshell/<name>/`), with atomic replacement and a timestamped backup of an existing destination. |
| **Export** | Writes editable QML and project JSON to a chosen folder, with confirmation and backup when replacing an existing folder. |

Apply **does not launch/restart your shell or install autostart**. Set up your
compositor's startup separately. An already-running Quickshell instance may
notice file changes through its own hot reload.

Preview is a real shell connected to desktop services: clicking controls can
change volume/brightness or launch applications. Session power actions are
disabled in preview; a second tray host can compete with your current shell.

Notes and tasks require explicit Save and are stored separately from exported
configuration. Preview data is temporary and disappears when preview restarts.
Weather sends your explicitly entered location to wttr.in; online lyrics lookup
is opt-in. See the [guide](docs/GUIDE.md) for storage paths and privacy details.

**After updating QSGen, restart preview or regenerate your exported configuration
to receive QML changes.** Updating the editor does not silently rewrite it.

## Development

```sh
python -m pip install -e '.[dev]'
ruff check .
QT_QPA_PLATFORM=offscreen pytest -q
QT_QPA_PLATFORM=offscreen qsgen --smoke-test
```

Tests cover validation, generation, persistence, filesystem safety and editor
interactions. Quickshell runtime tests run when it is installed; pointer tests
also require Qt's QML QtTest module. Offscreen checks do not replace native
Hyprland/Niri testing.

```text
src/qsgen/       Application, editor, schemas and QML templates
tests/          Unit, editor and Quickshell runtime tests
packaging/      AppImage and Arch packaging
scripts/        Screenshot capture utilities
docs/           Detailed guide and screenshots
.github/        CI workflow
flake.nix       Nix packaging
```

Build an AppImage from an activated development environment:

```sh
bash packaging/appimage/build.sh
```

See [the guide](docs/GUIDE.md) for architecture, extending widgets, clean-system
packaging checks and compositor verification.

## Current limitations

- One bar and one instance of each widget per surface, on the default screen.
- No multi-monitor editor, dock builder, autostart editing or QML round-trip import.
- QSGen generates its own configuration; it is not a settings panel for an
  arbitrary existing Quickshell setup.
- Some widgets need host services or optional programs such as PipeWire, UPower,
  NetworkManager, `brightnessctl`, `curl` or an MPRIS player.
- No notification-daemon takeover, lock screen or compositor management.

## Contributing

Bug reports and pull requests are welcome. For bugs, include the QSGen version,
distribution, compositor, Quickshell/Qt versions, reproduction steps and relevant
diagnostics. Remove private notes, tokens and personal paths before sharing files.

## Acknowledgments and license

[DarkShadowShell](https://github.com/shadowww-dev/DarkShadowShell) provided
feature/design inspiration. QSGen's implementation is independent; it does not
include that project's source, assets or installer.

Licensed under the [MIT License](LICENSE).
