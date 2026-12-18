# QSGen

**Build your Quickshell desktop visually.**

Create a customizable bar and draggable desktop widgets, preview them with the
real Quickshell engine, and export readable QML you can keep editing yourself.

**Linux · Python + PySide6 · v0.35.0 · MIT original / GPLv3 Caelestia**

### 0.35.0 — Caelestia workspace

Choose **Caelestia** in the **Project shell** switcher directly below the main
toolbar—not buried in Settings. **Caelestia settings** opens its original
Nexus controls. The switcher changes the project to the actual
Caelestia `v2.5.0` shell and original Nexus pages, with QSGen desktop widgets
retained and both taskbar editors locked. It requires Hyprland and the private
native runtime; it never replaces or restarts your installed shell automatically.
The release AppImage includes that runtime and the offscreen capture helper.
See the [integration/build guide](docs/CAELESTIA.md).

Desktop placement uses the real Caelestia bar, wallpaper and widget render in
the editor canvas—no separate Caelestia window or illustrated replacement.

![Real Caelestia scene with editable widget placement](docs/screenshots/caelestia-placement.png)

QSGen's original MIT license is unchanged. Caelestia remains GPLv3; the combined
Caelestia-enabled package is not MIT-only. See [third-party notices](THIRD-PARTY-NOTICES.md).

## 0.34.1 — Stationary shapes for live lyrics

The shapes behind **Live lyrics** stay still on the desktop and bar, even
when you hover or use Pulse Studio. Word highlighting, line transitions
and playback progress still follow the song. **Media controls** pause their
decorative motion while showing lyrics and resume it when you switch back
to the track. Re-export an existing project to pick up the change.

## 0.34.0 — Live lyrics and sharper bars

Play a song and try **Desktop → Live lyrics → Nocturne karaoke**. The
highlight moves through each word, follows pauses and jumps back when you
rewind. Drag the wave to seek. Click the cover or title in **Media controls**
on the bar to switch between the track and lyrics when a source is enabled.

![QSGen lyrics in Quickshell with sample playback](docs/screenshots/live-lyrics.png)

