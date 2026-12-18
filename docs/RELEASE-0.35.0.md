# QSGen 0.35.0 — Caelestia workspace

Caelestia is now a first-class QSGen project shell, with its genuine upstream
components and original Nexus controls—not a recreated theme.

## What's new

- Always-visible **Project shell** switcher and direct **Caelestia settings**.
- Real wallpaper, bar and widget rendering inside Desktop placement, without
  opening another Caelestia window.
- Persistent shared-buffer capture: about 60 capture FPS at 1080p on the tested
  host, versus about 13 FPS in the preceding development build. Actual displayed
  performance depends on your GPU and output size.
- Real widgets follow drag/resize updates without regenerating or reloading QML.
- Keep independent widget copies, styles, notes/tasks and existing lyrics behavior.
- Caelestia locks QSGen bar editing while preserving the saved bar configuration.
  Switching shells is undoable.

## Download and run

Download `QSGen-0.35.0-x86_64.AppImage` and its `.sha256` file from this release.
The AppImage includes the private Caelestia runtime and offscreen capture helper.

```sh
sha256sum --check QSGen-0.35.0-x86_64.AppImage.sha256
chmod +x QSGen-0.35.0-x86_64.AppImage
./QSGen-0.35.0-x86_64.AppImage --appimage-extract-and-run
```

Caelestia mode is **Hyprland-only**. Its isolated preview also requires host
`bubblewrap` and `dbus-run-session`. Normal QSGen mode remains available.
This native bundle was tested on the development Arch Linux host; compatibility
with other distributions and GPU drivers has not been exhaustively verified.
Real hardware controls and live device actions are not exercised by the isolated
preview.

## Safety and upgrading

Open existing projects normally. Settings retains Keep/Discard drafts. Preview
is temporary; Apply remains explicit, backed up and atomic. This release never
automatically replaces, stops or restarts your installed shell.

## Source and licenses

QSGen's original MIT license and DarkShadowShell's notices are unchanged.
Caelestia is GPLv3; the combined distribution is **not MIT-only**. Labwc and
other bundled dependencies retain their own licenses.

The GitHub tag contains the QSGen integration, all 491 pristine Caelestia files,
tests, notices and native build scripts. The additional
`QSGen-0.35.0-native-sources.tar.gz` asset contains the pinned native source
archives, offscreen helper source, Qt runtime module sources, build scripts and
dependency source recipes/index. The index identifies additional upstream
source downloads and exact package recipes. See
[the build guide](https://github.com/tclime-sketch/QSGen/blob/v0.35.0/docs/CAELESTIA.md)
and [third-party notices](https://github.com/tclime-sketch/QSGen/blob/v0.35.0/THIRD-PARTY-NOTICES.md).
