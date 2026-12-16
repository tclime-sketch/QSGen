# QSGen 0.18.0 validation

## Automated checks

- Complete 593-test suite: **593 passed**, in four disjoint partitions:
  **149 + 148 + 148 + 148**.
- After the final shared readout-bound adjustment, **74 focused tests passed**:
  Material/editor/faces and normal/minimum-size Focus, battery, storage and
  resource galleries. The adjustment keeps readouts inside the Balance surface.
- Ruff: passed for `src`, `tests` and `scripts`.
- Shell syntax: passed for the AppImage build script and `AppRun`.
- Three isolated smoke tests of the final AppImage: passed. Each checks version
  0.18.0, editor construction, all catalogs, generation, font and license. Each
  uses a temporary HOME/XDG directory; none applies or launches a shell.
- All 27 bundled application Python modules match the source code compiled by
  PyInstaller. The module CLI shim is replaced by the packaged entry point.
- All 116 bundled schemas/templates/assets match the source byte-for-byte.
  The font license also matches the AppImage's separate license directory.
- Wheel built successfully; all 144 application source/resource files matched.

The tests cover real intermediate editor/native animation frames, reduced-motion
stability, hidden/disabled gallery timers, spring retargeting, all native widget
appearances at normal/minimum sizes, functional pointer controls, font/surface
overrides, persistence, isolated preview and atomic/explicit Apply.

## Visual evidence

The source includes refreshed editor screenshots, all thirteen native 25-choice
galleries, four actual Material bar comparisons, light/dark QML showcases and
separate actual-editor/native-QML animation recordings. These are captures, not
AI-generated mockups. Demonstration content is labeled; capture processes use
isolated configurations and do not install a shell configuration.

Official design/motion references and font provenance are in
[MATERIAL-EXPRESSIVE.md](MATERIAL-EXPRESSIVE.md).

## Limits

Host Quickshell reports a Qt 6.12.0/6.12.1 build/runtime mismatch. Software/offscreen
tests do not certify every compositor, device backend or older distribution.
One test-only Qt drag-event deprecation warning remains. The local AppImage
build also reports optional AppStream metadata missing.

The AppImage bundles Python 3.13.18 and PySide6/Qt 6.12.1, not Quickshell, Cava or
optional system integrations. Roboto Flex and its SIL Open Font License are
bundled/exported offline. User fonts, colors and wallpaper can alter contrast.

Apply still requires an explicit action; this release preparation does not apply
configuration, restart a user's shell, commit, push or publish online.
