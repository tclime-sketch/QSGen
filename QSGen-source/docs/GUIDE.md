# QSGen

**Quickshell Config Generator** — visually assemble a desktop bar and draggable desktop cards, preview them with
the real Quickshell engine, and export QML you can keep editing by hand.

For a quick introduction and installation, see the [repository README](../README.md).

## v0.7 — font controls and individual widget styling

- **Palette → Global typography:** pick an installed font, set the default text
  size (8–48px), and see a font sample. **Use global size for all bar widgets**
  switches existing bar widgets to inheritance in one undoable edit.
- **Select a widget → Properties → Appearance:** choose a separate font or
  check **Global**, set its text size (**Global** / 1–96px), weight, italic
  style, letter spacing, text color and icon visibility. Bar widgets also have
  a vector-symbol size, custom prefix, automatic/fixed width and alignment.
  Settings for a desktop card and its matching bar widget remain independent.
- **Desktop → select card → This card's surface:** set that card's background,
  border color/width, corners and opacity independently. **Global** / an empty
  color field restores the shared card styling. Zero gives square corners,
  no border or a transparent background, as appropriate.
- **Reset widget appearance** resets styling, not notes, tasks, widget-specific
  settings, position, card dimensions or locks. All appearance edits support
  project undo/redo and survive Save/Open/export.

Existing projects retain their explicit font sizes. New bar widgets inherit the
global size; desktop cards keep their larger, widget-specific defaults.
Text sizes are logical pixels; the desktop clock may shrink to fit a short card.
Increase bar/card height when choosing large fonts. Utility headings and
secondary captions retain their own sizes for visual hierarchy. The editor
illustration and generated QML both use the typography settings.
Fonts are not bundled or installed: install the chosen family on the computer
running Quickshell; Qt falls back if a family is unavailable.

### Themes, undo/redo and reliability

- **Eight new themes:** Mocha, Nord Night, Gruvbox, Dracula, Everforest, OLED,
  Sakura and Latte. The gallery now has **14 presets**, with text search,
  light/dark filters and bar-shape filters.
- **Project undo/redo:** use the header arrows, Ctrl+Z, Ctrl+Shift+Z or Ctrl+Y.
  Includes themes, widget settings, ordering and desktop placement. History is
  limited to 100 states and resets when opening another project. It does not
  undo Apply/export or edits in a running Quickshell instance.
- **Better saving:** Save reuses the current path; Save As is Ctrl+Shift+S.
  Unsaved projects offer Save / Discard / Cancel, and the window title marks
  unsaved changes. Keyboard Save commits the field you are currently editing.
- **Reliability fixes:** unchanged fields no longer turn presets into Custom;
  bar-zone toggles cannot accidentally change desktop widgets; repeated
  notes/tasks saves correctly distinguish the saved revision from newer edits.
  Resource stats preload their baselines and handle counter resets. Weather
  refreshes when its location changes, ignores stale replies and switches
  units without another network request. The desktop calendar footer fits
  even at the minimum card size.

### Anchored popovers and desktop cards

**Bar utilities no longer open normal, tiled application windows.** Apps,
calendar, notes, tasks and session controls use compact Quickshell `PopupWindow`
surfaces anchored to their actual button. They open below a top bar or above a
bottom bar, slide/flip at screen edges, dismiss on outside click or Escape, and
only one is open at a time. The clock's calendar is anchored to the clock, not a
hidden helper item. External programs (e.g. Bluetooth managers) remain external
applications; QSGen cannot turn their windows into popovers.

![Actual generated desktop cards](screenshots/rendered-cards.png)

Desktop cards have been redesigned with 24px corners, softly tinted surfaces,
icon chips, quieter hover-revealed placement controls, two-tone clock digits,
custom task rows, pill actions, media artwork/playback controls and inset system
tiles. Choose **Soft**, **Glass** or **Outline** in the Desktop toolbar.
Card corners and opacity can be adjusted under **Bar → Desktop cards**.
Glass means translucency; QSGen does **not** install blur rules or modify your
compositor. Existing card positions, locks, notes and tasks are preserved.

