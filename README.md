**Build your Quickshell desktop visually.**

Create a customizable bar and draggable desktop widgets, preview them with the
real Quickshell engine, and export readable QML you can keep editing yourself.

**Linux · Python + PySide6 · MIT License · v0.12.0**

## What changed from 0.7.0 to 0.12.0?

Compared with 0.7.0, QSGen now has **38 themes instead of 14**, **25 appearance
styles for each of 11 desktop widgets**, **33 separate layout variants**, named
output selection, and more reliable preview/task/window handling.

| Version | Changes |
|---|---|
| **0.7.0 — baseline** | Global and per-widget fonts, sizes, weights, spacing, text/icon controls and individual card surfaces. These controls remain available; they are not new in 0.12. |
| **0.7.1** | Named output selection, logical-size matching and portrait support. Explicit task **Add**, saved scratch notes/tasks retained through automatic preview restarts, and a scrollable long Properties inspector. |
| **0.8.0** | One Desktop folder per widget, searchable/draggable choices and three real content layouts per widget: **33 layouts**, including analog/split clocks, task boards, rings and meters. README and detailed guide separated. |
| **0.9.0** | **15 appearance presets per widget**, independent of content layout. Separate Appearance/Layout selectors, preserved old-project defaults and surface overrides, plus explicit Qt window cleanup to address a shutdown crash. |
| **0.10.0** | Presets rebuilt as visual systems: different headers, grids, glass sheen, layered frames, primary display weights and matching inner controls. Fixed minimum-size media controls and tightened short meter layouts. |
| **0.11.0** | **10 additional styles → 25 per widget**: Ticket, Postage, Spine, Editorial, Paper stack and other distinct shapes/compositions. Adaptive clock sizing, transparent-cutout checks, and pointer tests for relocated headers and task controls. |
| **0.12.0 — this release** | **24 new themes → 38 total**, with 12 new dark and 12 new light palettes spanning all four bar shapes. Reused gallery buttons and deferred editor cleanup, new-palette contrast checks, real bar/card renders for every theme, expanded-gallery navigation tests and this cumulative release summary. |

### Updating from 0.7.0

- Open your saved `.qsgen.json` project normally. Existing notes/tasks,
  typography, widget layouts, geometry and locks remain compatible.
- Projects without a saved appearance keep **Global / custom** styling. Choosing
  an appearance resets that card's custom surface overrides, but keeps its
  content, fonts and placement; subsequent custom values override the preset.
- Original theme IDs and palette values remain unchanged. Theme selection updates
  the shared palette and bar geometry, not your widget data or chosen card styles.
- Restart **Live preview**, or regenerate/re-export and deliberately Apply, to
  receive new QML. Updating the editor does not silently rewrite an applied shell.
- Saved preview data survives automatic restarts within that session; **Stop**
  discards it. Keep permanent data in your applied configuration, not preview.

## 24 new themes — 38 total

The new set includes warm earth tones, cool marine/blue palettes, purple/pink
accents, green/olive desktops and neutral monochrome options. There are now
**22 dark and 16 light themes**. Search and combine light/dark and bar-shape
filters in **Themes**.

| New dark theme | New light theme | Default bar shape |
|---|---|---|
| Solarized Night | Solarized Day | Flat |
| Rose Pine | Rose Pine Dawn | Islands |
| Kanagawa Ink | Kanagawa Lotus | Floating |
| Ocean Deep | Seafoam | Pills |
| Copper Night | Sandstone | Flat |
| Aubergine | Lavender Mist | Islands |
| Monokai | Parchment | Floating |
| Synthwave | Peach Cream | Pills |
| Cybermint | Mint Matcha | Flat |
| Cobalt | Ice Blue | Islands |
| Espresso | Linen | Floating |
| Graphite | Chalk | Pills |

Palettes inspired by named editor themes are adapted interpretations, not exact
upstream ports. Each preset includes colors, height, spacing, corners, margins
and a default bar shape; these remain editable.

![Twelve new dark themes, actual Quickshell renders](docs/screenshots/theme-expansion-dark.png)

![Twelve new light themes, actual Quickshell renders](docs/screenshots/theme-expansion-light.png)

All 14 earlier themes remain available. The new palettes are checked for text,
accent and secondary-text contrast on their opaque base/default card surfaces;
transparent styles and custom colors still depend on the wallpaper and overrides.

## 25 appearance styles for every desktop widget

Open **Desktop** to browse a folder for each widget. Expand a folder, select a
style, and inspect its illustration. **Drag a style onto the desktop**, activate
it with Enter/double-click, or click **Add / use style**. Existing cards also have
a **Properties → Appearance style** selector.

