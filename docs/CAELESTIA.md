# Caelestia integration

Choose **Caelestia** using **Project shell**, always visible below the main
toolbar. This is an undoable project edit that preserves desktop widgets and the
saved QSGen bar. It opens **Desktop**, selects Hyprland and starts a private
scene. **Caelestia settings** opens the original Nexus controls directly.
Settings changes remain a draft until **Keep changes**; **Discard** leaves those
settings unchanged. Keep or discard an open draft before using the shell
switcher. None of these actions applies or restarts an installed shell.
Opening **Desktop** starts a private
offscreen scene; it never opens another desktop window.
The editor switches its Bar workspace to **Shell**, showing frames captured from
the actual preview rather than continuing to draw the saved QSGen bar.
The **Desktop placement canvas shows the same actual scene**: Caelestia's
wallpaper/bar plus the real QML of your desktop widgets, not a painted imitation.
Drag widgets or their selection edges directly over that scene. Coordinates
refer to the fixed logical output size displayed above the canvas.
Desktop placement also remains editable while the shell-mode draft is open.
Widgets added or moved in the editor are rebased into that draft and its preview.
Discarding Settings restores its shell settings, not explicit editor edits.
In Caelestia mode, widget edits reload QML in the existing sandbox instead of
restarting the renderer for each change.

Caelestia mode is **Hyprland-only**. Its original `v2.5.0` modules and native
plugins run inside the same generated `ShellRoot` as QSGen desktop widgets:
background, drawers/bar, tray, notifications, launcher, lock, shortcuts, battery
monitor and idle monitors. This is not a recreated bar or a second shell process.
The former QSGen bar layout remains saved for switching back.

All QSGen taskbar editors, Nexus Taskbar routes and taskbar subpages are locked.
Desktop widgets retain their own styling, independent copies, notes/tasks,
placement and dragging. QSGen compositions use **Alt + left-drag**; original
DarkShadowShell widgets retain their own drag interaction. Normal QSGen mode is
unchanged.

## Nexus inside existing Settings

The actual upstream `Nexus.Pages`, `NexusState`, `PageCompRegistry`, page bodies,
controls and services are used inside the existing DarkShadowShell-derived
QSGen Settings chrome/navigation. Updates and Plugins remain the upstream
placeholders. No replacement implementations were added.
Nexus sections are grouped into Appearance, Shell & behavior, Live devices and
Information. The original page body fills the remaining window height and
handles its own scrolling, instead of sitting in a fixed-height settings card.

Shell settings, colour scheme and wallpaper selection use private project draft
files and are carried in project JSON. Native edits keep upstream's atomic,
debounced persistence; Keep waits for the save before closing. Bar settings are
also rejected by Python validation. Immediate network/Bluetooth/audio actions
affect the system and **cannot** be undone with Discard; the host labels this
distinction. Device pages are not instantiated while preview is enabled.

## Preview and Apply

Full-shell preview is a **windowless private Hyprland output**, not a second shell
on the user's real desktop. Bubblewrap supplies a private process namespace,
session D-Bus, writable scratch storage, read-only host filesystem, no network,
no system bus, no host audio sockets, no input devices and no DRM display
devices. Only GPU rendering devices are exposed: **the user's Wayland display
socket is not mounted**. An unchanged private labwc/wlroots headless parent
provides the EGL allocator that Hyprland's Aquamarine backend requires.
Hyprland then replaces its initial Wayland output with a fixed-resolution
`QSGen-Editor` headless output before Caelestia starts. Neither parent's window
size nor editor resizing can clamp or rescale the authored widget geometry.
Notification/tray ownership, lock/power operations and application launches
therefore stay inside the sandbox. Real media playback control is not available
in this isolated mode; normal QSGen preview retains its existing playback opt-in.

`bubblewrap`, `dbus-run-session` and Hyprland are required for full-shell
preview, along with the bundled offscreen parent described below. Frame capture runs inside the private
compositor, never against the installed desktop. AppImage-mounted private
runtimes are explicitly mounted read-only inside the sandbox, even when their
original location is under `/tmp`.
The private parent bundle includes `qsgen-capture`; `grim` is only used by the
optional diagnostic/test PNG capture path.
Preview handles both legacy and Lua Hyprland configurations. Stopping preview
terminates only the owned sandbox process group.
Startup failures and automatically started inline scenes are also reported to
Settings so its preview button, device-action guards and diagnostics reflect
the actual process state. Discard restores the pre-draft preview session.

The inline viewer uses a persistent Wayland screencopy client with two shared
pixel buffers, not a new screenshot process or PNG/PPM file per frame. A
versioned sequence header publishes complete buffers; the editor copies the
latest stable frame into an owned image and skips frames changed during a read.
The native-scene canvases are frame-driven, without redundant illustration
animation timers. Capture is capped at 60 FPS; actual refresh rate depends on
the GPU and output size. The authored resolution and widget pixels are unchanged.

Dragging and resizing send preview-only geometry packets directly to the real
widget surfaces. Placement does not regenerate or reload QML; style and widget
structure changes still use Quickshell's native reload. Project geometry is
committed on release, and Escape restores the original placement.

