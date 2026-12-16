# Material 3 Expressive validation — QSGen 0.25.0

**727 distinct cases passed, including rechecks.** The 702 existing tests ran
in four partitions. Five failed initially: a search term matched every audio
description, a growing library preview hid the selected row, the Calendar
Petal date panel moved too little, and two calendar capture batches timed out.
The fixes keep selection in view, restore preset search behavior, morph the
date panel and allow nine seconds for 31 simultaneous calendar PNG writes.
The size, image uniqueness and motion assertions remain in place.

All five passed on recheck. The final targeted run passed 37 cases, including
the 25 new cases in `tests/test_expressive_system.py`. A separate portable
Python 3.13 run covered 94 distinct cases including rechecks. Ruff and shell
syntax checks passed.

## What was measured

- **403 editor renders** across 13 widget types. With motion off, compare
  thresholded alpha masks for every pair of appearances within each type.
  At 220 × 146, at least 20 mask pixels must differ per pair. This catches
  identical outlines with simple recoloring. Contact sheets provide a second,
  visual comparison of layouts, type, content fit and gauges.
- **Dynamic color.** Check reference CAM16 hues and inverse colors for sRGB
  primaries and `#6750a4`. Check L* tone error at 24 hues and ten tones with
  out-of-gamut chroma. Test the four schemes in light and dark, fixed role
  stability and 4.5:1 contrast for standard label and bar color pairs. This
  is a token test, not a contrast guarantee over arbitrary wallpaper.
- **Motion.** Compare exported JavaScript and Python corner and contour
  poses for each rhythm. Native Quickshell tests capture post-arrival frames
  without hover, freeze data values, check for steady text and compare pixels.
  The editor gallery stops its timer when hidden or showing illustrative
  spectra. Native visualizers use the real audio path; test fixtures supply
  known bins without capturing the user's audio.
- **Interaction.** A separate offscreen run opened Compare styles through
  the library and confirmed Battery → Halo on a locked widget. The project
  gained one history entry and retained position, dimensions and lock.
  Cancel, pinning and changing widget families are covered by automated tests.
  Existing suites cover Clock Studio, bar popovers, preview isolation, saved
  notes and tasks, export and explicit Apply.

## Evidence and package

`python scripts/capture-style-gallery.py` creates the comparison screenshot,
the native still and a 120-frame, six-second GIF. It runs Qt offscreen with
illustrative widget data, temporary storage and an isolated session bus.
The capture caught a Qt grouped-font binding loop; letter spacing now uses
the requested size directly. The final capture passed the binding checks.

The x86-64 AppImage uses Python 3.13.18 and Qt 6.12.1. All 44 packaged
Python modules and 119 resources matched the source manifest. Extraction
matched the build directory (457 files and 27 symlinks). The wheel matched
all 164 package files and the README. The Roboto Flex license was verified.
Three separate `--appimage-extract-and-run` version and smoke checks passed.

Host Quickshell reports a Qt 6.12.0 build with the 6.12.1 runtime. Offscreen
checks do not cover every compositor, display scale or graphics driver.