The earlier Apps double-toggle fix and full-height bar click targets are
retained, with actual pointer-event regression tests.

After updating QSGen, restart **Live preview**, or regenerate/re-export your
configuration to get the corrected QML. Updating the editor does not silently
rewrite an existing exported or applied configuration. Legacy projects in
External launcher mode still require their configured program; switch
Launcher → Application launcher to **Built-in** to avoid that dependency.

![Desktop widget editor](screenshots/desktop.png)

The **Desktop** tab adds real, freely placed cards: clock, calendar, notes,
to-dos, CPU/RAM/network, media, lyrics, weather, battery, storage and focus timer.
Drag from the library, double-click to auto-place, or use **Add starter desktop**.
Drag cards to move, use the bottom-right corner to resize, and edit exact
coordinates in Properties. Grid snapping, arrow-key nudging, Delete-to-disable,
placement locking and reference-screen sizes are included.

The bar now has a **built-in searchable app launcher** (no fuzzel needed), a
clickable clock/calendar, pointer tooltips, direct drag reordering and
Move earlier/later buttons. Overflowing zones have a horizontal scrollbar and
support dragging and **Shift+wheel**, so controls no longer become unreachable.
New projects detect Hyprland/Niri from the session environment; the Bar inspector
still lets you choose explicitly. Generic Wayland is honest about lacking a
portable workspace-switching API.

![QSGen layout editor](screenshots/layout.png)

![QSGen theme gallery](screenshots/themes.png)

This version replaces the earlier UI: graphite surfaces, restrained sage accents,
compact property groups, accessible custom toggles and a font-independent vector
icon set. Themes have a dedicated full-size gallery. The layout illustration is
a **960px composition scaled to fit**, not a desktop screenshot or live renderer.
It uses the same icons and zone-allocation rules as exported QML.

The exported bars are rebuilt too: 32–38px presets, lighter borders, balanced
spacing, real previous/play/next media buttons and space-aware side zones that
no longer clip everything into fixed thirds. Existing projects keep their
settings; choose a new preset to adopt the redesigned palette and geometry.

- One top/bottom bar with left, center and right zones; drag to add/reorder/move.
- Twenty-one toggleable widgets: clock, workspaces, active title, system tray,
  battery, CPU/RAM/network statistics, media controls, launcher, volume,
  brightness, **lyrics, to-dos, notes, calendar, focus timer, weather, storage,
  network, Bluetooth, clipboard and session/power**.
- Searchable widget library with category filters, direct canvas drops, a widget
  icon browser, and Everyday / Deep work / Now playing / Minimal starter layouts.
- Schema-driven property inspector: typography, width, text alignment, icon/prefix,
  time formats and widget-specific properties.
- Fourteen visual theme presets: **Obsidian, Glacier, Rosewood, Ultraviolet,
  Porcelain, Terracotta, Mocha, Nord Night, Gruvbox, Dracula, Everforest, OLED,
  Sakura and Latte**, with search and light/dark/shape filters.
  Four real bar shapes: **flat, floating, islands and pills**. Presets change
  colors, inset, height, corners and borders without replacing your widgets.
  Custom colors/alpha/font/radius, color pickers, pywal and matugen JSON imports.
- Real temporary Quickshell preview with debounced restarts and explicit Stop.
- Separate **Apply**, with atomic directory replacement and timestamped backup.
- Modular QML export with asynchronous `qmllint` diagnostics.
- Save/open `.qsgen.json` projects. Exports also include `qsgen-project.json`.
  Version-one/two projects migrate without adding cards or changing their bar
  geometry. Existing external launcher commands are kept in External mode.