Every widget folder contains **25 appearance systems**: **275 choices across 11
widgets**. Version 0.11 adds actual silhouette and composition differences:
cutout tickets, scalloped stamps, stacked sheets, clipped corners, a vertical
title spine and a bottom-title editorial layout.

### Ten new designs

Brutalist · Terminal · Ticket · Spine · Editorial · Paper stack · Chamfer ·
Postage · Ledger · Duotone

![Ten new styles rendered by Quickshell](docs/screenshots/appearance-presets-new.png)

These are not different names for rounded cards: Spine moves the header to the
left edge; Editorial puts it below the content; Ticket, Postage and Chamfer
change the actual silhouette. Brutalist uses an offset hard shadow; Paper stack
has three sheets. Terminal, Ledger and Duotone use a compact titlebar,
ring-bound paper or a broad diagonal color field. All 25 can be combined with
the independent layout variants below.

### The existing 15 designs remain

Architect · Studio · Soft · Pebble · Capsule · Prism glass · Aurora glass ·
Floating · Wireframe · Blueprint · Noir · Color block · Neon edge · Recessed · Ribbon

![All 25 appearance presets rendered by Quickshell](docs/screenshots/appearance-presets.png)

- **Architect / Blueprint:** technical labels, fine grids, precision edges.
- **Studio / Recessed:** layered inner frames and square inset controls.
- **Soft / Pebble / Capsule:** accent rail, tonal orb or centered title chip.
- **Prism / Aurora:** diagonal glass sheen or a tinted luminous horizon.
- **Floating / Wireframe:** open surfaces, lighter text and outlined controls.
- **Noir:** a quiet inset-tone surface and understated eyebrow label.
- **Color block / Ribbon:** bold header band or a strong vertical accent.
- **Neon edge:** a double accent frame without installing compositor glow rules.

![Light theme appearance rendering](docs/screenshots/appearance-presets-light.png)

Glass and Floating make the background translucent, not the text. Internal task
rows, note actions, media artwork panels, calendar highlights and inset tiles now
follow the same appearance. These are QML surfaces, **not** compositor blur.
Per-card corners, opacity and colors remain editable afterward. Existing preset
IDs are preserved; saved preset selections adopt the refreshed visuals.

Choosing a preset resets that card's custom surface overrides so the preset
actually shows. It keeps notes/tasks, fonts, size, position, locks and the
selected layout. Old projects retain their global/custom appearance until you
choose a preset. Appearance changes support undo/redo.

### Layout variants are separate

The earlier layout variants remain available under **Properties → Layout
variant** and can be combined with any of the 25 appearance presets:

| Folder | Styles |
|---|---|
| Clock | Digital, Analog, Split |
| Calendar | Classic, Day tiles, Minimal |
| Notes | Notebook, Ruled paper, Sticky note |
| To-dos | Checklist, Compact, Progress board |
| System resources | Stat tiles, Meters, Terminal |
| Media | Artwork, Compact player, Cover strip |
| Lyrics | Verse, Quotation, Spotlight |
| Weather | Weather, Weather badge, Temperature banner |
| Battery | Charge, Charge ring, Battery cells |
| Storage | Disk usage, Usage ring, Storage blocks |
| Focus | Focus, Focus ring, Minimal timer |

![Alternative desktop styles rendered by Quickshell](docs/screenshots/rendered-styles-1.png)

![More desktop styles rendered by Quickshell](docs/screenshots/rendered-styles-2.png)

For contributors, each widget has its own layout source folder under
`src/qsgen/templates/desktop/<widget>/`, with one template entry per style.
Layout variants use `schemas/desktop-styles.json`; appearance presets use
`schemas/desktop-appearances.json` and the shared card frame, without duplicating
275 QML files. Generated exports remain flat, editable QML modules.

### Placement and task fixes in 0.7.1

- **Desktop → Output** selects the monitor used by both cards and bar, and
  matches the editor to its logical resolution. **Use editor's screen** chooses
  the monitor containing the editor. This avoids silently placing cards on a
  different, smaller or rotated output.
- Portrait logical resolutions are supported. A mismatch warning explains when
  the selected reference size can cause clamping. Changing outputs invalidates
  old runtime placement overrides.
- To-dos have an explicit **Add** button alongside Enter, and their entry row
  fits its controls. **Save tasks** keeps preview tasks through automatic editor
  restarts; **Stop** discards temporary data. Unsaved task edits can still be lost
  on restart.

