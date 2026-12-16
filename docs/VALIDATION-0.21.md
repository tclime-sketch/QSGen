# QSGen 0.21.0 validation

**Complete suite: 630 tests passed**, in four disjoint partitions (158, 158, 157,
157) with Python 3.14.10. Another **67 focused checks passed with Python 3.13.18**,
the final AppImage's portable interpreter, covering the new layouts, native
input, notes/tasks, lyrics, editor and motion lifecycle.
No application-source changes were made after the full delivery run began.

## New coverage

- All 25 complete calendar/note/task/media compositions render distinct images
  in both tones at normal and schema-minimum sizes: 400 real QML captures.
- Geometry tests discard colors, wording, type sizes and mode labels; the
  compositions still differ. Calendars, notes and tasks each use at least ten
  reading/editing structures.
- Actual pointer tests select 29 February 2028 in a split calendar, check that
  both reading views share it, and verify Today restores the real date.
- Ambient motion runs without hover after entry, stops while hidden, resumes
  when shown and stops with Motion Off. The preference round-trips and validates
  as a boolean. Readout/editor geometry is not animated.
- Existing note/task pointer, typing, add/complete/remove/save, typography,
  appearance, minimum-size, preview-isolation and atomic Apply checks remain.
- The accepted lyric/visualizer catalogs compare equal to 0.20. The lyric reader,
  audio/waveform renderer, bar and theme/material sources match that release.

## Delivery checks

- Three isolated final-AppImage GUI/schema/catalog/generator/font-license smoke
  tests passed. Each checked version 0.21.0 and used separate HOME/XDG directories.
- All 34 compiled application modules and 117 templates/schemas/assets match
  source. The separate font-license notice matches. The packaged entry point
  replaces the module CLI shim.
- Extracting the actual final AppImage matches the verified build's 455 regular
  files and every symlink.
- The final wheel includes matching application source/resources and the current
  README. Ruff and shell syntax checks passed.
- ZIP integrity, source-folder/archive equality, executable status and SHA256
  checks are verified at staging. Prior releases and cumulative README history
  from 0.7.0 remain.

## Evidence

`capture-upgrade.py` reproduces the full galleries and larger calendar/note/task/
media/instrument comparisons using actual QML. `capture-ui.py` reproduces the
editor. `capture-loops.py` records an entire 16-second native ambient cycle.

Captures use isolated HOME/XDG directories and original sample text/art/values.
Weather lookup is explicitly disabled in the weather sample fixture. No user
audio capture, online data lookup, Apply or shell restart is used for evidence.
Values are not represented as the user's live data.

## Limits

Software/offscreen checks do not certify every compositor, hardware backend or
older distribution. Host Quickshell reports a Qt 6.12.0/6.12.1 build/runtime mismatch;
rebuild that host package for matching Qt. One test-only Qt drag-event deprecation
warning and optional missing AppStream metadata remain.

Unboxed type requires a tone appropriate to the wallpaper. Explicit user fonts,
colors and backgrounds can change contrast; no automatic wallpaper analysis is
claimed. Some narrow document views intentionally scroll. Calendar date lists
are dates, not a fabricated event/task/calendar-provider integration.

Roboto Flex and its SIL Open Font License remain bundled/exported offline.
Quickshell, Cava and optional system integrations are not bundled.
The final AppImage retains portable Python 3.13.18 and PySide6/Qt 6.12.1 rather
than requiring the build host's Python 3.14 runtime.
No automatic publication, commits, pushes or applied-shell changes were made.