Inspectors are scrollable and diagnostics are collapsible. Theme thumbnails use
the actual preset colors, symbols, geometry and layout allocator—not placeholder
colored rectangles. Renamed themes retain their original stable project IDs.

This is a **general configuration builder**, not a settings panel for an existing
shell. Its center canvas is a layout illustration, **not** a QML renderer.
Click **Preview** to see actual rendering and live system data.

## Run from source

Linux, Python 3.11+, and a supported PySide6 wheel are required.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
qsgen
```

Install **Quickshell 0.2.1+** separately (0.3.2 is used for local engine checks).
It is a host dependency, **not bundled into QSGen**. Real preview requires a
Wayland session with layer-shell support. The editor works without Quickshell.
Qt 6 `qmllint` is optional; install `qt6-declarative` on Arch.

### Other dependencies

| Widget | Runtime |
|---|---|
| Workspaces | Hyprland native IPC; Niri `niri` CLI; generic Wayland label only |
| Active title | Hyprland IPC or compositor foreign-toplevel support |
| Tray | D-Bus StatusNotifier support; avoid multiple tray providers |
| Battery | UPower |
| CPU / RAM / network | Linux `/proc`; network is aggregate receive throughput excluding loopback |
| Media | An MPRIS player on the session D-Bus |
| Volume | PipeWire |
| Brightness | `brightnessctl` and permission to change backlight |
| Launcher | Built-in desktop-entry search by default; optional external program/JSON argv |
| Lyrics | MPRIS player; local `.lrc` file, or explicitly selected LRCLIB lookup |
| Notes / to-dos / calendar / focus | Qt Quick Controls; `mkdir` (coreutils) for explicit note/task saves |
| Weather | `curl`, wttr.in internet access, an explicitly entered location |
| Storage | `df` (coreutils) |
| Wi-Fi / network | NetworkManager `nmcli`; `nm-connection-editor` for the default click action |
| Bluetooth | BlueZ / Quickshell.Bluetooth; `blueman-manager` for the default click action |
| Clipboard | CopyQ by default (`copyq toggle`); configurable program and argv |
| Session / power | `loginctl` / `systemctl`; requires action selection and confirmation |

Missing hardware/services show a fallback; they do not prevent export.

### Productivity and media utilities

- **Clock** is live and opens a calendar on click. Calendar is also available
  as its own bar button or desktop card.
- **Notes** opens an editable scratchpad. Click **Save note** to persist it.
- **To-dos** opens a task list: add with Enter, tick to complete, remove with ×,
  then click **Save tasks**. Task edits are intentionally explicit-save.
- Notes/tasks use `$XDG_DATA_HOME/qsgen/<config-name>/` (fallback
  `~/.local/share/qsgen/<config-name>/`). Re-exporting or applying a bar does
  **not** overwrite this personal data. Starter text/tasks only seed a new list.
  Invalid/unreadable saved data is preserved, and writes are disabled rather
  than silently replacing it. Close without saving discards unsaved utility edits.
- **Focus timer:** click to start/pause, right-click to reset. It alternates work
  and break durations and pauses at each boundary. No notification/DND takeover.
- **Lyrics:** choose a local LRC file for offline synchronized lines, or explicitly
  choose **LRCLIB (online)** to send the playing artist/title/duration to
  `lrclib.net`. Local LRC supports multiple timestamps and `[offset:…]` metadata.
  Plain, unsynchronized lyrics display their first nonempty line. The first
  MPRIS player is used. No online lookup is made in Local LRC or Off mode.
- **Weather:** no IP geolocation. Entering a location enables requests to
  `wttr.in` (initially, then every 20 minutes). Leave the location blank to
  disable requests. Celsius/Fahrenheit are configurable.
- **Session & power:** a click opens a popover, then an action must be selected
  and confirmed. All session actions are disabled in preview.

Bar widgets use anchored, click-open popovers; Desktop widgets are real inline
cards. Neither replaces your compositor's settings application.
Network/Bluetooth buttons open external managers; clipboard does not capture or
store clipboard contents itself. Nothing installs optional programs automatically.

### Desktop placement and personal data

- Choose **Desktop**, set the reference size to match your monitor's **logical**
  resolution, then add cards from the library. One instance of each card is
  supported, independently of the corresponding bar widget.
- The editor records geometry in logical pixels. Dragging commits on release
  (not every mouse move); the inspector can also edit left/top/width/height.
  Snap is 16px; arrows nudge 16px with snap or 1px without, and Shift multiplies
  the step by ten. Locked cards ignore moves/resizes.
- Exported cards use individual **bottom-layer** Wayland surfaces with
  `ExclusionMode.Ignore`: normal windows cover them, and they reserve no desktop
  work area. Input focus is on demand, so a note does not steal focus on launch.
  Drag a runtime card's header or bottom-right corner; the header's lock icon
  appears on hover. **Lock** freezes placement; click its persistent lock icon
  to unlock. The editor's lock checkbox is always available.
- Runtime positions/sizes/locks are saved after gestures to
  `$XDG_DATA_HOME/qsgen/<name>/desktop-layout-<widget>.json`. A newly authored
  layout revision overrides older runtime positions. Runtime gestures do not
  rewrite the exported config or update the editor's JSON project.
- Desktop notes and to-dos use **separate** `desktop-notes.json` /
  `desktop-todos.json` files, avoiding competing unsaved edits with bar popups.
  Use the Save buttons for content; personal data survives Apply/export.
- Cards target the default screen. On smaller screens they are clamped on-screen;
  this can cause overlap, so use the matching reference size and rearrange them.
  Multi-monitor placement is not yet implemented.

## Preview, Apply and Export are different

### Preview

**Preview** writes only to a private `qsgen-preview-*` temporary directory, then
launches `quickshell -p <temporary-path>`. Changes restart **only that owned preview
process group**, after 600 ms. Stop, normal exit, SIGINT and SIGTERM clean up the
preview and temporary files. No process can guarantee cleanup after SIGKILL or
power loss.

Preview never reads or replaces your real configuration. However, it is a real
bar: it reserves screen space, connects to desktop services, and its controls
can change volume/brightness or launch your configured program if clicked.
Enabling the tray shows a warning because a second tray host may compete with
the running shell.

Notes, tasks and desktop positions in preview read/write **only the preview's temporary directory**.
Stopping/restarting preview discards those temporary edits; real saved notes and
tasks are never loaded into the preview. Utilities otherwise use their real
services, subject to the explicit online opt-ins above.

### Apply

**Apply does not run Quickshell, restart your shell, install autostart, or change
your compositor configuration.**

1. Validate and generate files into a hidden staging folder on the destination
   filesystem.
2. Flush the files and atomically replace
   `~/.config/quickshell/<name>/` using Linux `renameat2(RENAME_EXCHANGE)`.
3. Keep the old folder at `<name>.backup-<UTC timestamp>/`.

`XDG_CONFIG_HOME` is respected. The old directory remains available throughout
replacement; a failed backup rename rolls back the swap. On filesystems without
atomic exchange support, replacement fails safely instead of falling back to
deleting the old config. Symlink destinations are refused. Backups preserve the
entire previous directory, including files QSGen did not generate.

The UI reports **“Applied. Changes will appear after reboot.”** Editing again
changes the button to **Re-apply**. This assumes your compositor/session already
starts that named config; QSGen does **not** register an autostart entry. You must
set up startup separately once.

Advanced users may stop the current shell manually, then run:

```sh
quickshell -c qsgen
```

This is informational only; QSGen never executes it on Apply.

**Hot-reload caveat:** Quickshell controls its own filesystem watching. QSGen
does not signal any existing instance, but cannot promise that an instance
already watching the same path will not notice a directory replacement. The
“after reboot” message describes QSGen's activation policy, not a way to disable
another process's hot reload. Use a distinct config name for strict isolation.

### Export

Choose a destination **folder name** in Export. Existing destinations require
confirmation and receive the same backup/atomic replacement protection.
The output contains:

```text
shell.qml                 # entry point
Bar.qml                   # three zones and widget property values
Theme.qml                 # singleton with a colors object
WidgetBase.qml            # shared typography
WidgetPanel.qml           # button-anchored, keyboard-friendly PopupWindow
WidgetStore.qml           # explicit, atomic personal-data saves
WidgetButton.qml          # theme-aware utility controls
WidgetSymbol.qml          # vector icon renderer; no Nerd Font dependency
WidgetIconButton.qml      # compact, accessible icon controls
Symbols.js                # shared stroke geometry
Desktop.qml               # optional card instances and authored placement
DesktopFrame.qml          # layer surface, dragging/resizing/locking
Desktop<Name>.qml         # inline card body, generated only when enabled
WidgetClock.qml           # one component per enabled widget
Widget… .qml
qmldir                    # singleton + local component registrations
qsgen-project.json        # reopen in QSGen
README.txt
```

QML uses separate imports, normal bindings and readable comments. Strings and
argv values are quoted as data, never evaluated as QML or passed through a
shell. Only enabled widgets and their service imports are emitted.
Generated output is MIT licensed.

After export, Qt 6 `qmllint` runs in the background if available. Its warnings
appear in the diagnostic pane; missing Quickshell import metadata can produce
tooling warnings even for valid runtime QML. Export is not blocked by lint
warnings. Qt 5's similarly named tool is only a fallback; prefer Qt 6.

## Architecture and extending it

**Why Python + PySide6 / Qt Widgets?** Native Linux controls, mature drag/drop,
no browser runtime, and the same Qt family as Quickshell. Qt Widgets keeps the
editor independent from Quickshell's specialized QML imports. Jinja2 renders
source text; a validated Python model separates state from presentation.

```text
src/qsgen/
  model.py                 # project model and typed value validation
  schemas/widgets.json     # id, category, properties, types, defaults, template
  schemas/themes.json      # color and bar-geometry presets
  schemas/desktop.json     # available cards, sizing constraints and templates
  desktop.py               # placement/clamping/reference-screen rules
  themes.py                # preset and starter-layout application
  visuals.py               # shared symbol geometry and space allocation
  generator.py             # pure model → filename/text map
  templates/               # readable QML templates
  services.py              # atomic install and qmllint
  preview.py               # isolated process-group ownership
  ui/                      # library, layout canvas, inspector