Apply still uses backed-up atomic directory replacement and **never executes a
shell command**. After manually stopping the previous shell, the exported
Caelestia configuration can be started with:

```sh
sh /path/to/export/qsgen-start.sh
```

QSGen and its private runtime must be available. Do not use the plain
`quickshell -p` command for this mode: it omits native import/library and private
project-storage paths. No autostart entry is installed.

## Provenance and adapter boundaries

All 491 upstream files are pristine in `src/qsgen/Caelestia/` and are verified
against `src/qsgen/caelestia-source.json`. Generated exports retain the same files
under `CaelestiaUpstream/`, plus a separate working copy of the QML modules.
`src/qsgen/caelestia_export.py` identifies each generated-copy adapter:

- explicit project config/state/cache paths;
- settings entry points routed into QSGen Settings;
- Nexus taskbar navigation guards;
- no automatic Hyprland rules/shortcuts from the Settings draft process.

Three native path helpers are adapted **only in a separate build copy**:
`Config/common.cpp`, `Images/imagecacher.cpp`, `Services/lyrics.cpp`.
Everything else, including Quickshell and M3Shapes, is built from unchanged
pinned sources. Runtime font loaders register the required genuine fonts
privately instead of installing system fonts.

The private CLI uses the actual pinned upstream Python package. Its wrapper
scopes paths, disables the separate CLI shell-install/restart commands, and
provides a private `cli.json` with propagation to other apps/terminals turned off.
Changing shell colours therefore does not recolour GTK, Chromium, terminals,
the installed compositor configuration, or other applications.

## Build the private runtime (Arch x86-64 build host)

No commands below install system packages or restart anything. The host needs
the normal C/C++/Qt build toolchain and its Arch signing keyring.

```sh
R=build/caelestia-private
python packaging/fetch-caelestia-deps.py "$R"
python packaging/fetch-caelestia-qt.py "$R"
.venv/bin/python -m pip install --target "$R/build-python" meson==1.12.1
.venv/bin/python packaging/build-caelestia-native.py "$R"
python packaging/fetch-caelestia-fonts.py "$R"
python packaging/bundle-caelestia-runtime.py "$R" build/caelestia-runtime-bundle
python packaging/bundle-caelestia-offscreen.py "$R" build/caelestia-offscreen-bundle
```

The bundle destination must not exist; the tool refuses to overwrite it.
Use `QSGEN_CAELESTIA_RUNTIME=/absolute/path/to/bundle` to select it for development
and `QSGEN_CAELESTIA_PARENT=/absolute/path/to/offscreen-bundle`, or pass both
variables to `packaging/appimage/build.sh` to include them in an AppImage.
The parent bundle is stored as `caelestia-runtime/offscreen/` inside the package.
A private runtime can alternatively live in
`$XDG_DATA_HOME/qsgen/runtimes/caelestia-v2.5.0/`.

Qt **6.11.2** matches the version in Caelestia's pinned nixpkgs input. Archive
signatures, source SHA256s, fonts, native adapter checksums and runtime file
checksums are retained in manifests. The bootstrap records the remaining native
package versions selected by the build host. It does not claim compatibility
with older glibc hosts than those packages support.

Retain the downloaded source archives, build scripts and manifests as
corresponding source when distributing binaries. Qt source is available from
`https://download.qt.io/official_releases/qt/6.11/6.11.2/submodules/`;
the dependency source URLs and pins are recorded in the bootstrap and upstream
`flake.lock`. Fonts and third-party libraries keep their own license notices.

## Nested integration test

The test helper injects input only into the sandbox's Wayland compositor:

```sh
python packaging/build-caelestia-test-input.py build/caelestia-private/input-helper
QSGEN_TEST_NESTED=1 \
QSGEN_TEST_POINTER="$PWD/build/caelestia-private/input-helper/qsgen-test-pointer" \
.venv/bin/python -m pytest -q tests/test_caelestia_nested.py
```

The Lua-Hyprland test uses the standard virtual-pointer/keyboard protocols and
Hyprland's cursor dispatcher. Test-only child input settings prevent real
parent-window input from competing with automation. Upstream hover preferences
keep modal drawers off the drag target; exported projects keep upstream defaults.
The test verifies real pointer dragging, unchanged widget dimensions, independent
note copies, original DarkShadow notes/tasks, both visualizers' click-through
masks, the original notification service and private StatusNotifier tray
ownership. See the [development validation record](VALIDATION-CAELESTIA.md) for
tested artifacts and the remaining live-device testing limits.

`tests/test_caelestia_preview.py` additionally exercises the real Settings/editor
handoff and dragging on the embedded scene, including the exact AppImage under
`/tmp`. `tests/test_caelestia_scene.py` verifies scene pixel/coordinate mapping
and that switching modes does not restyle generated desktop components.

## Licensing

QSGen's original `LICENSE` and original MIT grants remain unchanged.
Caelestia is GPLv3; its license is preserved. The combined Caelestia-enabled
shell/package is **not MIT-only**. See `THIRD-PARTY-NOTICES.md`.