QSGen’s player uses [DarkShadowShell](https://github.com/shadowww-dev/DarkShadowShell)
as a reference for word timing, shared lookups and pauses. Readers can
share a song lookup while keeping their own player, timing and appearance.
The separate **DarkShadow’s Shell** collection keeps its original animations.

Open **Bar presets…** to see all **26 designs** with your own widgets.
Try **Gridline**, **Carbon** or **Keyline** for square corners, **Miter**
for cut corners, **Arrowhead** for points and **Vector** for slanted edges.
The 20 earlier designs are still available. Buttons now line up across
different heights, accents follow the edges, and titles shorten to make
room for playback controls.

![Six minimalist bars and three smooth designs rendered by Quickshell](docs/screenshots/bar-designs.png)

Open [AfterHours.qsgen.json](examples/AfterHours.qsgen.json) for a pointed
bar, Nocturne lyrics and a transparent visualizer. The example uses **Auto
(LRCLIB)**, which sends track metadata online. Choose **Local LRC** to read
a file instead. Preview playback controls are opt-in.

[Visual preset picker](docs/screenshots/bar-presets.png) ·
[Lyrics and bar guide](docs/GUIDE.md#0340--live-lyrics-and-sharper-bars)

## 0.33.0 — Settings for your QSGen preview

Open **Settings** (`Ctrl+,`) in the editor or **Control center → Dashboard →
Settings** in Live preview. Both edit the same QSGen project. You can try
changes on the canvas and in the running preview before you keep them.
**Discard** restores the previous preview. **Keep changes** makes one
undoable project edit. Writing a shell configuration still requires **Apply**
or **Export**.

![QSGen Settings for the project preview](docs/screenshots/preview-settings.png)

- Customize bar layout, design, presets, spacing, widget order and all three
  independent copies of each bar or desktop widget.
- Edit themes, colors, fonts, motion, Pulse Studio, output, placement,
  preview refresh, grid snapping and session playback.
- Record or clear **16 editor shortcuts**. QSGen checks for conflicts and
  saves these preferences separately from your projects.
- The **Live shell** links from 0.32.0 are gone. QSGen uses DarkShadowShell’s
  interface with project controls only. Newly exported dashboards open a
  detached copy of `qsgen-project.json` in QSGen. Re-export older projects to
  update their dashboard button.

[Bar widgets](docs/screenshots/preview-bar-widgets.png) ·
[Shortcuts](docs/screenshots/preview-shortcuts.png) ·
[Settings guide](docs/GUIDE.md#0330--settings-for-your-qsgen-preview)

## 0.32.0 — Nocturne and QSGen Settings

> The live Settings links described in this release were removed in 0.33.0.

![All 13 Nocturne widgets in Quickshell with sample playback and weather](docs/screenshots/nocturne-desktop.png)

Open [Nocturne.qsgen.json](examples/Nocturne.qsgen.json) to try the full
desktop, or search for **Nocturne** under **Desktop**. Each of QSGen’s 13
desktop widgets has a new design inspired by DarkShadowShell. That brings
the catalog to **52 appearances per widget, 676 in total**. **Add starter
desktop** uses Nocturne for new cards. Existing projects keep their styles.

- Play a record, drag the wavy seek bar and tap the cover to switch to
  synced lyrics. Choose **Local LRC** or **Auto (LRCLIB)** to enable the
  cover shortcut. The player can pick its accent from the album art.
- Watch the clock digits roll, jump back to today on the calendar, or
  adjust a focus session and take a longer break every few rounds.
- See a three-day forecast, CPU and RAM histories, transfer rates, battery
  time and disk space. Add a profile photo, undo a task edit or turn on
  autosave for an individual note or checklist.

**Settings** (`Ctrl+,`) opens a QSGen-branded version of
[DarkShadowShell’s Settings](https://github.com/shadowww-dev/DarkShadowShell/tree/b202838e85e805d6a591d3638de098ec00fb4d9b/quickshell/rice-settings).
Search 36 project controls and choose **Use in editor** to make one
undoable edit. With DarkShadowShell installed, **Live shell** opens the
full Settings app with the QSGen logo. Its controls affect your running
desktop. The exported **Control center → Dashboard → Settings** button
opens that same app.

[Editor](docs/screenshots/nocturne-editor.png) ·
[Project Settings](docs/screenshots/qsgen-settings.png) ·
[Live shell settings](docs/screenshots/qsgen-live-settings.png) ·
[Guide](docs/GUIDE.md#0320--nocturne-and-qsgen-settings)

## 0.31.0 — DarkShadow’s Shell

![DarkShadow’s Shell folder, desktop and widget settings in QSGen](docs/screenshots/darkshadow-editor.png)

Open **Desktop → DarkShadow’s Shell** for all **25 desktop widgets** from
[shadowww-dev’s Quickshell configuration, version 7.23](https://github.com/shadowww-dev/DarkShadowShell/tree/b202838e85e805d6a591d3638de098ec00fb4d9b/quickshell/rice-desktop).
Drag one onto the desktop or choose **Add widget**. The different music,
weather and system widgets have their own entries. Select a clock, date,
gauge or visualizer to change its original variants in **Properties**.

**Live preview** and exported projects use the upstream QML, including its
animation timings, easing, shapes and interactions. Try clicking the cover
on **Music card** to open the lyrics. QSGen's Material motion, hover effects
and Pulse Studio stay out of these widgets. The editor uses still captures
with sample data. Add up to three independent copies of each.

[Example project](examples/DarkShadowShell.qsgen.json) ·
[All 25 widget captures](docs/screenshots/darkshadow-widgets.png) ·
[Fonts, audio and lookup settings](docs/GUIDE.md#0310--darkshadows-shell)

The original desktop components are © 2026 shadowww-dev,
[MIT licensed](src/qsgen/DarkShadowShell/LICENSE). The interface sounds are CC0.

## 0.30.0 — Pulse Studio

![Music moving through the bar, clock petals, lyric card and focus timer](docs/screenshots/pulse.gif)

Open **Pulse Studio** (`Ctrl+Shift+M`), pick **Club** and click **Listen live**
while music plays. Adjust the sensitivity, intensity and release, then click
**Use settings → Live preview**. Install `cava` for live levels. The studio
monitors your audio output locally only while listening.

- **Drift** layers silky waves, **Club** raises equalizer columns and
  **Afterglow** opens concentric halos. The bar and desktop have separate switches.
- In **Properties**, give each widget copy its own music band. Try **Beat** on
  a petal clock and **Mids** on lyrics. Text and controls stay in place.
- **Surge** and **Double step** add two idle rhythms. Music effects settle
  when the sound stops. Each generated shell shares one analyser across
  reactive widgets and visualizers.

[Studio screenshot](docs/screenshots/pulse-studio.png) ·
[Example project](examples/Pulse.qsgen.json) · [Setup and tuning](docs/GUIDE.md)

The example uses LRCLIB for lyrics, which sends track metadata online.
The animation shows generated components with sample lyrics and frequency
levels measured by CAVA from a test loop.

## 0.29.0 — Sing along

![Live lyrics with words changing colour in nine desktop designs and the bar](docs/screenshots/sing-along.png)

**Live lyrics** puts the current words front and centre. Long lines advance
in readable phrases. Words change colour at enhanced LRC timestamps, or at
estimated points between ordinary synced lines. Seek back and the colour
follows. Choose **Lyric highlight color** to set your own shade.

- **Cutaway verse** and the lyrics bar have previous, play/pause and next
  buttons. Other desktop designs also have a right-click playback menu.
- Click a synced transcript row to seek. **Follow lyrics** returns to the
  current line after scrolling.
- The first playback click in **Live preview** offers **Enable controls**
  for that preview. Click the control again to act on your real player.
  The editor canvas uses sample text.

[Dark preview](docs/screenshots/sing-along-dark.png) · [Guide](docs/GUIDE.md)

## 0.28.0 — Three copies and active-player controls

![Three styles each for Live lyrics, media and clocks, plus three bar players](docs/screenshots/widget-copies.png)

Select a widget and use **Properties → Add copy**. You can have up to three
of each widget on the bar and three more on the desktop where supported.
Choose **Item style** for each bar copy, or pick a desktop design and click
**Add as another copy**. The desktop selector lists every copy, even hidden
ones. Each keeps its own settings, placement and saved notes or tasks.

Media controls, Live lyrics and Control center now prefer the playing MPRIS
player over an idle browser. Enter a **Preferred player name** such as
`Spotify` to target a specific app. To test real controls, enable
**Properties → Control music in Live preview** for this editor session.
Exported controls work automatically when the player supports them.

## 0.27.1 — Album covers for Live lyrics

![Bar, Cutaway verse and Album & verse showing the same sample album cover](docs/screenshots/lyrics-album-cover.png)

Live lyrics now shows the current player's cover in the bar and 18 desktop
styles, including the default **Cutaway verse**. The image follows the song.
If the player has no usable artwork, the music symbol returns.

New widgets have **Show album cover** enabled. For saved widgets, select
**Live lyrics → Widget settings → Show album cover**. Search the desktop
library for **album cover** to find layouts with space for art. The editor
uses an original sample illustration. Live preview and exported widgets use
the image URL supplied by your player, which may be remote.

## 0.27.0 — Tidelines

![Bellflower weather, Terrace battery, Breakwater resources, Quay notes, a Dahlia dial, Archipelago tasks and the Lagoon bar](docs/screenshots/tidelines.png)

[Watch the bars move](docs/screenshots/tidelines-bars.gif) ·
[Native widgets](docs/screenshots/tidelines.gif) ·
[Gallery](docs/screenshots/tidelines-gallery.png) ·
[All 20 bars](docs/screenshots/tidelines-bars.png) ·
[Dials and spectra](docs/screenshots/tidelines-dials-and-spectra.png) ·
[Guide](docs/GUIDE.md) · [Validation](docs/VALIDATION-0.27.md)

**260 new Material 3 Expressive designs** bring the catalog to 51 styles
for each of 13 desktop widgets. Open **Desktop → Compare styles → Tidelines · New**
to see just the additions. Pin a Cut Paper design first to compare across collections.

- **Steady corners.** The bar, buttons and desktop panels keep their corner
  sizes. Paper panels glide under the text; cutouts shift and petals turn.
- **Independent bar motion.** Wave, diagonal, rising and mirrored fills move
  inside fixed controls, including transparent groups. Try **Boardwalk** or
  **Breakwater**. In **General**, enable **Animate Material bar and popovers**
  and **Animate bar fills and petals**. Desktop shape motion can stay off.
- **Eight circular dials.** Bellflower, Sunburst, Dahlia and Camellia join
  Clock Studio. The default is still one turn every 24 seconds.
- **New layouts.** Try Helix for timed lyrics, Porthole for media or Lantern
  for a compact calendar. All 51 unboxed visualizers use the live audio bins.

Open **Live preview** to inspect your project. **Apply** is an explicit,
backed-up atomic export. It does not start or restart a shell.

## 0.26.0 — Cut Paper

![Cut Paper: weather, battery, system resources, notes, a Marigold clock, tasks and the Folded console bar](docs/screenshots/cut-paper.png)

[Watch the native widgets move](docs/screenshots/cut-paper.gif) ·
[Compare styles](docs/screenshots/cut-paper-gallery.png) ·
[Bar presets](docs/screenshots/cut-paper-bars.png) ·
[Clocks and spectra](docs/screenshots/cut-paper-dials-and-spectra.png) ·
[Guide](docs/GUIDE.md) · [Validation](docs/VALIDATION-0.26.md)

Cut Paper replaces the whole Material 3 Expressive catalog: **403 designs
across 13 desktop widget types**, plus **12 bar presets**. Old projects open
with the new artwork in their saved positions. Notes, tasks, locks, dimensions
and custom settings carry forward.

- **Compare the shapes.** Open **Desktop → Compare styles** and pin
  **Cutaway weather**. Select **Marigold weather** to see the temperature
  move from a notched sheet into a flower. Choose **Use style** to keep it.
- **Choose what to read first.** Parcel puts free space above a two-row
  block map. Folio pairs CPU and memory meters. Calendar can show a week,
  agenda, month, quarter or year. Tasks keep a writable field and Save
  action even in a narrow column.
- **Try Clock Studio.** Marigold, Pinwheel, Water lily and Aster have
  layered rims that turn around a fixed dial. One turn takes 24 seconds
  by default. Change the pace, choose Unfurl or switch motion off.
- **Listen.** Compare a transcript with a karaoke layout, or try the
  31 transparent, click-through spectra. The gallery illustrates the shapes;
  running visualizers respond to actual audio.
- **Restyle the bar.** Try Bookends for separate groups, Observatory for a
  petal clock or Index cards for labeled sections. Popovers open from their
  controls. The presets preserve widget order and content.

**Live preview** runs separately. **Apply** is an explicit, backed-up,
atomic export and never starts or restarts a shell.

## 0.25.0 — Material 3 Expressive across the desktop

![Native widgets and Command deck bar](docs/screenshots/expressive-system.png)

[Watch the shapes move](docs/screenshots/expressive-system.gif) ·
[Open the comparison screenshot](docs/screenshots/compare-styles.png) ·
[Validation](docs/VALIDATION-0.25.md)

**Desktop → Compare styles** opens all 31 looks for a widget. Pick one,
**Pin on left**, then browse alternatives on the right. Try **Battery → Split**
against **Halo**, or **Weather → Tonal** against **Bloom**. The gallery uses
sample data. **Use style** edits the project; **Cancel** discards the choice.

- **403 desktop appearances.** Readouts get distinct arrangements of captions,
  icons, cell meters, open arcs and large type. Notes, tasks, calendar, media
  and lyrics use shaped actions and new emphasis for dates, credits and counts.
- **General → Dynamic color.** Choose Expressive, Vibrant, Tonal spot or
  Monochrome. QSGen computes Material tones locally from the seed or palette
  accent and uses them across the editor, widgets, bar and popovers.
- **General → Shape rhythm.** Shape flow, Soft bounce and Gentle sway change
  how the outlines move. Corners fold in pairs or travel around a panel,
  petals rotate, and organic forms change contour around steady text.
  Clock Studio keeps its own controls and 24-second default turn.
- **Bar and controls.** Connected items share tight inside corners. Sliders
  separate the track at the thumb. Popovers open from the bar edge with
  matching tonal headers. Try **Command deck** or **Connected chips**.
- **Transparent visualizers.** Petals, ribbons, ridges and mirrored steps
  respond to real audio. Choosing a visualizer style sets Wave shape to Preset;
  select a custom shape afterward to override it.

Open **Live preview** to inspect a fresh export. Apply remains an explicit,
backed-up action. Existing style IDs, placement, locks and saved documents
carry forward. The images above show the editor and native Qt components
with illustrative content.

## 0.24.0 — Clock Studio

![Eight native Clock Studio looks](docs/screenshots/clock-collection.png)

[Watch the petals move](docs/screenshots/clock-collection.gif) ·
[See the live editor](docs/screenshots/clock-studio.png) ·
[Validation](docs/VALIDATION-0.24.md)

**Desktop → select a clock → Properties → Open Clock Studio.** Start with
**Iris • Bloom** for a digital time window and analog hands, or **Sorbet •
Scallop** for a warm dial with fine minute marks. The large preview follows
local time. **Use dial** makes one undoable project edit. Cancel discards the
draft. Live preview renders a fresh export; Apply remains explicit.

- **A round, centered dial at any aspect ratio.** Bloom, Clover, Ripple and
  Scallop now use the shorter edge for both axes. Petals, hands and indices
  share the same center, even at odd sizes. Date and time windows occupy
  reserved edge positions clear of the hands. Resizing does not stretch a dial.
- **Eight curated looks**, eight dial palettes plus the project Material theme,
  three finishes, three hand shapes and six hour-mark options. Mix them freely.
- **Analog, hybrid, digital or stacked**, with five date options. Choose a
  12/24-hour preset, show seconds or enter a custom Qt format. The bar clock
  also gets the format picker, with its own separate value.
- **Clockwise, counterclockwise, unfurl, pendulum or still.** The default turn
  takes 24 seconds. Half and quarter speed slow the petals alone. Choose sweep,
  tick or hidden for the second hand. Global Motion Off stops decorative
  animation while the clock keeps time.

Existing round clock IDs use the new renderer automatically. Choose a fresh
Live preview from this build to see the change on the desktop. A custom corner
radius takes precedence over petals; clear it in Clock Studio to restore them.
The images above use fixed sample time for comparison; the exported clock
uses the local system clock.

## 0.23.1 — motion that belongs to the shape

The 0.23.0 editor stopped animation on selected or hovered widgets. The native
widget also stopped on hover or ordinary keyboard focus. That made the animation
disappear precisely when you tried to inspect it. Earlier idle tests disabled
hover and missed this production UI path.

![Actual native shape-specific motion, after arrival](docs/screenshots/shape-specific-motion.gif)

[Selected and hovered editor recording](docs/screenshots/editor-expressive-motion.gif)

- **Different shapes, different motion:** spiked/lobed forms rotate slowly
  (24 seconds per turn by default), square corners flow independently and
  pillow/organic forms morph their own outlines. Text and controls stay steady;
  the shared floating, tilting and breathing transforms are gone.
- **Selection, hovering and ordinary focus no longer stop motion** in the canvas,
  gallery preview or generated widgets. No orbiting lines or clock dot strips return.
- **Actual interaction holds the current shape:** native text editing and held
  controls pause without snapping back or moving underneath the pointer.
  Editor dragging/resizing still uses stable placement geometry.
- **Bar items follow their shapes too:** petal controls rotate slowly and rounded
  controls change corners, without moving popover anchors or text.
- **The running version is visible** in the header and window title.
- Real editor tests reproduce the selected/hovered state after arrival, compare
  cropped widget pixels and confirm saved project data is unchanged. The two
  new UI checks fail against preserved 0.23.0 and pass with this correction.

[Validation and limits](docs/VALIDATION-0.23.1.md)

Open the **0.23.1 AppImage** to get this correction; an already-running 0.23.0
window does not update in place. Native widgets need a fresh preview or an
explicitly regenerated/applied export. Nothing is applied or restarted automatically.

## 0.23.0 — animate the widget, not a line around it

The 0.22 traveling lines were the wrong interpretation of the animation request.
They are removed—not just hidden or recolored.

![Actual widget motion](docs/screenshots/ambient-loops.gif)

- **The widgets themselves move:** their existing content gently breathes,
  floats or sways, and their own Material shapes morph continuously. No added
  orbiting stroke, dot, trail or standalone kinetic ornament is painted.
- **Three intrinsic motion styles:** Shape flow, Soft bounce and Gentle sway.
  Existing saved motion preferences still load; the previous pattern names map
  to these styles. Amount, duration and the motion-off switch remain editable.
- **Usable controls:** motion settles while you hover, press or focus a widget.
  Typing, pointer actions and keyboard interaction do not chase moving targets.
  Stored placement, dimensions and locks remain unchanged.
- **Removed the clock dot-on-track strips**, including the bottom seconds
  decoration and Hero's smaller strip. Real media/volume sliders, playback,
  system gauges and audio visualizers are not removed or falsified.
- **Bar motion uses its own shapes**, not traveling lines. Its layout, controls,
  presets and centered zones remain.

Hidden windows and Motion Off stop idle motion. Visualizers remain entirely
audio-driven, transparent and click-through.
[Validation and limits](docs/VALIDATION-0.23.md)

Nothing is applied or published automatically. Restart preview or regenerate and
explicitly Apply to update a previously generated/running configuration.

## 0.22.0 — motion you can see, a bar worth building around

The previous ambient effect was too faint. This release adds clearly visible,
constant-speed accents that travel around widget surfaces, plus a small kinetic
motif for unboxed compositions. They continue after arrival and without hover;
readouts, editors and buttons do not drift.

![Eight new native Material bar architectures](docs/screenshots/material-bars.png)

- **Three continuous motion patterns:** Traveling accents, Constellation and
  Ribbon. Adjust visibility and cycle duration in General; the default is 90%
  visibility and a six-second cycle. Motion Off and zero spring strength stop
  decorative loops; hidden native windows pause them. Audio visualizers remain
  driven only by real audio.
- **Eight new bar architectures:** Command deck, Split dock, Orbit hub, Color
  ribbon, Petal clusters, Studio shelf, Quiet line and Breeze rail. These change
  the hierarchy, grouping, containment, clock treatment and shape vocabulary,
  rather than repainting the same row of pills.
- **Better bar details:** stacked time/date or a seconds-orbit clock, contextual
  media/window captions, petal-shaped controls, real percentage strips,
  morphing press states, anchored popovers and continuous decorative accents.
  The center stays centered; crowded sides remain scrollable.
- **Six additional widget families:** Color bento, Soft square, Tonal ribbon,
  Fan studio, Corner stage and Type atelier. Every desktop widget now has 31
  named appearances: **403 complete choices**, including six additional
  transparent, audio-driven visualizer geometries.
- **Easy to try:** the Bar workspace now has a preset chooser. The four previous
  presets and all individual settings remain available. Existing projects keep
  their bar architecture until you explicitly choose another.

[Watch steady-state motion](docs/screenshots/ambient-loops.gif) ·
[Dark bars](docs/screenshots/material-bars-dark.png) ·
[New notes](docs/screenshots/extra-material-notes.png) ·
[New calendars](docs/screenshots/extra-material-calendar.png) ·
[New lyrics](docs/screenshots/extra-material-lyrics.png) ·
[Validation and limits](docs/VALIDATION-0.22.md)

Saved notes/tasks, old appearance IDs, content/order, explicit overrides,
placement and locks remain. Preview is isolated. Apply is explicit, backed up
and atomic; nothing starts/restarts or publishes automatically.
**Restart preview or regenerate and explicitly Apply to update old generated
QML.** Updating the editor alone does not replace a running configuration.

## 0.21.0 — different tools, not the same card

This pass tackles the repeated calendars, notes, tasks and media controls, plus
the weak Split/Orbit/Satellite/Connected family. The approved lyric and audio
visualizer catalogs are unchanged; themes, bar customization and hover behavior
are retained.

![Independent calendar compositions](docs/screenshots/calendar-redesign.png)

- **Calendars:** 25 independently composed choices using month grids, date
  posters, horizontal/vertical weeks, radial dates, agenda-style date lists,
  quarter views and month/year selectors. Multi-part views share their selected
  day; Today resets both the displayed month and selection.
- **Notes:** 25 different editing compositions—open typography, margin/gutter
  notebooks, facing summary/editor pages, centered letters, poster writing,
  dot grids, narrow reading areas and side controls. Each keeps one editable,
  scrollable plain-text note and the same storage key.
- **Tasks:** 25 compositions with boards, columns, cards, steps, focus lists,
  compact/numbered lists and differently placed entry controls. Completion,
  removal, order and persistence remain real—not decorative checkboxes.
- **Media:** independently placed cover/disc art, track typography, transport
  controls and real playback sliders. Minimal layouts retain previous/play/next
  through the native right-click/Menu-key actions.
- **Better instruments:** Split, Orbit, Duo, Satellite, Connected and Balance
  layouts across clocks, resources, weather, battery, storage, focus and greeting
  widgets have usable secondary information, not abandoned side shapes. Orbit
  instruments use concentric circles; resources can pair CPU/memory instruments.
  Hero clock is now an offset type poster; Quiet is unboxed and restrained.
- **Continuous smooth loops:** slow surface breathing, shape interpolation and
  decorative orbital dots run without hovering. Readouts, editing targets and
  controls stay still; audio/system values are never animated into fake activity.
  Turn off **General → Continuous smooth ambient loops** independently, or use
  **Widget motion → Off** to stop all decorative motion.

[Clocks](docs/screenshots/clock-redesign.png) ·
[Notes](docs/screenshots/notes-redesign.png) ·
[Tasks](docs/screenshots/todos-redesign.png) ·
[Media](docs/screenshots/media-redesign.png) ·
[Resources](docs/screenshots/resources-redesign.png) ·
[Weather](docs/screenshots/weather-redesign.png) ·
[Watch a full native loop](docs/screenshots/ambient-loops.gif) ·
[Validation and limits](docs/VALIDATION-0.21.md)

**Validation:** all 630 tests pass, plus 67 focused checks on the delivery runtime
and three final-AppImage smoke tests. Module/resource/font-license, wheel,
source/archive and checksum verification accompany the local release.

Native calendar/media widgets offer all navigation actions by right-click or
the Menu key, including minimal layouts without visible button docks.
Artwork/titles/locations/tasks are not fabricated; documentation captures use
explicitly labeled original samples.

Saved content, appearance IDs, explicit customization, dimensions, placement
and locks remain. Preview stays isolated; Apply remains explicit, backed up and
atomic, and never starts/restarts a shell. Restart preview or regenerate/re-export
and explicitly **Apply** to update old generated QML.

## 0.20.0 — lyrics without a common frame

The 0.19 lyrics still shared too much: the same title, centered reading area,
artist line and three-button footer. This pass removes that common architecture
instead of changing its outline again.

![Nine real lyric compositions](docs/screenshots/lyrics-redesign.png)

- **Different silhouettes and reading orders:** Bare type, Subtitle,
  Conversation, Record sleeve, Karaoke, Transcript, Headline, Bento and Timecode.
  The full 25 also include facing pages, overlapping cards, a side rail,
  quotation, orbit, cloud, petal, prism, whisper and connected duplex.
- **Not just style names:** artwork, metadata, transport controls, current/next
  lines, timecodes and containment are independently placed. Some layouts are
  unboxed, others are split or use several small surfaces. There is no required
  header/footer.
- **Real reading primitives:** scrollable transcripts/timecode columns, individual
  timed word tiles, facing verse pages, overlapping previous/current/next cards
  and display typography. Timed tiles change with real word timestamps.
- **The old override is fixed:** Quote/Spotlight no longer forces an explicitly
  named appearance into the same renderer. Global/custom still resolves the
  saved layout variant.
- **Controls remain reachable:** right-click a native lyric widget, or focus it
  and press the Menu key, for Play/pause, Follow and Retry. Individual compositions
  keep only the visible actions that belong in their layout.
- **Polish:** better text fitting, authored corner hierarchy that follows the
  roundness setting, a clearer soft diamond/cloud outline, and tone-aware lyric
  library previews with useful descriptions.

[Dark comparison](docs/screenshots/lyrics-redesign-dark.png) ·
[All 25, light](docs/screenshots/identities-lyrics.png) ·
[All 25, dark](docs/screenshots/identities-lyrics-dark.png) ·
[Lyric editor](docs/screenshots/lyrics-editor-dark.png) ·
[Validation and limits](docs/VALIDATION-0.20.md)

**Validation:** all 607 tests and three final packaged smoke tests pass.
Bundled modules/resources/font license, wheel, lint, shell syntax and delivery
checksums are verified.

Saved content, appearance IDs, explicit customization, dimensions, placement
and locks remain. Resize handles stay editor-only; visualizers remain unboxed,
audio-driven and click-through. Nothing is applied automatically: restart preview
or regenerate/re-export and explicitly **Apply** to update old generated QML.

## 0.19.0 — centered, shaped, and made for reading

Another full composition/component pass in response to feedback, informed by
[Wear's M3 Expressive guidance](https://developer.android.com/design/ui/wear/guides/get-started/apply)
and the independent [Material Expressive web showcase](https://materialwebunofficial.github.io/).
The desktop adapts their hierarchy, symmetric grouping, varied shapes and type;
it does not copy a watch interface or bundle either site's code/assets.

![The dark Material editor](docs/screenshots/desktop-dark.png)

- **A visible Dark mode toggle:** the header switches the whole editor, navigation,
  controls, gallery previews and exported theme. Saved with the project.
- **Centered compositions:** primary readouts/captions align within their own
  containers; action groups have deliberate bounds. A new starter desktop is
  centered without moving existing cards.
- **Better shape families:** original smooth Bezier pebbles, pillows, rounded
  diamonds, arches, leaves, blooms and scallops replace the one-wavy-circle
  approach. The editor and QML use the same paths and hover morphs.
- **A redesigned editor:** labeled navigation rail, quieter side sheets, clearer
  workspace headings, less pill-shaped input clutter and light/dark tonal hierarchy.
- **Lyrics rebuilt:** 25 named presentations, including Center stage, Album &
  verse, One line, Karaoke, Subtitle, Transcript, Timeline, Vinyl, Type poster,
  Line stack, Duet, Quotation and Quiet verse. These have different reading
  structures, not just different corner decorations.
- **Real lyric behavior remains:** timed word highlighting, current/upcoming
  lines, scrolling/following, double-click seeking when allowed, retry and
  selectable unsynced text. Isolated preview never seeks a real player.

[Lyric comparison](docs/screenshots/lyrics-redesign.png) ·
[Dark lyric layouts](docs/screenshots/lyrics-redesign-dark.png) ·
[Full lyric gallery](docs/screenshots/identities-lyrics.png) ·
[Light editor](docs/screenshots/desktop.png) ·
[Design decisions](docs/MATERIAL-EXPRESSIVE.md)

Content/storage keys, explicit customization, placement and locks remain.
Audio visualizers remain unboxed/click-through and driven by real input.
Resize handles remain editor-only. Preview is isolated; Apply stays explicit,
backed up and atomic, and never starts/restarts a shell.

Restart preview, or regenerate/re-export and explicitly **Apply** to update
already-generated widgets. README history below is retained.

**Validation:** all 600 tests pass; three final packaged smoke tests pass. Source/
bundle/font-license, lint and shell checks passed. [Details and limits](docs/VALIDATION-0.19.md).

## 0.18.0 — Material Expressive is the app, not a skin

The previous updates did not go far enough: the editor had a separate visual
language, its canvas was static, and old compositions were merely softened.
This release replaces that approach after studying Google's
[Building with M3 Expressive](https://m3.material.io/blog/building-with-m3-expressive)
and [motion-physics guidance](https://m3.material.io/blog/m3-expressive-motion-theming).

![The actual Material editor](docs/screenshots/desktop.png)

- **The whole editor:** Material surfaces/roles, emphasized typography, pill
  actions, grouped lists, selected navigation, menus, fields, switches/checks and
  palette/gallery styling. The editor follows the selected seed/palette/tone.
- **A fresh, Material-only widget catalog:** all 325 choices use authored
  containment, readouts, type and shapes—Tonal, Split, Pebble, Bloom, Stadium,
  Clover, Orbit, Hero, Connected, Air, Sidecar and other Material compositions.
  Old appearance IDs remain compatible, but there is no Original visual bypass.
- **Roboto Flex:** the open-source variable font is bundled, licensed and
  exported. No runtime font download; explicit user fonts still win.
- **Motion you can see in the editor:** staggered spring arrivals, shape hover
  response, animated style previews and clock seconds. Choosing a style replays
  its motion; **Replay motion** is also available on the Desktop toolbar.
- **Native widget motion:** arrival starts when its window is visible; hovering
  lifts/morphs the real composition. Analog hands and seconds indicators follow
  the real clock. Value, gauge, task, lyric and control transitions remain.
- **The same system on the bar:** Material presets, state layers, press ripples,
  workspace/selection transitions, popovers, page changes and quick settings.
- **Spatial vs effects:** springs handle shape/position/size, while color/opacity
  effects avoid overshoot. Editor spring retargeting retains current velocity.

[Watch the actual editor animation](docs/screenshots/editor-expressive-motion.gif) ·
[Watch native QML widget/bar motion](docs/screenshots/material-expressive-motion.gif) ·
[Design decisions and source mapping](docs/MATERIAL-EXPRESSIVE.md)

**Motion Off** stops decorative animation and editor timers. Hidden canvas/gallery
timers stop. Idle notes do not constantly bounce: hover, style selection, data
changes and controls trigger appropriate motion. Demonstration/illustration
data is labeled; audio movement still comes only from real input.

Content, storage keys, placement, locks and explicit overrides remain. Legacy
Original flags are normalized to Material on load. Resize handles remain
editor-only, visualizers remain unboxed/click-through, and Apply remains explicit,
backed up and atomic—without launching/restarting a shell.

Restart preview or regenerate/re-export and explicitly **Apply** after updating.
The 0.18 source includes the Roboto Flex SIL Open Font License.

**Validation:** 593 tests passed, followed by 74 focused checks after the final
layout adjustment; three final packaged smoke tests passed. Bundle/resource,
font-license, lint and shell checks passed. See [validation and limits](docs/VALIDATION-0.18.md).

## 0.17.0 — Material everywhere, including the bar

**Every desktop appearance and all three layout variants now use Material 3
Expressive in Material mode—including Global/custom.** You no longer have to
choose a named face to avoid the old rendering path. Saved appearance/layout
IDs, notes/tasks, fonts, locks and positions are retained.

![Material widgets and the actual generated bar](docs/screenshots/material-expressive-light.png)

### Material bar customization

Choose **General → Material 3 Expressive bar**: **Pixel rail**, **Connected chips**,
**Floating islands** or **Expressive pills**. This changes presentation only—not
your widget content or ordering. Existing explicit background/border overrides
remain; clear them when you want the new tonal defaults.

- Surface roles: Tonal, Surface, Primary, Secondary and Tertiary.
- Capsule, rounded or explicitly custom outer corners.
- None, tonal, filled or connected item containers.
- Clock/launcher emphasis, existing width/alignment/zone spacing/insets, and a
  separate bar/popover motion toggle.
- The bar editor illustration follows these choices, as does exported QML.
- Popovers and utility controls use the same tonal roles, type, pill buttons,
  focus/state layers and sliders. Quick settings has large Wi-Fi/Bluetooth tiles
  and thick audio/brightness sliders; unavailable controls are not fake actions.

![Four actual Material bar presets](docs/screenshots/material-bars.png)

### More than entry fades

- Press-position ink ripples, animated corner changes, springy presses and
  selected/open state transitions.
- Workspace pills expand on selection; changing bar values settle in smoothly.
- Popovers open/close with fade/scale/translation; control-center pages transition
  without destroying unsaved notes.
- Focus shows Start/Pause correctly, a readable control row, active bar state
  and a wavy progress track while the real timer runs. Work/break progress stays
  tied to the real countdown.
- Existing clock-hand/gauge interpolation, task completion, lyric following and
  value transitions remain.

**Motion → Off** disables decorative animation. Bar motion can also be disabled
separately. Audio spectra still follow real audio and remain wave-only and
click-through; resize handles remain editor-only.

[Watch the actual QML animation demo](docs/screenshots/material-expressive-motion.gif) ·
[Dark version](docs/screenshots/material-expressive-dark.png)

Restart preview or regenerate/re-export and explicitly **Apply** to update an
older applied shell. You do not need to switch away from Global/custom.
**Original** remains an explicitly selected compatibility design language, not
an exception hidden among the Material appearances.

`python scripts/capture-material-bars.py` reproduces the bar comparison.
The demonstration capture uses QtTest input events; QtTest is needed only for
that developer capture script, not for running QSGen or an exported shell.

## 0.16.0 — Material 3 Expressive inspired, with motion

The distinct layouts now share a quieter, Pixel-inspired finish: coordinated
tonal surfaces, generous rounded shapes, clearer sans-serif type and capsule
controls. This is an original interpretation, not a Pixel UI/assets port.

![Material-inspired widgets in light tones](docs/screenshots/material-expressive-light.png)

- **General → Widget design language → Material 3 Expressive** is the default.
  **Original** restores the 0.15 materials and typography.
- Set **Expressive tone** to Light, Dark or Auto, pick a **seed color**, or link
  the seed to the selected palette. Corner size and spring strength are editable.
  A widget's existing **Use global palette** toggle derives its tonal roles from
  the palette accent instead. Explicit text/font/background overrides still win.
- **Motion:** soft widget arrivals, springy pressed/hovered controls, animated
  large-value changes, gauge interpolation, smooth analog hands, calendar
  selection transitions, task completion and playback-following lyrics.
  **Motion → Off** disables decorative motion; **Expressive spring strength → 0**
  disables the added expressive motion. Audio spectra still follow real audio,
  never a fabricated idle loop.
- New widgets added with **Add** start with a named face. Existing Global/custom
  choices remain untouched: choose a named face to use the redesign, then restart
  preview or regenerate/re-export and explicitly **Apply**.
- Notes/tasks keep their storage keys; saved content, placement, locks and
  editable QML exports remain. Resize handles stay editor-only. Audio stays
  transparent, unboxed and click-through.

[Dark preview](docs/screenshots/material-expressive-dark.png) ·
[Animated demonstration](docs/screenshots/material-expressive-motion.gif)

The palette uses gamut-mapped OKLCH and contrast-checked role pairs, not Google's
HCT implementation. Contrast checks cover opaque role pairs, not arbitrary
wallpapers, artwork, opacity changes or user overrides. Font defaults use the
system sans-serif; no Google fonts/assets are downloaded.

Design references: [Google's Expressive research](https://design.google/library/expressive-material-design-google-research)
and [Material motion](https://m3.material.io/styles/motion/overview).
Reproduce the sample renders with `python scripts/capture-expressive.py --tone Light --animate`
and `--tone Dark`; they use isolated Quickshell with original demonstration data.
The per-widget galleries below now show the Expressive treatment.

## 0.15.0 — different widgets, not different card skins

The previous redesign still looked too related. This release replaces its
shared title-bar/card/body approach with **325 complete compositions**:
**25 per desktop widget**, including 25 different unboxed spectrum geometries.

![Six actual clock compositions—not six versions of one card](docs/screenshots/face-redesign.png)

- **No repeated widget header, icon badge, lock button or card padding** on the
  25 redesigned choices. Each face owns its structure, footprint, material,
  typography and control placement.
- **Clocks:** flip blocks, bare offset digits, ceramic watches, departure strips,
  word clocks, radar dials, LCD modules, editorial typography and other forms.
- **Calendars:** radial dates, week strips, vertical lists, oversized day posters,
  stamp grids and month matrices—not always the same month grid.
- **Notes and tasks:** real editors/checklists inside open typography, notebooks,
  console layouts, split columns, bubbles, sticky tiles, receipts and other
  compositions. Existing data keys, explicit saving and keyboard/pointer input
  are retained.
- **Media and lyrics:** disc/sleeve, text-only, narrow split, terminal, subtitle,
  poem and poster treatments. Live MPRIS/LRCLIB/local-LRC data remains behind the
  presentation; real word timestamps are not invented.
- **Gauges, weather, focus and greeting:** dedicated compositions for each widget,
  not the old generic primary/secondary readout.
- **Audio:** 25 preset geometries now include petals, threads, terrain, braid,
  dot matrices, fan, wing and spiral projections. Still audio-driven, transparent
  and click-through—never a card or a clock-driven fake waveform.

Each choice has a **widget-specific name** in its folder and Appearance selector.
Styles deliberately use different material palettes as well as shapes/fonts.
Enable **Properties → Use global palette instead of this face's materials** when
you want theme colors; explicit font/text-color overrides remain supported.
System fonts fall back through Qt; none are downloaded or bundled.

**Global/custom** remains the compatible legacy layout. To see the redesign,
choose one of the 25 named faces, then **restart preview or regenerate/re-export
and explicitly Apply**. New faces move with **Alt+drag** at runtime; locking and
resizing remain available in the editor. No visible editing chrome is added to
the applied designs.

<details>
<summary>Compare all 25 designs for every widget (actual generated QML)</summary>

| Widget | Comparison gallery |
|---|---|
| Clock | [25 clocks](docs/screenshots/identities-clock.png) |
| Calendar | [25 calendars](docs/screenshots/identities-calendar.png) |
| Notes | [25 note faces](docs/screenshots/identities-notes.png) |
| To-dos | [25 task faces](docs/screenshots/identities-todos.png) |
| Resources | [25 instruments](docs/screenshots/identities-resources.png) |
| Media | [25 players](docs/screenshots/identities-media.png) |
| Lyrics | [25 lyric faces](docs/screenshots/identities-lyrics.png) |
| Weather | [25 weather faces](docs/screenshots/identities-weather.png) |
| Battery | [25 battery faces](docs/screenshots/identities-battery.png) |
| Storage | [25 storage faces](docs/screenshots/identities-storage.png) |
| Focus | [25 focus faces](docs/screenshots/identities-focus.png) |
| User | [25 greeting faces](docs/screenshots/identities-usercard.png) |
| Audio | [25 spectrum geometries](docs/screenshots/identities-visualizer.png) |

Galleries clearly label original sample art/text/lyrics/spectrum data. They do
not capture user audio or fetch public lyrics/artwork.

</details>

The original compositions live in `src/qsgen/faces.py` and are exported as editable
`Theme.widgetFaces` data. Shared drawing primitives and data services remain;
there is no shared outer card masquerading as 25 complete designs.

## 0.14.0 — beyond the frame

- **Place widgets beyond the monitor:** enable **General → Allow widgets beyond
  monitor edges**. Drag into the editor gutter or enter negative Left/Top
  coordinates. Oversized widgets retain their authored size and are clipped at
  the output edge, not pushed back inside. **Bring widget onto monitor** recovers
  a selected unlocked widget. Resizing remains editor-only.
- **25 redesigned widget identities:** independent content grids, typeface
  defaults, reading order, gauges, paper/list treatments and shapes—not just a
  shared card recolor. Clock identities include flip blocks, vertical digits,
  analog/radar dials and words. Existing explicit fonts, content, layout IDs,
  geometry and locks remain; **Global/custom** keeps its existing body layouts.
- **A more fluid audio visualizer:** Silk, Mirror, Ribbon, Contour, Orbit, Spikes,
  Dots and Steps geometry; separate attack/release smoothing, bass gain, response
  curve, height, soft halo, two-color gradient, ribbon fill and silence hiding.
  It stays transparent and click-through in **every** appearance. Preset geometry
  can be overridden. All movement follows actual Cava levels.
- **Lyrics rebuilt:** scrollable playback-following transcript, cinema/quote
  treatments, track/artist metadata, optional player artwork, double-click a line
  to seek, play/pause, retry, ±0.2s timing controls and configurable context,
  inactive opacity and highlight color. Enhanced LRC word timestamps enable real
  word highlighting; ordinary LRC remains line-synced, without invented karaoke.
- **More taskbar customization:** width percentage and alignment, vertical inset,
  pill corners, separate zone spacing, background/border color overrides,
  accent-edge location/thickness, hover highlighting and optional space reservation.
- **All-in-one taskbar panel:** click **Center** on a new project's bar, or add
  **All-in-one control center** from the library/General. Dashboard has output
  volume/mute, microphone mute, brightness, Wi-Fi/Bluetooth controls and settings,
  system/battery status. Media, Agenda, Notes and Power pages include playback/
  seeking, month calendar, panel tasks, scratchpad and confirmed session actions.
  Device-changing controls are disabled in preview. Panel notes/tasks have
  separate storage keys; navigation retains unsaved edits.

![Actual control-center dashboard; preview controls are read-only](docs/screenshots/controlcenter-dashboard.png)

<details>
<summary>See the redesigned identities rendered by Quickshell</summary>

![Clock identities](docs/screenshots/identities-clock.png)
![Note identities](docs/screenshots/identities-notes.png)
![Lyric identities, original sample lyrics](docs/screenshots/identities-lyrics.png)
![Wave identities, explicitly illustrative spectrum levels](docs/screenshots/identities-visualizer.png)

</details>

Fonts are system fonts with Qt fallbacks, not bundled downloads. Design identity
data lives in `schemas/desktop-identities.json`; generated QML remains editable.
This is not 325 copied shell configurations: shared data/services are retained
behind independently specified compositions. Artwork is optional for lyrics and
may load the URL supplied by the player. No new lyrics provider/account is needed.

**Restart preview or regenerate/re-export and explicitly Apply** for the new QML.
Nothing automatically rewrites or restarts your applied shell.

## 0.13.1 — wave-only audio, editor-only resizing

- **No visualizer box in any style:** only a transparent, click-through audio
  wave, with no background, border, header, icon, controls or status caption.
  Existing saved surface overrides cannot bring the box back.
- **Wave / Mirror wave / Dot wave** layouts use real Cava frequency levels.
  Motion smoothing settles at silence; Off shows live levels without interpolation.
  Properties offers **Wave color**, **Wave line thickness** and visual gain.
  Appearance presets affect line weight/tint, not card chrome.
- **Resize only in the Desktop editor**, using edges/corners or exact dimensions.
  Live preview and exported/applied widgets have no resize grips or edge cursors;
  legacy runtime sizes cannot override editor dimensions.
- Independent renderer inspired by the transparent desktop-overlay concepts in
  [GLava](https://github.com/jarcode-foss/glava) and
  [Panon](https://github.com/rbn42/panon), using
  [Cava's raw output](https://github.com/karlstav/cava#output).
  No upstream code or artwork was copied. This is a stylized spectrum wave,
  not a PCM oscilloscope.

**Restart preview or regenerate/re-export and explicitly Apply** to update runtime
QML. Updating QSGen does not silently rewrite an already applied configuration.

## 0.13.0 — living desktop widgets

- **Pointer resizing:** drag **any edge or corner** in the editor. (The generated
  desktop also supported resizing in 0.13.0; this is editor-only as of 0.13.1.)
  Resize cursors show the hit area; opposite edges remain anchored,
  minimum sizes/output boundaries are enforced, and locked cards do not resize.
- **Motion:** all cards get arrival/hover transitions; **Lively** adds gentle
  icon breathing. Meter fills, task progress/hover and analog hands transition
  smoothly. **Off** disables decorative animation without stopping live data.
- **General customization:** open the right-hand **General** tab for motion mode,
  animation duration, hover accent, header density, content padding, resize hit
  area and editor snap-grid size, in addition to the existing bar settings.
- **Automatic animated lyrics:** a new desktop lyrics card follows the playing
  MPRIS player and queries LRCLIB automatically. It shows previous/current/next
  lines, slides/fades changes, supports timing adjustment and a preferred player,
  and caches results. Plain lyrics remain scrollable and are labeled unsynced.
- **Two new widget concepts:** User & greeting (local name/date/uptime), and an
  actual **cava** audio visualizer (now Wave, Mirror wave and Dot wave layouts).
  Missing audio/backend support is reported in diagnostics, not on the wave;
  QSGen does not invent beat data.
- **Eight Wallhaven-inspired palettes:** four hand-picked SFW images, with dark
  and light companions. **46 themes**, **13 desktop widgets**, **39 layout
  variants**, and **25 appearances per widget** are now available.

![Actual new widget rendering with explicitly labeled sample lyrics/audio](docs/screenshots/live-widgets.png)

### Wallpapers that inspired the new palettes

| Theme pair | Wallpaper | Original source supplied by Wallhaven |
|---|---|---|
| Sakura Rail · Night / Day | [Cherry-blossom railway — yqg6r7](https://wallhaven.cc/w/yqg6r7) | [Artist page](https://www.artstation.com/artwork/NqANDP) |
| Violet Eclipse · Night / Dawn | [Cosmic violet landscape — k81776](https://wallhaven.cc/w/k81776) | [Artist profile](https://www.deviantart.com/kvacm) |
| Mineral Blue · Night / Light | [Faceted blue texture — w5m6yr](https://wallhaven.cc/w/w5m6yr) | Not supplied |
| Emerald Falls · Night / Day | [Forest pools and waterfalls — gwm2z3](https://wallhaven.cc/w/gwm2z3) | [Photographer page](https://www.flickr.com/photos/ralfs-fotos/55355983103/) |

These are curated palette interpretations, not exact image-to-palette exports.
Selecting one exposes **Open wallpaper on Wallhaven…** in Palette. It opens your
browser only: QSGen does not silently download, redistribute or install the art.
Check the original image's license before sharing it. Provenance is recorded in
`schemas/wallpapers.json`.

<details>
<summary>See the eight wallpaper-inspired palettes rendered by Quickshell</summary>

![Wallhaven-inspired dark palettes](docs/screenshots/theme-wallhaven-dark.png)

![Wallhaven-inspired light palettes](docs/screenshots/theme-wallhaven-light.png)

</details>

### Lyrics setup and privacy

Add **Desktop → Live lyrics**, start an MPRIS-capable player, and select your
appearance/layout. New desktop lyrics cards use **Auto (LRCLIB)**; existing
projects keep their explicit Local/Online/Off choice. The bar still defaults to
Local LRC. Auto sends **artist, title, album and duration** to LRCLIB, not audio
or a ListenBrainz account. No API key is needed. ListenBrainz is a listening
history service, not the lyrics provider used here.

Use **Local LRC** or **Off** to prevent online lookup. Requests are debounced and
cancelled on track/source changes, exact lookup has a conservative search fallback,
and `Retry-After` is respected. No lyrics/metadata cache is written to disk.
Word timestamps take priority. For ordinary synced lyrics, the colour change
is estimated within each line. Untimed text stays readable without highlighting.

### DarkShadowShell concepts, independently implemented in this earlier release

The [DarkShadowShell feature list](https://github.com/shadowww-dev/DarkShadowShell#features)
was reviewed for ideas, not copied QML, scripts, installers or assets:

| Concept | QSGen implementation |
|---|---|
| Clock, calendar, notes, tasks, weather | Existing independent widgets, now with shared motion/interaction controls |
| Music, now-playing, lyrics | MPRIS controls and automatic LRCLIB line following |
| Resource/battery/storage gauges | Existing tiles, rings, segments and smoothed fills |
| Greeting/user profile | New local User & greeting widget |
| Audio visualization | Optional cava spectrum: Wave, Mirror wave, Dot wave; no container |
| Focus timer | Existing work/break timer and ring layouts |

GPU/temperature monitoring, notification/lock-screen ownership, docks and
compositor/wallpaper management are **not** claimed as part of this update.

## What changed from 0.7.0 to 0.15.0?

Compared with 0.7.0, QSGen now has **46 themes instead of 14**, **25 appearance
styles for each of 13 desktop widgets**, **39 separate layout variants**, named
output selection, and more reliable preview/task/window handling.

| Version | Changes |
|---|---|
| **0.7.0 — baseline** | Global and per-widget fonts, sizes, weights, spacing, text/icon controls and individual card surfaces. These controls remain available; they are not new in 0.12. |
| **0.7.1** | Named output selection, logical-size matching and portrait support. Explicit task **Add**, saved scratch notes/tasks retained through automatic preview restarts, and a scrollable long Properties inspector. |
| **0.8.0** | One Desktop folder per widget, searchable/draggable choices and three real content layouts per widget: **33 layouts**, including analog/split clocks, task boards, rings and meters. README and detailed guide separated. |
| **0.9.0** | **15 appearance presets per widget**, independent of content layout. Separate Appearance/Layout selectors, preserved old-project defaults and surface overrides, plus explicit Qt window cleanup to address a shutdown crash. |
| **0.10.0** | Presets rebuilt as visual systems: different headers, grids, glass sheen, layered frames, primary display weights and matching inner controls. Fixed minimum-size media controls and tightened short meter layouts. |
| **0.11.0** | **10 additional styles → 25 per widget**: Ticket, Postage, Spine, Editorial, Paper stack and other distinct shapes/compositions. Adaptive clock sizing, transparent-cutout checks, and pointer tests for relocated headers and task controls. |
| **0.12.0** | **24 new themes → 38 total**, with 12 new dark and 12 new light palettes spanning all four bar shapes. Reused gallery buttons and deferred editor cleanup, new-palette contrast checks, real bar/card renders for every theme, expanded-gallery navigation tests and this cumulative release summary. |
| **0.13.0** | All-edge/corner pointer resizing, motion/reduced-motion controls, more general customization, automatic animated lyrics, greeting/audio widgets and eight Wallhaven-inspired themes. |
| **0.13.1** | Wave-only transparent visualizer in every preset, line thickness/color controls, and resizing restricted to the editor. |
| **0.14.0** | Opt-in off-screen placement, redesigned inner widget identities, enhanced audio/lyrics, more taskbar controls and an all-in-one taskbar panel. |
| **0.15.0 — this release** | Replaces the shared outer card/title-bar model with 325 complete compositions, material palettes, widget-specific names and 25 audio geometries. |

### Updating from 0.7.0

- Open your saved `.qsgen.json` project normally. Existing notes/tasks,
  typography, widget layouts, geometry and locks remain compatible.
- Projects without a saved appearance keep **Global / custom** styling. Choosing
  an appearance resets that card's custom surface overrides, but keeps its
  content, fonts and placement; subsequent custom values override the preset.
- Original theme IDs and palette values remain unchanged. Theme selection updates
  the shared palette and bar geometry, not your widget data or chosen card styles.
- Restart **Live preview**, or regenerate/re-export and deliberately Apply, to
  receive new QML. Updating the editor does not silently rewrite an applied shell.
- Saved preview data survives automatic restarts within that session; **Stop**
  discards it. Keep permanent data in your applied configuration, not preview.

## The 0.12 theme expansion

That set includes warm earth tones, cool marine/blue palettes, purple/pink
accents, green/olive desktops and neutral monochrome options. It brought the gallery to
**22 dark and 16 light themes in 0.12**; 0.13 adds four more of each (**26 dark /
20 light, 46 total**). Search and combine light/dark and bar-shape
filters in **Themes**.

| New dark theme | New light theme | Default bar shape |
|---|---|---|
| Solarized Night | Solarized Day | Flat |
| Rose Pine | Rose Pine Dawn | Islands |
| Kanagawa Ink | Kanagawa Lotus | Floating |
| Ocean Deep | Seafoam | Pills |
| Copper Night | Sandstone | Flat |
| Aubergine | Lavender Mist | Islands |
| Monokai | Parchment | Floating |
| Synthwave | Peach Cream | Pills |
| Cybermint | Mint Matcha | Flat |
| Cobalt | Ice Blue | Islands |
| Espresso | Linen | Floating |
| Graphite | Chalk | Pills |

Palettes inspired by named editor themes are adapted interpretations, not exact
upstream ports. Each preset includes colors, height, spacing, corners, margins
and a default bar shape; these remain editable.

![Twelve new dark themes, actual Quickshell renders](docs/screenshots/theme-expansion-dark.png)

![Twelve new light themes, actual Quickshell renders](docs/screenshots/theme-expansion-light.png)

All 14 earlier themes remain available. The new palettes are checked for text,
accent and secondary-text contrast on their opaque base/default card surfaces;
transparent styles and custom colors still depend on the wallpaper and overrides.

## 25 appearance styles for every desktop widget

Open **Desktop** to browse a folder for each widget. Expand a folder, select a
style, and inspect its illustration. **Drag a style onto the desktop**, activate
it with Enter/double-click, or click **Add / use style**. Existing cards also have
a **Properties → Appearance style** selector.

Every widget folder contains **25 appearance systems**: **325 choices across 13
widgets**. Version 0.11 adds actual silhouette and composition differences:
cutout tickets, scalloped stamps, stacked sheets, clipped corners, a vertical
title spine and a bottom-title editorial layout.

### Ten new designs

Brutalist · Terminal · Ticket · Spine · Editorial · Paper stack · Chamfer ·
Postage · Ledger · Duotone

![Ten new styles rendered by Quickshell](docs/screenshots/appearance-presets-new.png)

These are not different names for rounded cards: Spine moves the header to the
left edge; Editorial puts it below the content; Ticket, Postage and Chamfer
change the actual silhouette. Brutalist uses an offset hard shadow; Paper stack
has three sheets. Terminal, Ledger and Duotone use a compact titlebar,
ring-bound paper or a broad diagonal color field. All 25 can be combined with
the independent layout variants below.

### The existing 15 designs remain

Architect · Studio · Soft · Pebble · Capsule · Prism glass · Aurora glass ·
Floating · Wireframe · Blueprint · Noir · Color block · Neon edge · Recessed · Ribbon

![All 25 appearance presets rendered by Quickshell](docs/screenshots/appearance-presets.png)

- **Architect / Blueprint:** technical labels, fine grids, precision edges.
- **Studio / Recessed:** layered inner frames and square inset controls.
- **Soft / Pebble / Capsule:** accent rail, tonal orb or centered title chip.
- **Prism / Aurora:** diagonal glass sheen or a tinted luminous horizon.
- **Floating / Wireframe:** open surfaces, lighter text and outlined controls.
- **Noir:** a quiet inset-tone surface and understated eyebrow label.
- **Color block / Ribbon:** bold header band or a strong vertical accent.
- **Neon edge:** a double accent frame without installing compositor glow rules.

![Light theme appearance rendering](docs/screenshots/appearance-presets-light.png)

Glass and Floating make the background translucent, not the text. Internal task
rows, note actions, media artwork panels, calendar highlights and inset tiles now
follow the same appearance. These are QML surfaces, **not** compositor blur.
Per-card corners, opacity and colors remain editable afterward. Existing preset
IDs are preserved; saved preset selections adopt the refreshed visuals.

Choosing a preset resets that card's custom surface overrides so the preset
actually shows. It keeps notes/tasks, fonts, size, position, locks and the
selected layout. Old projects retain their global/custom appearance until you
choose a preset. Appearance changes support undo/redo.

### Layout variants are separate

The earlier layout variants remain available under **Properties → Layout
variant** and can be combined with any of the 25 appearance presets:

| Folder | Styles |
|---|---|
| Clock | Digital, Analog, Split |
| Calendar | Classic, Day tiles, Minimal |
| Notes | Notebook, Ruled paper, Sticky note |
| To-dos | Checklist, Compact, Progress board |
| System resources | Stat tiles, Meters, Terminal |
| Media | Artwork, Compact player, Cover strip |
| Lyrics | Verse, Quotation, Spotlight |
| Weather | Weather, Weather badge, Temperature banner |
| Battery | Charge, Charge ring, Battery cells |
| Storage | Disk usage, Usage ring, Storage blocks |
| Focus | Focus, Focus ring, Minimal timer |
| User & greeting | Profile, Greeting, Compact |
| Audio visualizer | Wave, Mirror wave, Dot wave (always transparent) |

![Alternative desktop styles rendered by Quickshell](docs/screenshots/rendered-styles-1.png)

![More desktop styles rendered by Quickshell](docs/screenshots/rendered-styles-2.png)

For contributors, each widget has its own layout source folder under
`src/qsgen/templates/desktop/<widget>/`, with one template entry per style.
Layout variants use `schemas/desktop-styles.json`; appearance presets use
`schemas/desktop-appearances.json` and the shared card frame, without duplicating
325 QML files. Generated exports remain flat, editable QML modules.

### Placement and task fixes in 0.7.1

- **Desktop → Output** selects the monitor used by both cards and bar, and
  matches the editor to its logical resolution. **Use editor's screen** chooses
  the monitor containing the editor. This avoids silently placing cards on a
  different, smaller or rotated output.
- Portrait logical resolutions are supported. A mismatch warning explains when
  the selected reference size can cause clamping. Changing outputs invalidates
  old runtime placement overrides.
- To-dos have an explicit **Add** button alongside Enter, and their entry row
  fits its controls. **Save tasks** keeps preview tasks through automatic editor
  restarts; **Stop** discards temporary data. Unsaved task edits can still be lost
  on restart.

![QSGen visual editor](docs/screenshots/layout.png)

## Features

- **Visual bar editor** — drag widgets between left, center and right zones;
  choose a top or bottom bar and flat, floating, islands or pills styling.
- **13 desktop cards** — freely place, resize and lock cards, with grid snapping
  and exact geometry controls.
- **46 themes** — searchable presets with light/dark and bar-shape filters,
  custom colors, and pywal/matugen JSON palette imports.
- **Typography controls** — global font and default text size, plus independent
  widget fonts, sizes, weights, italic style and letter spacing.
- **Individual styling** — text colors, icon visibility, bar-symbol sizes and
  prefixes; per-card backgrounds, borders, corners and opacity.
- **Anchored popovers** — built-in apps, calendar, notes, tasks and session
  controls open beside their bar buttons instead of as normal tiled windows.
- **Real preview** — run generated QML in a temporary configuration, with an
  explicit Stop button.
- **Editable output** — modular QML, project JSON, and optional `qmllint`
  diagnostics.
- **Project workflow** — Save/Open, Save As, undo/redo, and backed-up atomic
  Apply/export.

### Desktop widgets

![Actual generated Quickshell cards](docs/screenshots/rendered-cards.png)

Clock, calendar, notes, tasks, CPU/RAM/network statistics, media, lyrics,
weather, battery, storage, focus timer, user/greeting and audio visualization.

The image above is actual Quickshell rendering with sample notes/tasks.
The editor canvas is a layout illustration, **not** a live QML renderer.

### Themes

![Theme gallery](docs/screenshots/themes.png)

Original themes: Obsidian · Glacier · Rosewood · Ultraviolet · Porcelain · Terracotta ·
Mocha · Nord Night · Gruvbox · Dracula · Everforest · OLED · Sakura · Latte

The 0.12 additions and 0.13 wallpaper palettes are listed above.

Desktop surfaces offer **Soft**, **Glass** and **Outline** styles.
Glass means translucency; QSGen does not configure compositor blur.

## Installation

### AppImage — Linux x86_64

Download the AppImage and matching SHA-256 file from this repository's
**Releases** page, then run:

```sh
sha256sum --check QSGen-0.35.0-x86_64.AppImage.sha256
chmod +x QSGen-0.35.0-x86_64.AppImage
./QSGen-0.35.0-x86_64.AppImage
```

If FUSE is unavailable:

```sh
./QSGen-0.35.0-x86_64.AppImage --appimage-extract-and-run
```

The editor bundles Python and Qt, but **Quickshell is installed separately**.
Compatibility depends on the build environment: the locally prepared Arch
AppImage has not been verified on older distributions. The included CI workflow
targets Ubuntu 22.04 and includes clean-container checks; consult the release
notes for the specific artifact's validation.

### Run from source

Requires Linux, Python **3.11+**, and a supported PySide6 wheel.
The locally prepared AppImage bundles Python 3.13 and PySide6 6.12.1,
independently of the system Python.
From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
qsgen
```

Quickshell and a Wayland session with layer-shell support are needed for live
preview and running the generated configuration, **not** for editing or export.
Hyprland and Niri have compositor-specific workspace support; generic Wayland
does not provide portable workspace switching.

Arch and Nix packaging are included in
[`packaging/arch/PKGBUILD`](packaging/arch/PKGBUILD) and [`flake.nix`](flake.nix).
See the [detailed guide](docs/GUIDE.md) for setup and runtime dependencies.

## Getting started

1. **Build your bar.** Drag widgets from the library into a zone, or load a
   starter layout.
2. **Choose a theme.** Open Themes to select a preset or edit the Palette.
3. **Customize widgets.** Select one and use Properties for fonts, text size,
   colors, icons and widget-specific settings.
4. **Add desktop cards.** Open Desktop, choose the intended Output (or **Use
   editor's screen**) to match its logical resolution, then expand a widget folder
   and drag in a style or use **Add starter desktop**. Coordinates are local to that output, not the combined
   multi-monitor desktop.
5. **Preview.** Use Live preview to inspect actual rendering and system data.
6. **Save your project.** Export QML to a chosen folder, or Apply to your named
   Quickshell configuration.

### Fonts and widget appearance

| What to change | Where |
|---|---|
| Global font and default text size | Palette → Global typography |
| Individual font, size, weight, italic and spacing | Select widget → Properties → Appearance |
| Text color, prefix and icon visibility | Select widget → Properties → Appearance |
| Card background, border, corners and opacity | Desktop → select card → This card's surface |
| Square/rounded/transparent appearance presets | Desktop folder, or Properties → Appearance style |
| Analog/split clocks and other layouts | Properties → Layout variant |
| Shared desktop surface style | Desktop toolbar; General for shared corners/opacity |
| Motion, density, padding and resize hit area | General → Motion and interaction |

Choose **Global** to inherit typography; surface controls use **Inherit** for the
selected appearance preset (or shared settings on Global / custom cards). Existing projects
keep their explicit text sizes; **Use global size for all bar widgets** opts
them into the global default. Install selected fonts separately and increase
bar/card dimensions when using large text.

**Reset widget appearance** keeps notes, tasks, card placement and widget-specific
settings. Bar and desktop versions of a widget have independent settings.

### Keyboard shortcuts

Change these defaults in **Settings → Shortcuts**. They work in the QSGen editor.

| Shortcut | Action |
|---|---|
| `Ctrl+O` | Open project |
| `Ctrl+,` | Project Settings (Quickshell on Wayland) |
| `Ctrl+S` | Save project |
| `Ctrl+Shift+S` | Save project as |
| `Ctrl+Shift+E` | Export project |
| `Ctrl+Z` | Undo project edit |
| `Ctrl+Shift+Z` / `Ctrl+Y` | Redo project edit |
| `F5` | Start or stop Live preview |
| `Ctrl+1` / `Ctrl+2` / `Ctrl+3` | Bar / Desktop / Themes |
| `Ctrl+F` | Focus search |
| `Ctrl+Shift+M` | Open Pulse Studio |
| `Ctrl+Shift+D` | Toggle dark mode |
| `F12` | Toggle diagnostics |

On the desktop canvas, arrow keys nudge selected cards and Delete disables them.
Undo/redo does not revert filesystem Apply/export operations.

## Preview, Apply and Export

| Action | Behavior |
|---|---|
| **Preview** | Launches an owned Quickshell process using a private temporary configuration. Notes, tasks and positions are isolated from persistent data. |
| **Apply** | Writes to `$XDG_CONFIG_HOME/quickshell/<name>/` (normally `~/.config/quickshell/<name>/`), with atomic replacement and a timestamped backup of an existing destination. |
| **Export** | Writes editable QML and project JSON to a chosen folder, with confirmation and backup when replacing an existing folder. |

Apply **does not launch/restart your shell or install autostart**. Set up your
compositor's startup separately. An already-running Quickshell instance may
notice file changes through its own hot reload.

Preview is a real shell connected to desktop services: clicking controls can
change volume/brightness or launch applications. Session power actions are
disabled in preview; a second tray host can compete with your current shell.

Notes and tasks require explicit Save and are stored separately from exported
configuration. Explicitly saved preview notes/tasks survive automatic restarts
within that preview session; Stop discards them. Unsaved edits are not preserved.
Weather sends your explicitly entered location to wttr.in; online lyrics lookup
is automatic for new desktop lyrics cards; Local LRC and Off prevent online
lyrics lookup. See the [guide](docs/GUIDE.md) for storage paths and privacy details.

**After updating QSGen, restart preview or regenerate your exported configuration
to receive QML changes.** Updating the editor does not silently rewrite it.

## Development

```sh
python -m pip install -e '.[dev]'
ruff check .
QT_QPA_PLATFORM=offscreen pytest -q
QT_QPA_PLATFORM=offscreen qsgen --smoke-test
```

Tests cover validation, generation, persistence, filesystem safety and editor
interactions. Quickshell runtime tests run when it is installed; pointer tests
also require Qt's QML QtTest module. Offscreen checks do not replace native
Hyprland/Niri testing.

```text
src/qsgen/       Application, editor, schemas and QML templates
tests/          Unit, editor and Quickshell runtime tests
packaging/      AppImage and Arch packaging
scripts/        Screenshot capture utilities
docs/           Detailed guide and screenshots
.github/        CI workflow
flake.nix       Nix packaging
```

Desktop style tests render every alternative at default and minimum card sizes,
exercise folder search/keyboard/drag-and-drop, verify style-independent saved
notes/tasks, click all three clock styles to open their anchored calendar, and
exercise typing/Add/complete/remove/Save across all three task styles. Wheel and
AppImage checks verify that the nested template folders are included.
Appearance tests render all 25 presets for every widget in dark/default and
light/minimum-size configurations (650 combinations). They check actual QML
radius, background alpha, border width, propagation into the inner widget and
distinct rendered images. Minimum-size media controls and dynamic inner-skin
updates have targeted regression checks. Recreate the contact sheets with
`python scripts/capture-appearances.py`, `--light`, `--new-only`, or `--widget battery`.
Cutout transparency is checked at the pixel level. Pointer tests exercise
locking, dragging and resizing the relocated headers, plus task typing/Add/Save
inside minimum-size Spine, Editorial and Chamfer cards.
Editor lifecycle tests check that closing a window releases its native widget
tree instead of leaving it for interpreter shutdown.

Theme tests render the actual bar plus three minimum-size desktop styles for
**all 46 themes**. New palettes also have numerical contrast and data-preservation
checks; these are not a certification of every transparent/custom combination.
Recreate the theme contact sheets using the runtime-test captures:

```sh
pytest -q tests/test_quickshell_runtime.py -k theme_renders_real_symbols \
  --basetemp=/tmp/opencode/qsgen-theme-renders
python scripts/capture-themes.py --renders /tmp/opencode/qsgen-theme-renders --new-only
```

Build an AppImage from an activated development environment:

```sh
bash packaging/appimage/build.sh
```

See [the guide](docs/GUIDE.md) for architecture, extending widgets, clean-system
packaging checks and compositor verification.

## Current limitations

- One bar on one selected output. Up to three copies per widget per surface.
- No simultaneous multi-output layouts, dock builder, autostart editing or QML round-trip import.
- QSGen generates its own configuration; it is not a settings panel for an
  arbitrary existing Quickshell setup.
- Some widgets need host services or optional programs such as PipeWire, UPower,
  NetworkManager, `brightnessctl`, `curl` or an MPRIS player.
- No notification-daemon takeover, lock screen or compositor management.

## Contributing

Bug reports and pull requests are welcome. For bugs, include the QSGen version,
distribution, compositor, Quickshell/Qt versions, reproduction steps and relevant
diagnostics. Remove private notes, tokens and personal paths before sharing files.

## Acknowledgments and license

[DarkShadowShell](https://github.com/shadowww-dev/DarkShadowShell) inspired
earlier independent QSGen designs. Since 0.31.0, the separate **DarkShadow’s
Shell** collection includes the original desktop widget QML, helpers,
translations and interface sounds. See the [upstream file hashes and
revision](src/qsgen/DarkShadowShell/source.json) and
[license](src/qsgen/DarkShadowShell/LICENSE). Generated copies adapt paths,
data storage and preview controls. Version 0.32.0 also includes
[the upstream Settings sources](src/qsgen/ShadowSettings/source.json)
under the same license. QSGen adds branding, a separate project editor
and launch behavior to generated copies.

Licensed under the [MIT License](LICENSE).