![QSGen visual editor](docs/screenshots/layout.png)

## Features

- **Visual bar editor** — drag widgets between left, center and right zones;
  choose a top or bottom bar and flat, floating, islands or pills styling.
- **11 desktop cards** — freely place, resize and lock cards, with grid snapping
  and exact geometry controls.
- **38 themes** — searchable presets with light/dark and bar-shape filters,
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

Original themes: Obsidian · Glacier · Rosewood · Ultraviolet · Porcelain · Terracotta ·
Mocha · Nord Night · Gruvbox · Dracula · Everforest · OLED · Sakura · Latte

The 24 additions are listed [above](#24-new-themes--38-total).

Desktop surfaces offer **Soft**, **Glass** and **Outline** styles.
Glass means translucency; QSGen does not configure compositor blur.

## Installation

### AppImage — Linux x86_64

Download the AppImage and matching SHA-256 file from this repository's
**Releases** page, then run:

```sh
sha256sum --check QSGen-0.12.0-x86_64.AppImage.sha256
chmod +x QSGen-0.12.0-x86_64.AppImage
./QSGen-0.12.0-x86_64.AppImage
```

If FUSE is unavailable:

```sh
./QSGen-0.12.0-x86_64.AppImage --appimage-extract-and-run
```

The editor bundles Python and Qt, but **Quickshell is installed separately**.
Compatibility depends on the build environment: the locally prepared Arch
AppImage has not been verified on older distributions. The included CI workflow
targets Ubuntu 22.04 and includes clean-container checks; consult the release
notes for the specific artifact's validation.

### Run from source

Requires Linux, Python **3.11+**, and a supported PySide6 wheel.
The locally prepared 0.12 AppImage bundles Python 3.13 and PySide6 6.12.1,
independently of the system Python.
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
4. **Add desktop cards.** Open Desktop, choose the intended Output (or **Use
   editor's screen**) to match its logical resolution, then expand a widget folder
   and drag in a style or use **Add starter desktop**. Coordinates are local to that output, not the combined
   multi-monitor desktop.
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
| Square/rounded/transparent appearance presets | Desktop folder, or Properties → Appearance style |
| Analog/split clocks and other layouts | Properties → Layout variant |
| Shared desktop surface style | Desktop toolbar; Bar settings for shared corners/opacity |

Choose **Global** to inherit typography; surface controls use **Inherit** for the
selected appearance preset (or shared settings on Global / custom cards). Existing projects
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
configuration. Explicitly saved preview notes/tasks survive automatic restarts
within that preview session; Stop discards them. Unsaved edits are not preserved.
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

Desktop style tests render every alternative at default and minimum card sizes,
exercise folder search/keyboard/drag-and-drop, verify style-independent saved
notes/tasks, click all three clock styles to open their anchored calendar, and
exercise typing/Add/complete/remove/Save across all three task styles. Wheel and
AppImage checks verify that the nested template folders are included.
Appearance tests render all 25 presets for every widget in dark/default and
light/minimum-size configurations (550 combinations). They check actual QML
radius, background alpha, border width, propagation into the inner widget and
distinct rendered images. Minimum-size media controls and dynamic inner-skin
updates have targeted regression checks. Recreate the contact sheets with
`python scripts/capture-appearances.py`, `--light`, `--new-only`, or `--widget battery`.
Cutout transparency is checked at the pixel level. Pointer tests exercise
locking, dragging and resizing the relocated headers, plus task typing/Add/Save
inside minimum-size Spine, Editorial and Chamfer cards.
Editor lifecycle tests check that closing a window releases its native widget
tree instead of leaving it for interpreter shutdown.

Theme tests render the actual bar plus three minimum-size desktop styles for
**all 38 themes**. New palettes also have numerical contrast and data-preservation
checks; these are not a certification of every transparent/custom combination.
Recreate the theme contact sheets using the runtime-test captures:

```sh
pytest -q tests/test_quickshell_runtime.py -k theme_renders_real_symbols \
  --basetemp=/tmp/opencode/qsgen-theme-renders
python scripts/capture-themes.py --renders /tmp/opencode/qsgen-theme-renders --new-only
```

Build an AppImage from an activated development environment:

```sh
bash packaging/appimage/build.sh
```

See [the guide](docs/GUIDE.md) for architecture, extending widgets, clean-system
packaging checks and compositor verification.

## Current limitations

- One bar and one instance of each widget per surface, on one selected output.
- No simultaneous multi-output layouts, dock builder, autostart editing or QML round-trip import.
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
