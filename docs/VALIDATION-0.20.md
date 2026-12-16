# QSGen 0.20.0 validation

**Complete suite: 607 tests passed**, in four disjoint partitions (152, 152, 152,
151 tests). No application-source changes were made after that run started.

## Lyric checks

- All 25 **complete compositions** render distinct images in Light and Dark at
  420×260 and 240×160, using the same real WidgetLyrics timed-word backend.
  The legacy Quote variant is deliberately set during this test to catch a
  recurrence of the appearance-collapsing override.
- Structural tests discard names, mode labels, type sizes, colors and shape
  paths; they verify different geometry/reading order, unboxed/split layouts,
  nine reading primitives and varied action placement.
- Word tiles visibly update from real word timestamps with Motion Off.
- Custom text/surface overrides remain effective, including white poster
  surfaces that must not retain white default text.
- Authored corners retain their hierarchy when the roundness setting changes.
- Actual pointer tests cover left-click playback, right-click actions, Follow
  routing and Menu-key access. Preview seeking remains prohibited.
- Switching synchronized to literal, selectable plain text remains error-free.

## Packaging

- Three isolated final-AppImage GUI/schema/catalog/generator/font-license smoke
  tests passed, with version 0.20.0. No user shell was installed or started.
- All 29 compiled application modules and 117 bundled resources match source;
  the separate font-license notice matches. The packaged entry point replaces
  the module CLI shim.
- Extracting the actual final AppImage reproduces the verified build's 455
  regular files and all symlinks byte-for-byte.
- A 0.20.0 wheel built; all 147 application source/resource files matched.
- Ruff and shell syntax checks passed.
- Final source archives/folder, checksums and ZIP integrity are verified at
  staging. README retains cumulative history from 0.7.0.

## Evidence and limits

`scripts/capture-upgrade.py --widgets lyrics --tone Light` reproduces the nine-
layout comparison and compact 25-choice gallery through actual generated QML,
with original sample text/cover art and isolated HOME/XDG directories.
Use `--tone Dark --output /some/other/directory` to retain both tones.
No online lookup, user audio capture, AI mockups, Apply or shell restart is used.

Offscreen/software rendering does not certify every compositor/backend. Host
Quickshell still reports a Qt 6.12.0/6.12.1 build/runtime mismatch; rebuild the host
package for matching Qt. A test-only drag-event deprecation warning and optional
missing AppStream metadata remain.

Use the appropriate tone for the wallpaper with unboxed type. Explicit user
colors/fonts/backgrounds can alter contrast; no automatic wallpaper analysis is
claimed. The AppImage bundles Python/PySide6/Roboto Flex with its OFL license, not
Quickshell, Cava or optional system integrations.

No automatic publication, commits, pushes or applied-shell changes were made.
