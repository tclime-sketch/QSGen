# Material Expressive design contract (0.27.0)

Primary reference, read in full:
https://m3.material.io/blog/building-with-m3-expressive

Motion reference:
https://m3.material.io/blog/m3-expressive-motion-theming

The site renders its articles with JavaScript; the linked public article content,
including the seven tactics and Spatial/Effects distinction, was reviewed.
This is an original implementation for Qt, not Google's Compose implementation.

## 0.27: Tidelines

The new collection adds 20 keyed artboards for each role. The catalog order
remains stable for the previous 31 choices. The gallery filters its candidates
without changing the pinned artwork. The renderer exports every appearance
for required roles and shares their cubic paths. An empty project still
provides a standalone component catalog.

Corner sizes are static. Rectangular panels translate within their own
insets; the shape rhythm controls the timing and direction. Stepped cuts
move interior knots, lobed artwork rotates and reading fields retain fixed
bounds. Bellflower, Sunburst, Dahlia and Camellia have 6, 24, 12 and 9 lobes.

Bar motion is independent of the desktop switch. `bar_pose` and `barPose`
give the same phase to two overlapping tonal fills. `paint_flow` and the
native `MaterialStateLayer` clip those fills to the control, including its
connected inside corners. Some presets turn the sweep vertically, use a
straight diagonal fold, or reflect two half-width sweeps. The surfaces
do not intercept input. Pressing or expanding a control holds its phase;
hovering does not. Global reduced motion still wins.

## 0.26: Cut Paper

`expressive_pack.py` maps stable project keys to the new families.
`faces.py` builds the current collection directly. Readouts, documents,
media players and lyric readers define their type, data and control bounds
in hundredths of an artboard. `material_faces.py` resolves ink from the
surface at each reading's center and assigns corner rhythms. The renderer
looks up reusable cubic paths by name; each contour is exported once.

The ten cuts in `material_shapes.py` have matching closed knot sequences in
both poses. The controls and reading fields occupy fixed rectangles. A wave
gauge follows the same curve for its full track and filled portion. Two-lane
storage maps use one continuous fraction. Neither effect changes the data.
On the bar, `rail_profile` and `item_profile` supply the same four corner
factors to both renderers. Only the petal around the Observatory symbol turns.

Clock Studio uses 14, 5, 7 and 20 lobes for Marigold, Pinwheel, Water lily
and Aster. A smaller cut offset by half a lobe is clipped inside the first.
The artwork turns in a centered square. Hands, numbers and date windows
belong to the dial, outside the rotating transform.

`spectra.py` describes each audio path as knots with a bin index, base
position and displacement. The editor uses illustrative amplitudes. The
native preset renderer uses 24 captured bins and no animation timer to
invent activity. Explicit wave-shape overrides remain available.

## 0.25: color, composition and motion

`hct.py` uses CAM16 hue, chroma and CIE L* tone in D65 sRGB. It solves
for lightness, then reduces chroma at the gamut boundary. `material.py`
derives five tonal axes and pairs foregrounds with surfaces, containers,
filled and fixed colors. The generator embeds resolved colors; QML does not
recompute palettes per frame. Custom colors and wallpaper behind open
typography are outside the palette contrast guarantee.

`readouts.py` and `instrument_faces.py` describe the data regions of each
status composition. `material_faces.py` finishes the catalog, including the
six newer families. Some layouts stay deliberately open. A credit can have
its own moving surface, or a progress track can change weight without
changing length or reporting a different value. A visualizer has no surface
layers and uses only the captured spectrum at runtime.

Three phase curves drive four corner sequences with per-surface offsets.
Organic silhouettes interpolate corresponding cubic knots. Lobed forms use
a square and independent rotation phase. Buttons keep fixed layout bounds.
For connected groups the first/last item determines exterior corners; the
same factors shape focus, hover and ripple clipping. `StyleGallery` renders
the editor's own component at the saved aspect ratio, with a separate draft
card. Only the two large panes repaint continuously.

