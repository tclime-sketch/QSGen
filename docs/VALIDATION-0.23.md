# QSGen 0.23.0 validation

**Complete suite: 686 tests passed** on Python 3.14.10 in four disjoint partitions
(172, 172, 171 and 171). Another **84 focused delivery-runtime cases passed** on
Python 3.13.18, including a resource capture recheck after increasing the software
renderer deadline. Application source remained unchanged during the final runs.

## Changed behavior

- The traveling-outline canvas, geometry helper and editor overlay painter are
  removed from source and generated exports.
- Clock seconds dot-on-track nodes and their renderers are removed.
- Actual widget transforms and intrinsic containment morphs replace ornaments.
  The existing 31 appearances, bar architectures, saved content and controls remain.
- Legacy motion pattern values load without rewriting unrelated project settings.

## Coverage

- Python/editor and native JavaScript pose math are compared over complete cycles
  for all three motion styles, including seamless endpoints and zero strength.
- Native tests capture every non-visualizer appearance after arrival. They assert
  changes in the actual widget's transform, not just its phase, freeze the data
  values and compare whole-widget rendered pixels.
- Native keyboard focus must settle body scale, rotation and shape morph to stable
  editing geometry. Existing note/task pointer, typing and persistence checks remain.
- Existing hide/resume, Motion Off, bar control/overflow/popup and audio-driven
  transparency regressions remain.
- Catalog/export checks forbid clock seconds strips and the removed overlay files.
  Real media and volume slider components remain available.
- Comparison with preserved 0.22 source confirms that exactly 18 clock strips
  were removed; all other authored layers and all audio geometries match.
  Slider, volume, media, notes/tasks and storage backends are unchanged.

## Packaging checks

- Three isolated final-AppImage smoke tests passed.
- All 37 compiled application modules and 118 resources match source. The deleted
  motion-overlay module/templates are absent from the actual bundle.
- Extracting the final image matches the verified build's 456 regular files and
  27 symlinks. The separate font-license notice matches.
- The final wheel includes all 156 matching application source/resource files,
  the current README and no stale motion-overlay files.
- Ruff and packaging shell syntax checks pass. Source-folder/archive equality,
  ZIP integrity, executable status and SHA256 are verified at local staging.

## Evidence and limits

`scripts/capture-loops.py` records the actual generated widgets after arrival,
at 30 frames per second, with original illustrative sample data and isolated
HOME/XDG directories. It does not record user audio, call weather services,
modify the installed shell or Apply anything.

Unhovered offscreen fixtures explicitly disable the plugin's synthetic cursor,
which otherwise appears inside every independent test window. A separate real
pointer test checks hover settling and movement resuming after the pointer leaves;
keyboard focus has its own settling check. Whole-widget captures have a longer
deadline than the former small-overlay captures so software rendering can finish
all 31 asynchronous images under parallel test load.

Software/offscreen checks do not certify every compositor/backend/distribution.
Host Quickshell reports a Qt 6.12.0/6.12.1 build/runtime mismatch; rebuild it against
matching Qt. The AppImage uses portable Python 3.13.18 and PySide6/Qt 6.12.1.
Roboto Flex and its SIL Open Font License remain bundled/exported.
No automatic publication, commits, pushes, Apply or shell restart is performed.
