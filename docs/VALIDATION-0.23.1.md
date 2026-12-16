# QSGen 0.23.1 validation

**693 complete-suite tests passed** on Python 3.14.10 in four disjoint partitions
(174, 173, 173 and 173), with the affected partition rerun in isolation as noted
below. Application source remained unchanged throughout validation and packaging.

**90 focused delivery-runtime checks passed** on Python 3.13.18, including all
native appearances, editor/gallery inspection paths, note/task input and shape
motion. Application source remained unchanged during these runs.

The first four-way complete-suite run passed 692 cases; the rate-limited lyrics
fixture did not reach its completion marker inside its four-second process
deadline. Its assertions and application source were not weakened. The affected
173-case partition passed when rerun without the other full-suite partitions
running. All four automatic-lyrics lookup modes also passed on the delivery
runtime. Original failure logs are retained with the validation artifacts.

## Reproduced defect

The exact 0.23.0 AppImage was present in the user's local bin directory. Source
inspection and production UI reproduction found:

- The editor passed `motion_paused=True` for selected or hovered cards.
- The gallery's hidden renderer inherited the hover pause.
- Generated widgets paused on any hover or owned keyboard focus.
- Earlier idle tests disabled the offscreen hover handler and missed this path.

Two new tests use actual MainWindow widgets, real Qt pointer events and cropped
post-arrival image comparisons. Both fail with pixel-identical frames against
preserved 0.23.0. Both pass with the correction. No installed config is altered.

## Corrected contract

Selection, hovering and ordinary focus keep motion visible. Text editing or a
held native control freezes the current phase without snapping. Editor geometry
manipulation remains stable. Motion Off and hidden-window behavior remain.
Native tests run with the actual hover handler unmodified.
Saved content, appearance IDs, layout and audio-driven behavior remain.

The user confirmed movement in an authorized native Wayland preview, then
clarified that different shapes should animate differently. The shared body
scale/translation/rotation is now removed. Spiked/lobed forms rotate their
existing silhouettes; four square corners adjust independently; organic forms
follow their own morph paths. A separate slow rotation phase prevents the spiked
shape from using the much faster corner/morph cycle (24 seconds per turn at the
default six-second cycle). Readouts, control geometry and artwork do not wobble.

Shape-pose math is compared between the editor and native JavaScript. Actual
bar captures check changing corners, stationary text and popup-anchor holds.
The continuous radius binding has no retargeting Behavior that could suppress
its visible updates.

An additional native runtime check confirms that the 24-second rotation
continues across the six-second corner-cycle boundary, freezes during actual
text editing, then resumes.

## Packaging and preservation

- Three isolated final-AppImage smoke tests passed.
- All 37 compiled application modules and 118 resources match frozen source.
- Final extraction matches 456 regular files and 27 symlinks.
- The wheel matches all 156 source/resource files and the current README.
- Roboto Flex and its SIL Open Font License are retained.
- All 403 authored compositions match preserved 0.23.0 after excluding only the
  added intrinsic motion target. Schemas and assets are byte-identical.
- Ruff and packaging shell syntax checks pass.
- Source folder/archive equality, ZIP integrity and checksums are checked when
  staging locally. Previous release assets remain preserved.

## Evidence

`scripts/capture-editor-motion.py` records the actual editor after entry/hover
transitions have settled, with the clock selected, the pointer over it and the
canvas focused. It makes no style or theme changes during the recording.
Project JSON is checked unchanged. No preview shell or Apply is launched.
The header and window title display the running version.

`docs/screenshots/shape-specific-motion.gif` records the generated native
components with their existing silhouettes after arrival: a slowly rotating
bloom, independently changing corners, a pillow morph, notes/tasks/calendar and
the actual bar. It uses clearly illustrative data and private HOME/XDG directories.
No weather/media lookup, user audio capture or Apply is performed.

The supplied Applying M3 Expressive usability guidance was reviewed through its
public article content. Its recommendations to avoid competing tactics and keep
type spacing consistent informed the stationary text/control contract.

## Limits

Offscreen/software results do not certify every compositor, GPU or distribution.
Host Quickshell still reports a Qt 6.12.0/6.12.1 build/runtime mismatch; rebuild
that host package against matching Qt. Portable Python 3.13.18 and PySide6/Qt
6.12.1 remain the delivery runtime. Roboto Flex and its OFL remain bundled.

An already-running 0.23.0 process is unchanged. Open the corrected AppImage;
native configs require a new preview or explicit regeneration/Apply.
No automatic publication, installed-shell changes or restart is performed.
