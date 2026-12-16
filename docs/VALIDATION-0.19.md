# QSGen 0.19.0 validation

**Complete suite: 600 tests passed**, in four disjoint partitions of 150 tests
each. No application-source changes were made after that delivery run started.

## What is checked

- Shared normalized cubic shape paths are finite, bounded, distinct and
  interpolatable with matching morph paths.
- Primary readouts are centered within their actual containers.
- Starter centering does not move previously placed cards.
- The header dark-mode toggle changes the whole editor, synchronizes General
  settings, survives project serialization and preserves content/geometry.
- Seven real lyric reading presentations render distinct images with actual
  timed-word sample data.
- Switching synchronized lyrics to plain text enters the selectable reading
  mode without stale-line binding errors.
- Follow reaches the actual lyric view; preview cannot seek a real player.
- All thirteen widget families and twenty-five appearances render at normal
  and minimum sizes; existing pointer, font, persistence, overflow, motion,
  isolated-preview and atomic Apply checks remain.

## Packaging checks

- Three isolated final-AppImage GUI/catalog/generator/font-license smoke tests
  passed. Each used a temporary HOME/XDG directory and checked version 0.19.0.
  No shell configuration was installed.
- All 28 bundled application Python modules match the compiled source. The
  module CLI shim is replaced by the packaged entry point.
- All 116 bundled schemas/templates/assets match the source byte-for-byte.
  The separate AppImage font-license notice matches too.
- The 0.19.0 wheel built; all 145 application source/resource files matched.
- Ruff and shell syntax checks passed.

## Reproducible visual evidence

The source contains actual editor captures in light/dark mode, a larger six-layout
lyric comparison in both tones, all twenty-five lyric choices in both tones,
thirteen widget galleries, real QML light/dark showcases, four real Material bar
comparisons and actual-editor/native-QML motion recordings.

`capture-ui.py --tone Dark` reproduces the dark editor. `capture-upgrade.py
--widgets lyrics --tone Light` reproduces the larger lyric comparison and full
gallery. Use a separate output directory for dark captures to retain both.

The capture scripts use isolated configurations and labeled original sample
content, not online results or AI-generated mockups. They do not Apply or restart
the user's shell. See [the design contract](MATERIAL-EXPRESSIVE.md) for references,
implementation decisions and the bundled font's provenance.

## Limits

Host Quickshell reports a Qt 6.12.0/6.12.1 build/runtime mismatch. Software/offscreen
tests do not certify every compositor, device backend or older distribution.
One test-only Qt drag-event deprecation warning remains. The local AppImage build
also reports optional AppStream metadata missing.

The AppImage bundles Python 3.13.18 and PySide6/Qt 6.12.1, not Quickshell, Cava or
optional system integrations. Roboto Flex and its SIL Open Font License are
bundled/exported offline. User fonts, colors and wallpaper can alter contrast.

No automatic publication, commits, pushes or user-shell changes were made.
