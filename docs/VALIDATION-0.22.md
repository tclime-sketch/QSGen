# QSGen 0.22.0 validation

## Test results

**Complete suite: 677 tests passed** on Python 3.14.10, using four disjoint
partitions and a final eight-architecture bar recheck. The new centering test
initially treated Qt's normal subpixel anchor rounding as a displacement; its
tolerance was corrected to half a logical pixel and all eight cases passed.
Application source remained unchanged throughout the final delivery runs.

Another **123 focused checks passed on Python 3.13.18**, the delivery runtime,
in two disjoint partitions (62 and 61). These include real note/task input and
persistence, every native ambient appearance, new bar controls/lifecycle,
editor interaction, visualizer transparency and reduced-motion behavior.

The original 325 compositions compare unchanged against preserved 0.21 source.
README history from the 0.21 heading through 0.7.0 is byte-for-byte unchanged.

## Packaging verification

- Three isolated smoke tests passed against the final 0.22.0 AppImage, each with
  separate HOME/XDG directories and no access to the user's compositor/session.
- All 37 compiled application modules and 119 templates/schemas/assets match
  source. The separate Roboto Flex license notice matches.
- Extracting the actual final AppImage matches the verified build's 457 regular
  files and 27 symlinks. The image is executable and its SHA256 is recorded.
- The final wheel contains all 157 matching application source/resource files
  and the current README. No stale package files were found.
- Ruff and packaging shell syntax checks passed.
- Source folder, versioned ZIP and latest ZIP are checked for matching files,
  ZIP integrity and artifact SHA256 at local staging; prior releases remain.
- All 26 full light/dark galleries have seven complete rows for 31 appearances.
  The steady-state GIF has 120 frames and runs for two six-second cycles.

## Scope and evidence

- Every non-visualizer appearance is checked for actual rendered pixel movement
  after arrival, without hover: 31 appearances across 12 roles. The test captures
  the decorative layer, so a ticking clock or real system update cannot make it
  pass. Phase advancement alone is not considered proof of visible animation.
- Native lifecycle tests retain hide/resume and Motion Off coverage. Editor
  checks compare visible frames, periodicity and completely transparent output
  with reduced motion for all three new patterns.
- All 31 calendar/note/task/media appearances render at normal and minimum sizes
  in both tones. The lyric catalog, shared calendar selection and saved content
  remain covered.
- All eight new bar architectures receive real pointer activation/popup-anchor
  checks, native narrow-bar centering/overflow/hide/reduced-motion checks and
  editor geometry/fingerprint checks. Existing keyboard, popover,
  overflow, control, preview-isolation and atomic Apply regressions remain.
- Pointer typing/task completion/removal/save checks also cover all six added
  note/task families. Old project JSON retains Classic/Inline bar defaults;
  new projects use Command deck/Stacked. New preferences round-trip.
- Visualizers have no decorative ambient layer. Their added geometries consume
  the same real audio levels, remain transparent and retain click-through.

## Reproducible captures

`scripts/capture-material-bars.py` renders the eight architectures through the
actual generated QML; `--tone Dark` selects dark roles.
`scripts/capture-upgrade.py` renders all 31 appearances and separate six-style
comparisons, with dynamically sized galleries rather than a fixed 5×5 sheet.
`scripts/capture-loops.py` records two six-second native cycles after arrival.
`scripts/capture-ui.py` records the actual editor.

Evidence uses isolated HOME/XDG directories, explicitly illustrative original
text, art, lyrics and sample values. Weather lookup and user audio capture are
disabled. No installed shell configuration is used or modified.

## Compatibility and limits

Original 25 appearance IDs/compositions remain; the six new families append IDs.
Existing projects keep their explicit values; applying a named bar preset is
an intentional geometry/material change, not a content replacement.
Roboto Flex and its SIL Open Font License remain bundled/exported offline.

Software/offscreen tests do not certify every compositor/backend/distribution.
Host Quickshell still reports a Qt 6.12.0/6.12.1 build/runtime mismatch; rebuild
that host package against matching Qt. Quickshell, Cava and optional integrations
are not bundled. The AppImage retains portable Python 3.13.18 and Qt 6.12.1.
Unboxed type requires an appropriate light/dark tone for the wallpaper; explicit
user colors/fonts/backgrounds can change contrast.

No automatic publication, commits, pushes, Apply or shell restart is performed.