Additional design references:
[Applying M3 Expressive](https://m3.material.io/foundations/usability/applying-m-3-expressive),
[Wear layout guidance](https://developer.android.com/design/ui/wear/guides/get-started/apply),
[Material Web examples](https://materialwebunofficial.github.io/).

## 0.24: concentric clock faces

The former Bloom dial inherited the rectangular card's aspect ratio and
reserved the bottom of the card for a caption. Clock Studio uses a unit square
for the entire clock and centers that square in the saved bounds. The four
profiles use a polar curve sampled at the same density per lobe, with a second
compatible contour for the unfurl transition. The rim rotates independently;
the readout, chapter marks and hand pivot stay on the same coordinate system.

The six and twelve o'clock positions can hold date/time windows, with the
surrounding markers omitted and hands ending inside that radius. The theme,
hand style and motion are independently selectable. The local-time editor
and native widget use the same path data, palette pairs and period multipliers.
The editor uses an isolated draft until **Use dial** is selected.

## 0.23.1: inspection is not editing

Pausing on selection/hover hid motion in the real editor and generated widgets.
Selection, hovering and ordinary focus now leave the intrinsic loop running.
Only actual text editing, held native controls or editor geometry manipulation
hold movement. Native interaction freezes the current phase instead of settling
to a different pose under the pointer.

The hover response blends with, rather than replaces, intrinsic shape morphing.
Native motion tests no longer rewrite the hover handler. Two real editor checks
compare steady-state selected/hovered pixels and fail against preserved 0.23.0,
so entry effects or an advancing timer cannot masquerade as visible idle motion.

After an authorized on-screen native preview, the user clarified shape-specific
motion and a slower spinner. Existing spiked/lobed silhouettes rotate; square
corners flow independently; pillows and organic forms morph. Text and controls
do not share any scale/translation/rotation loop. Rotation has a separate phase,
four times slower than the corner/morph cycle. Bar petal silhouettes rotate while
ordinary controls change their own corner radius; popup anchors stay stationary.

The user supplied [Applying M3 Expressive](https://m3.material.io/foundations/usability/applying-m-3-expressive).
The public article content was reviewed through the site's own JSON content
endpoint because the initial HTML is a JavaScript application shell. Its
applicable guidance is to use motion sparingly, keep a clear visual hierarchy,
avoid combining too many competing tactics, keep type spacing consistent while
the hero shape moves, and test/iterate with users.

This pass follows that by removing shared body wobble and moving only the
existing shape silhouette/corners. It does not animate readout values, text
spacing, artwork and controls simultaneously. Pure unboxed typography and plain
circles need not have an invented perpetual effect. Idle motion remains
optional/reduced-motion aware; the user explicitly requested it. No Google
illustrations, fonts or component assets are copied into the application.

## 0.23: intrinsic motion, no motion ornaments

The user clarified that animation should affect the widget itself, not an
extra line traveling around it. `ExpressiveAmbient.qml`, `MotionGeometry.js`
and `ui/ambient.py` are removed.

`WidgetMotion.js` and `intrinsic_motion.py` share periodic body transforms:
Shape flow, Soft bounce and Gentle sway. Existing widget content moves as one
composition; organic paths interpolate through their own morph targets and
rounded containment changes its own corners. Readout values are never animated
into pretend activity. Unboxed styles animate their actual typography/composition,
not a separate decorative motif.

Hover, press and keyboard focus settle the composition to its stable geometry.
Motion amount, duration, hidden-window gating and global reduced motion remain.
Explicit corner overrides do not morph; the body can still breathe.
Bar surfaces/petal controls vary their own shape without moving hit targets.
The clock seconds dot-on-track decorations are removed; real data instruments
and functional playback/volume sliders remain.

## 0.22: visible motion and bar architectures

The 0.21 breathing/tint effect was not visible enough. `ExpressiveAmbient.qml`
now paints high-contrast traveling accents, constellation dots or ribbons.
`MotionGeometry.js` samples authored containment paths and interpolates by arc
length, so speed stays constant around corners. Unboxed layouts receive a small
open-space kinetic motif, not a frame. The default cycle is six seconds.
`ui/ambient.py` mirrors the geometry for the explicitly illustrated editor.

The original breathing and hover springs remain secondary. Text, input regions,
controls and data values stay anchored. Audio visualizers have no decorative
time-driven layer. Global reduced motion, strength and visibility gates remain
authoritative. Pixel tests isolate actual decoration after entry.

`bar_design.py` declares eight new architectures, separately from legacy surface
choices. The native and editor bars share zone roles and proportional allocation.
Clock presentation, control shapes, contextual labels, header hierarchy and real
value strips distinguish them. Original presets and individual settings remain.
Existing projects migrate to Classic/Inline rather than silently changing layout.

`expressive_pack.py` appends six independently composed families to all 13 widget
roles. Historical IDs and all 325 approved compositions compare unchanged.
Gallery height derives from catalog size; legacy 25-entry authoring tables are
not indexed with additional IDs. New visualizer paths use existing audio levels.

## 0.21: independently composed tools and ambient motion

`document_faces.py` authors all 25 calendar, note and task compositions;
`media_faces.py` authors media compositions. They do not inherit a shared
document header/content/footer. Shared `face_nodes.py` helpers represent drawing
and interaction primitives, not a base card.

`FaceCalendar.qml` provides month/quiet/banded grids, date posters, horizontal/
vertical weeks, date lists, radial date/week selectors, quarter views and
month/year selectors. A composition-owned selection object keeps split views in
sync. Month lengths and quarter year rollover use actual calendar calculations.

Notes retain one editable plain-text document, with margin/numbered/manuscript/
letter/poster/dot-grid reading structures. A facing summary is derived from the
same text. Task rows retain their original indices through completed/to-do columns
and card/list presentations; entry layout changes do not change storage.

Media uses independent art, text, transport and seek primitives. Calendar/media
right-click and Menu-key actions preserve access without imposing the same visible
button dock on every composition.

`instrument_faces.py` replaces weak Split/Orbit/Duo/Satellite/Connected/Balance
arrangements. Secondary pieces contain actual secondary data/actions. Orbit
surfaces are concentric in physical pixels, not independently stretched ellipses.
Hero/Quiet clocks now have deliberately different typographic/containment weights.

Continuous motion is explicitly requested for this pass. A linear 16-second
phase (24 in Calm) feeds periodic cosine/sine surface breathing, shape
interpolation and orbital dots. Closed periodic functions avoid an end-of-loop
jump. Hover springs remain separate. Readouts, text editors and controls do not
move; gauges still follow actual data. Hidden widgets stop their loop.

The saved `materialAmbientMotion` preference disables ambient loops without
removing hover response. Global Motion Off and zero motion strength remain
authoritative. The editor uses the same periodic formulas in its labeled offline
illustrations. No fake spectrum/system-value animation is added.

The lyric/visualizer catalogs compare equal to 0.20; the lyric reader, waveform/
audio renderer, bar and theme/material implementation are unchanged.

## 0.20: remove the common lyric architecture

The first lyric redesign did not go far enough. A shared track header, artist
line, three-action footer and broadly similar content slot overpowered the
differences in the reading renderer.

`lyric_faces.py` now authors every lyric composition independently: silhouette,
reading order, metadata placement, controls, containment and density.
`FaceLyrics.qml` contains reading primitives, **not** a card/header/artwork/dock.
Artwork is a separate `FaceLyricArt.qml` primitive, so it can form a player rail,
record sleeve, orbit or bento cell.

Examples: unboxed headline, subtitle dock, offset conversation, two-page spread,
timecode column, vertical side rail, overlapping card stack and four-cell bento.
No base frame is inserted. Shared tokens and behavior make these one Material
system without making them the same layout.

The Quote/Spotlight variant no longer overrides named appearances. A hidden
common override had been collapsing distinct choices into the same reading mode.
Global/custom still resolves saved legacy variants through `resolved_face()`.

Authored corner proportions remain different at a shared roundness setting.
Custom surface/corner/font/color settings retain precedence. Right-click/Menu-key
actions preserve discoverable Follow/Retry access without forcing identical
button docks onto every layout. Preview still cannot control or seek real playback.

Tests now render **all 25 complete compositions**, not just seven reading
primitives, in both tones at normal/minimum sizes. Geometry/reading-order tests
strip names, modes, typography, colors and paths; they also require unboxed/split
layouts, multiple real reading primitives and varied action placement.

## 0.19: layout and component redesign

Additional references reviewed, including the official example images:

- https://developer.android.com/design/ui/wear/guides/get-started/apply
- https://materialwebunofficial.github.io/

Wear's symmetric grouping, broad curved containers, meaningful shape transitions
and emphasized numerals inform desktop compositions; watch-only edge buttons
and circular screens are not blindly copied into rectangular desktop widgets.
The web reference is an independent project, not Google's official web library.
QSGen does not bundle its JavaScript, AOSP outlines or reference screenshots.

### Centering and shapes

`material_faces.py` defines content areas *inside each primary container*.
Readouts, captions, glyphs and grouped actions share that container's centerline,
including layouts with a side accessory. Decorative forms no longer push text
out of the usable area. The starter desktop is centered in the available output;
existing placements and locks are never automatically recentered.

`material_shapes.py` authors normalized cubic Bezier outlines for pebbles,
pillows, soft diamonds, arches, leaves, shields, blooms and scallops. The same
paths and corresponding morph paths are rendered by Qt's editor painter and
the exported QML canvas. Wide cards use their own width/height, not a circle sized
to the shortest edge. Explicit per-widget surface and typography overrides remain.

### Light and dark

The header's **Dark mode** toggle switches the entire editor, control palettes,
navigation, gallery previews and generated Material roles. It is saved in the
project as `materialTone`; the General setting remains available. It does not
silently apply or restart an already running shell.

### Lyrics have their own reading architecture

All 25 lyric choices have named presentations. Transcript, reading room, timeline
and line stack use real scrollable lyric lists. Album/sidecar/vinyl layouts place
artwork beside the lyric, duet divides current/upcoming lines, stage/karaoke
show context and timing progress, and poster/headline use stacked display type.
Quote, quiet, subtitle and organic-shaped layouts have deliberate content bounds.

Word timestamps/highlighting, follow playback, double-click line seeking, retry,
plain-text reading, metadata/artwork controls and preview isolation remain.
Artwork still honors its explicit setting. No fake playback is added.

## What changed after the 0.17 feedback

The previous releases recolored and rounded pre-existing compositions and kept a
static editor canvas. The editor itself still had a different design language.
That did not meet the request. This release authors a fresh Material-only catalog
and applies the system to the whole app, not just generated QML.

| Guidance | QSGen implementation |
|---|---|
| Vary shapes | Tonal sheets, splits, pebbles, blooms, clovers, stadiums, arches, satellites and connected groups; analytic shapes morph on hover. |
| Rich color | Shared primary/secondary/tertiary and surface roles across the editor, widgets, gallery, bar, menus and popovers. Palette linking is the new default. |
| Emphasized typography | Bundled open-source Roboto Flex, expressive weights and large readouts/headlines. Explicit user font overrides still win. |
| Meaningful containment | Predictable editing/document areas; actions grouped separately; ample space around key readouts. |
| Natural motion | Central spring tokens, interruptible spatial motion and non-overshooting color/opacity effects. |
| Adapt components | Existing reference-screen geometry, scrolling inspectors, overflow support and independently configurable bars. |
| Limit hero moments | Apply/preview actions and selecting/animating a composition; no permanent bouncing of every widget. |

## Where motion is visible

- **Editor canvas:** staggered spring arrival, replay control, hover response,
  real-clock seconds indications. Selecting a style replays its motion.
- **Style preview:** animated arrival and hover shape morph, clock seconds.
- **Editor controls:** held-press shape/scale feedback, ink ripple, focus indication
  and tab effects. Animations retain current velocity when retargeted.
- **Native widgets:** arrival waits for a visible window, hover lifts/morphs the
  actual composition, analog hands and seconds indicators follow the real clock,
  and changing data/controls keep their specific transitions.
- **Bar/popovers:** presses, selection, workspace pills, value changes, page
  changes and open/close motion.
- Audio remains exclusively driven by actual audio, never by an idle demo loop.

Notes/documents do not constantly wiggle when nothing is happening. Hover,
editing/control changes, appearance selection and replay make their motion
observable without fabricating data. Illustration data is explicitly labeled.

**Motion Off** stops decorative animation and editor animation timers. Hidden
canvas/gallery timers stop. Resize handles remain editor-only. Reduced motion
does not freeze real values or prevent keyboard/pointer input.

## Compatibility, not visual bypasses

Appearance IDs, content, placement, locks, storage keys and explicit overrides
remain. The historical Original flag is accepted in old JSON and normalized on
load; it no longer selects a second visual system. Soft/Glass/Outline historical
fields remain readable, but the obsolete selector is not offered.

## Font license

Roboto Flex is bundled under the SIL Open Font License. Original upstream blob:
`0abe2ee29292f1b39f59103d069feda87cde585e`.

SHA256: `94a7ea95ccee28c54885a507e3cc0a534ce41ec61d413935df0e07261a7ffe63`.

`src/qsgen/assets/RobotoFlex-OFL.txt` is included in the package and in every
export alongside the font. No fonts are fetched at runtime.