tests/
packaging/{appimage,arch}/
.github/workflows/ci.yml
flake.nix
```

Add a widget by adding a schema entry and a QML template. No central dispatch
switch or GUI code change is needed. Example entry:

```json
{
  "id": "clock",
  "label": "Clock",
  "category": "Information",
  "component": "WidgetClock",
  "template": "WidgetClock.qml.j2",
  "sample": "12:34",
  "zone": "center",
  "props": {
    "format": {
      "type": "string",
      "default": "HH:mm",
      "label": "Qt date/time format"
    }
  }
}
```

Supported property types: `string`, `integer` with bounds, `boolean`, `color`,
`enum`, `stringList`, `font`, `multiline`, `file` and `directory`. Shared
properties are declared under `common`. Templates inherit
`WidgetBase`; generated `color`/`width` values map to `textColor`/`preferredWidth`.
There is deliberately no arbitrary-QML property type.

Palette import accepts pywal's `special`/`colors`, a flat
`background`/`foreground`/`accent`/`muted` object, or matugen's `colors.dark`
containing `background`, `on_surface`, `primary`, `outline` (hex strings or
objects with `default`). Other palette formats need conversion to one of these.

## AppImage (x86_64)

The GitHub Actions workflow builds on **Ubuntu 22.04 / Python 3.12** with pinned
PySide6 6.8.3, uploads the AppImage plus SHA-256 checksum, and gates the artifact on
GUI smoke tests inside **fresh Ubuntu 22.04 and 24.04 containers without Qt,
PySide or Python installed**. The clean tests install only display/driver
libraries, fonts and Xvfb, then exercise the actual AppImage's GUI, every widget
inspector, resources and generator using XCB.

Download the `QSGen-x86_64-AppImage` workflow artifact after a successful run:

```sh
chmod +x QSGen-0.7.0-x86_64.AppImage
./QSGen-0.7.0-x86_64.AppImage
# Without FUSE:
./QSGen-0.7.0-x86_64.AppImage --appimage-extract-and-run
```

**Qt deployment:** this uses PyInstaller's official PySide6 deployment hooks as
the equivalent of linuxdeploy + its Qt plugin. They collect the embedded Python
interpreter, matching wheel Qt libraries, XCB and Wayland platform plugins,
image plugins and their ELF dependencies. A build check fails if either platform
backend or the application schemas/templates is absent. `appimagetool` then
packages the AppDir. The unused TIFF importer is omitted to avoid its legacy
`libtiff.so.5` dependency.

Mixing system Qt from linuxdeploy with the PySide wheel's Qt can break private
ABIs; we intentionally use only one matching Qt distribution. The AppImage does
not require system Qt, but does require a compatible glibc (2.35+) and host
graphics/Wayland/X11 libraries. Host tools such as Quickshell and qmllint get a
sanitized environment, so bundled Qt plugins/libraries do not leak into them.
Upstream wheel license notices are included under `usr/share/licenses/qsgen`;
Qt/PySide remain under their respective upstream LGPL/commercial licenses.

Build locally on Ubuntu 22.04 using the packages in the workflow:

```sh
python -m pip install -r packaging/appimage/requirements.txt
python -m pip install --no-deps .
bash packaging/appimage/build.sh
```

`appimagetool` is checksum-pinned. If its upstream continuous asset changes, the
build fails closed: review the release and update the SHA-256 in `build.sh`.
Local builds on newer distributions inherit their glibc baseline and are not
portable substitutes for the CI build.

### Arch / AUR

`packaging/arch/PKGBUILD` is a local recipe and publishing hint, **not an existing
AUR package**. Before publishing, replace the repository placeholder and use a
versioned source URL with a real checksum. Its local-source instructions assume
you have initialized/committed this repository.

### Nix

```sh
nix run .
nix develop
```

`flake.nix` supplies native Python/Qt packaging for x86_64/aarch64 Linux.
Run `nix flake lock` and commit the resulting lockfile when adopting it; Nix is
not required to build the AppImage. Install Quickshell separately for preview.

## Development and test coverage

```sh
ruff check .
QT_QPA_PLATFORM=offscreen pytest -q
QT_QPA_PLATFORM=offscreen qsgen --smoke-test
```

Tests cover model validation, malicious strings, all widget/compositor templates,
palette imports, atomic backup/rollback, symlink rejection, Apply never spawning
a process, preview restart/process-group cleanup, editor reordering/toggling,
and Apply/Re-apply states. Optional Qt 6 `qmllint` tests check generated syntax.
When Quickshell is installed, an offscreen real-engine test loads all widgets;
it substitutes a `FloatingWindow` for `PanelWindow` because offscreen has no
Wayland layer-shell backend. All four bar shapes are exercised, along with
actual utility popovers, note/task saves in normal and preview modes, corrupt
data preservation, LRC parsing/local-file loading, calendar leap years and focus
reset behavior. This is **not** an end-to-end compositor test.

UI tests render at 1080×720, 1440×900 and 1920×1080, exercise the real mouse/
keyboard toggles and theme buttons, and check that default widgets are not
clipped in the canvas. Real-engine tests capture each of the 14 themed bars
offscreen and verify non-overlapping zones at 1280px. The test only substitutes
the native window surface, not the widget rendering or layout calculations.
Additional tests drag and resize cards using actual Qt input events, verify
locking and independent bar/desktop properties, capture all 11 generated card
bodies in Quickshell, check runtime placement persistence/revision overrides
and preview isolation, launch a controlled test desktop entry only on explicit
selection, and verify overflowing bar zones remain scrollable.
When the Qt 6 QtTest QML module is installed, pointer tests click the generated
bar (including top-edge hit areas), verify popup open/close state, and check
external actions execute once without displaying the built-in launcher.
Popup tests additionally verify button anchors, top/bottom direction, compact
rendered dimensions, one-popover-at-a-time behavior, clock/calendar anchoring
and Escape from the focused search field. Card captures exercise all three
surface styles, with the existing persistence/isolation checks.
Regression coverage also checks bounded undo/redo and branching history,
history reset on Open, composed theme filters, unchanged-field handling,
Save/Save As and unsaved-dialog outcomes, Ctrl+S with a focused field,
keyboard undo/redo, repeated/asynchronous note/task saves, resource counter
resets and weather location/unit changes using a local fake provider (no
network requests).
Typography tests inspect actual generated caption fonts, inheritance, weight,
italic style and letter spacing, then render all desktop card bodies with
custom fonts and surfaces. UI tests exercise font pickers, global-size adoption,
appearance reset, independent surface styling and undo/redo. Old projects retain
explicit sizes; invalid appearance values are rejected.

Recreate the editor screenshots with `python scripts/capture-ui.py`. Run
`python scripts/capture-rendered.py` to capture actual generated QML offscreen:
the contact sheet uses sample notes/tasks but real clock/system data. Both
scripts leave the user's config untouched.

Before a release, manually verify on Hyprland and Niri:

- Preview/Stop and debounced changes, without touching an existing config.
- Workspace activation, title updates, tray menus, media actions, volume,
  battery, brightness, and actual bar transparency/clipping.
- Apply backup, unchanged running shell, session autostart after restart.
- The packaged AppImage on a Wayland desktop without system Qt.
- Bottom-layer card stacking, on-demand note input, runtime dragging/resizing/
  locking and position persistence on both compositors.
- Popover placement near screen edges, outside-click dismissal and keyboard
  focus on both compositors. Offscreen tests cannot replace compositor testing.

### Deliberate v0.7 limits

Single bar and desktop cards on the default screen; one instance per widget per
surface; centered middle zone
and bounded side zones; genuine overflow scrolls instead of overlapping.
No docks, multi-monitor editor or autostart editing. Canvas samples are not
live data. Niri workspaces poll once per second; active title depends on protocol
support. Media uses the first MPRIS player. Notification counting is deferred:
claiming the session notification service would interfere with existing daemons.
Fourteen built-in themes; no palette-generating external commands are executed.
Edits to exported QML do not round-trip back into the editor; reopen the JSON
project to change its schema state. Run only one editor against a given target.

## Design reference and desktop coverage

[DarkShadowShell](https://github.com/shadowww-dev/DarkShadowShell) was used as a
feature/design reference for useful desktop building blocks, bar shapes,
productivity tools and discoverable settings. QSGen's implementation is
independent: no DarkShadowShell source, assets, installer or system-wide
configuration changes are included.

The current set covers launching, workspaces, window context, date/time,
productivity, media, hardware status, connectivity and explicit session actions.
A complete desktop can also need notification history, a lock screen, wallpaper
management, screen capture, audio-device switching, accessibility and monitor
configuration. Those are **future integrations**, not placeholder buttons:
they need service ownership, compositor-specific APIs and additional safety work.
QSGen deliberately does not take over a notification daemon, change system
settings or install another shell when you pick a widget or theme.

## License

MIT. Contributions welcome.
