# QSGen — detailed guide

## 0.34.1 — Stationary shapes for live lyrics

All 52 **Live lyrics** designs keep their backgrounds and record artwork
still, including in the editor and Live preview. Bar petals stay still too.
You can keep ambient motion and Pulse Studio enabled for other widgets.
The lyrics widget has no audio band selector; existing projects retain
their saved band. The lyrics animation option still controls the words.

Switch **Media controls** to lyrics to pause decorative motion. Switch back
to the track to resume it. The playback position, controls and draggable
seek rail work in both views. Re-export older projects to update their QML.

## 0.34.0 — Live lyrics and sharper bars

### Set up lyrics

1. Start a song in an MPRIS player. Add **Live lyrics** to the bar or
   desktop. Select **Nocturne karaoke** for a large current line, cover,
   player controls and a seekable wave. **Transcript** shows nearby lines;
   **Karaoke** highlights individual tiles.
2. Choose **Local LRC** and pick an `.lrc` file, or use **Auto (LRCLIB)**.
   The desktop defaults to Auto and the bar to Local LRC. Online modes
   send track metadata to LRCLIB. Auto also searches if a direct lookup
   fails. Readers of the same recording and source can reuse one request.
   Use **Preferred player name** to follow a particular player.
3. Use **Live preview** to see actual song timing. A positive **Lyrics timing
   offset (ms)** advances the words; a negative value delays them. The
   seek rail always shows real song time. Enable playback for this preview
   session before seeking or controlling your player.
4. Scroll a transcript or plain lyrics to read ahead, then choose **Follow
   lyrics** to return. Clicking a timed row seeks on supported players.
   Right-click the desktop lyrics for **Retry lyrics** and playback actions.
5. To switch the bar’s **Media controls** between track information and
   lyrics, set **Tap cover for lyrics** to a source and click the cover or
   title. This reader follows the same player as the controls.

![Timed words, a musical break and plain lyrics in Quickshell](screenshots/live-lyrics.png)

**Colour words as they’re sung** uses enhanced LRC markers such as:

```text
[00:10.00]<00:10.00>Lights <00:11.00>on <00:12.00>the <00:13.00>water<00:16.00>
[00:16.00]
[00:19.00]Under a midnight sky
```

The final marker ends the word. A blank timed line marks a rest. QSGen
estimates word timing for ordinary timestamped lines, pages long lines on
small displays and scrolls untimed lyrics approximately by song position
without inventing word highlights. Turn off **Animate lyric changes** for
discrete word changes, or disable word coloring altogether.

### Compare bar designs

Open **Bar presets…** under the canvas. The thumbnails use your theme,
widget order and overrides. Selecting a preset changes the bar in one
undoable edit. You can also try **Settings → Bar → Bar design → Material
bar preset** and use **Keep changes** or **Discard**.

![Picker with thumbnails, shape names and heights](screenshots/bar-presets.png)

| Preset | Shape | Layout |
| --- | --- | --- |
| Gridline | Square | Thin edge-to-edge strip with dividers |
| Carbon | Square | Three groups with a highlighted clock |
| Keyline | Square | Separate tiles with narrow gaps |
| Miter | Chamfer | Floating strip with cut corners |
| Arrowhead | Pointed | Side groups point toward the center |
| Vector | Slanted | Parallel diagonal tiles |

![A selection of the 26 designs](screenshots/bar-designs.png)

To keep your layout and change only its edges, use **Bar shape** in
**Settings → Bar → Bar design**, or **Material bar corners** in the
editor’s **General** tab. **Capsule**, **Rounded** and **Custom** are
available alongside the four angular shapes. Custom uses your corner radii.

On narrow outputs, automatic titles shorten first. Default Apps, Center
and generic Desktop buttons can switch to icons if space is still tight.
Leave widget width at automatic to allow this. Drag, use the scrollbar
or hold `Shift` while scrolling to reach an overflowing group.

The [After Hours example](../examples/AfterHours.qsgen.json) combines
Arrowhead with Nocturne karaoke. Its visualizer uses CAVA and your audio
output monitor. The editor uses sample data. Open Live preview to see the
actual output, and re-export an older project to use the new renderer.

![After Hours in Quickshell: a pointed bar and Nocturne card following the same sample song above a transparent visualizer](screenshots/after-hours.png)

## 0.33.0 — Settings for your QSGen preview

### Try a change

1. Click **Settings** on the editor rail, or press `Ctrl+,`. With Live
   preview running, **Control center → Dashboard → Settings** returns to the
   same editor. Settings requires Quickshell on Wayland.
2. Select **Bar → Bar layout** or search with `Ctrl+F` for `height`. Move
   the slider or type a value. The editor canvas follows the draft. Click
   **Live preview** in Settings to see it in a temporary Quickshell window.
   The installed desktop’s settings and key bindings are separate.
3. Use **Keep changes** (`Ctrl+Enter`) to return to the editor. Undo the
   project changes together with `Ctrl+Z`. **Discard** or closing Settings
   restores the previous preview. If you also changed the same property in
   the editor, reopen Settings to resolve the conflict.
4. **Save** records the project. **Apply** is a separate, explicit action
   that backs up and atomically replaces a configuration. It never starts
   or restarts your shell.

![QSGen project and preview settings](screenshots/preview-settings.png)

### Bar and desktop

**Bar layout** includes the four widget layouts, position, dimensions, edge
insets, padding and zone spacing. **Bar design** includes 20 presets,
architecture, shape, accent line, color overrides, emphasis and clock style.
In **Bar widgets**, choose an active button or pick a widget from the menu.
Select copy 1, 2 or 3, then enable **Show this copy**. Set its zone and
choose **Earlier** or **Later** to reorder it. Turning a copy off preserves
its content and styling.

![Editing one copy of a bar widget](screenshots/preview-bar-widgets.png)

**Desktop widgets** includes all 13 QSGen widgets and the separate 25
DarkShadow’s Shell widgets. Edit size, position, lock, appearance, content
and widget-specific controls for any copy. Native widgets keep their own
options and aspect ratios. **Desktop** controls surfaces, hover, padding,
grid size, overflow, the shared lyrics source and editor resize handles.

**Appearance → Themes** has palette presets and individual colors. Change
fonts, tone, dynamic color, seed or corners under **Appearance**. **Motion**
and **Pulse Studio** control animation and audio response independently
on the bar and desktop. **QSGen → Project** selects the project name,
compositor, output and reference dimensions.

### Editor preferences and shortcuts

In **Shortcuts**, click the binding next to an action and press the desired
combination. Use Ctrl, Alt or Meta with a key, or a function key. Escape
cancels recording. **Clear** unassigns it. Use the reset arrow or **Restore
all shortcuts** to revert. Resolve any duplicates before keeping changes.
The [default bindings](../README.md#keyboard-shortcuts) apply to the editor.

![Shortcut recording and reset controls](screenshots/preview-shortcuts.png)

**QSGen → Editor & preview** controls snap-to-grid, refresh delay and stars.
These preferences and the 16 bindings are saved under
`$XDG_CONFIG_HOME/qsgen/editor.json` (normally `~/.config/qsgen/editor.json`).
Project Undo and shared project files exclude them. Playback control in
preview is opt-in for this session and can control your real player.

### Settings from an exported dashboard

Open **Control center → Dashboard → Settings**. This starts
`qsgen --settings /path/to/qsgen-project.json` with an independent editor
copy. Save prompts for a destination. To use the AppImage instead of a
`qsgen` command on PATH, set `QSGEN_EXECUTABLE` to its absolute path in
the environment that launches the exported configuration. You can also
open `qsgen-project.json` from the editor. Re-export configurations from
0.32.0 to replace their old live-shell button.

The original [DarkShadowShell Settings interface](../src/qsgen/ShadowSettings/source.json)
provides the navigation, transitions, search and controls. The generated
window loads QSGen pages and exchanges validated drafts with its editor
through a private temporary directory.

## 0.32.0 — Nocturne and QSGen Settings

### Try the new desktop

Open [Nocturne.qsgen.json](../examples/Nocturne.qsgen.json) for all 13
widgets on a 1920 × 1080 canvas. Choose the output and canvas size for your
monitor. On a smaller desktop, try **Desktop → Add starter desktop** or
search for `nocturne` and drag in just the cards you want.

![Editing the Nocturne record player](screenshots/nocturne-editor.png)

Use **Compare styles → Nocturne** to see how a card will look before
changing it. Each copy keeps its own appearance, size, position, lock and
widget settings. Add up to three copies of a widget on each surface.
The canvas uses illustrations. **Live preview** runs the actual QML.

### Music and lyrics

1. Start a player that supports MPRIS. Set **Preferred player** to part
   of its name if several are running. The record player shows elapsed
   time, duration and an animated seek bar. Drag to a new position and
   release. Playback and seeking depend on the player's capabilities.
2. In **Media controls → Widget settings**, use **Album cover** to display
   the player's artwork. This can load a remote image. **Color playback
   progress from cover** samples the decoded artwork. Missing or gray
   artwork falls back to the theme.
3. **Tap cover for lyrics** defaults to **Off**. Choose **Local LRC** and
   a matching timed `.lrc` file, or **Auto (LRCLIB)** to look up a track
   online. LRCLIB receives track metadata. Tap the record to switch between
   track information and karaoke, or use the right-click menu. On the bar,
   click the cover or title. The separate **Live lyrics** widget has its
   own source and playback settings.
4. To operate your real player in preview, enable **Control music in Live
   preview** for this session. The exported Control center’s
   [Media tab](screenshots/nocturne-media-panel.png)
   has a larger player with artwork, a seek bar and transport controls.

![The record player after tapping the cover](screenshots/nocturne-lyrics.png)

The transparent Nocturne equalizer draws rounded bars from CAVA audio
levels. Clicks pass through to the desktop. It shares QSGen’s audio feed
with Pulse Studio, and can fade away in silence. Resize it in the editor.
The [desktop capture](screenshots/nocturne-desktop.png) shows sample player,
weather and device readings with a test audio signal. The example leaves
the weather location and local lyric file empty for you to set.

### Everyday controls

- **Calendar and clock:** navigate months, pick a date and select **Today**
  to return. Numeric Nocturne time and the Stacked and Orbit bar clocks
  roll changing digits with their respective motion controls.
- **Focus:** while stopped, use **−** or **+** for five-minute steps. Skip
  advances without counting a completed work session. By default every
  fourth completed session gets a 15-minute break. Set **Sessions before
  long break** to zero to disable it. On the bar, click to start or pause,
  scroll while paused to adjust, middle-click to skip and right-click to reset.
- **Notes and tasks:** save with **Save** or `Ctrl+S` inside the desktop
  card. Right-click a checklist to undo the last change or clear completed
  tasks. **Save automatically after editing** is optional per copy and
  waits 900 ms after an edit. Saved data lives under
  `$XDG_DATA_HOME/qsgen/<project>` (normally `~/.local/share/qsgen/<project>`).
  Invalid saved data is preserved. Preview uses temporary files.
- **Weather:** set a location to request conditions and forecasts from
  wttr.in via `curl`. Right-click to refresh or switch units. The request
  includes the chosen location. Leaving it blank disables requests.
- **System:** CPU and RAM each show the last 30 samples. Network reads
  both directions, storage shows used and free space, and the battery
  shows a time estimate when UPower supplies one. **Profile picture**
  accepts a local image; make the path available on the target machine.

### Project Settings and live shell settings (0.32.0 only)

> Historical behavior. Version 0.33.0 removes all live shell launchers.
> See [Settings for your QSGen preview](#0330--settings-for-your-qsgen-preview).

Both use Quickshell on Wayland. Choose **Settings** on the editor rail
or press `Ctrl+,`. Use `Ctrl+F` to search. Try `height` to open **Bar
layout**, then the **Components** tab for shape or clock presentation.
The other sections cover Appearance, Desktop, Motion and Pulse Studio.

![Project Settings with QSGen branding](screenshots/qsgen-settings.png)

**Use in editor** (`Ctrl+Enter`) returns just the changed project values.
Undo them together with `Ctrl+Z`. Closing the project Settings window
discards the draft. If you also changed a field in the editor, reopen
Settings to resolve the conflict. **Apply** is a separate, explicit
operation with an atomic replacement and backup. It does not launch or
restart a shell.

**Live shell** on the rail and **Live shell settings** on the Settings
home page open the full DarkShadowShell application with the QSGen logo.
These controls use the installed shell’s helpers and change its live
preferences. Project Undo does not revert those changes. The shortcuts
appear when `~/.local/bin/rice-settings` is installed and executable.
Exports with Control center include `ShellSettings/`; the Dashboard
button opens the same live app. Live preview disables it.

![The full Settings app for an installed DarkShadowShell](screenshots/qsgen-live-settings.png)

The [original Settings files](../src/qsgen/ShadowSettings/source.json)
come from DarkShadowShell 7.23, © 2026 shadowww-dev,
[MIT licensed](../src/qsgen/DarkShadowShell/LICENSE). QSGen adapts copies
at generation time. The project window uses the upstream navigation,
search, transitions and controls with QSGen-specific pages. The live
window runs directly, without the upstream launcher’s process management,
preloading, saved page requests or compositor resize commands.

## 0.31.0 — DarkShadow’s Shell

1. In **Desktop**, open **DarkShadow’s Shell** at the top of the library, or
   search for `darkshadow`. Drag a widget onto the canvas or click **Add
   widget**. [Open the example](../examples/DarkShadowShell.qsgen.json) for
   an 11-widget desktop with room for the music card to expand.
2. Select a copy in the desktop picker. The **Properties** panel exposes
   the original choices: four clock styles and seven font choices, six date
   shapes, eight gauge shapes with five metrics, and six visualizer styles.
   The visualizer has edge, color, bar count, gain, ends and spacing controls.
3. Use the editor to resize, position and lock widgets. The original widgets
   scale proportionally; the transparent, click-through visualizer allows
   free dimensions. **Add copy** creates another independently configurable
   instance, up to three per widget. Each Note and To-do has its own files.
4. Choose **Live preview** to see actual data and animation. The editor shows
   stills captured from Quickshell with sample data. Live preview and export
   use the original `WidgetWindow`, `WPal`, `Look`, widget and animation QML.
   The Material motion switches, Replay motion, Clock Studio and Pulse Studio
   controls apply to QSGen designs only. DarkShadow’s Shell follows its own
   motion rules, including Lite mode and pausing some effects under windows.

![Original widgets captured in Quickshell with sample data](screenshots/darkshadow-widgets.png)

| Group | Separate entries in the folder |
|---|---|
| Time and productivity | Clock, Date, Date & time, Calendar, User, Focus, Note, To-do |
| Music | Music, Music card, Now playing, Player, Play button, Lyrics, Visualizer |
| Weather | Weather, Sky, Forecast, Weather pills |
| System | Battery, Storage, CPU & RAM, CPU · GPU · RAM, Progress, Gauge |

**Music.** The original player selector follows the playing MPRIS app, then
the first available app. Click the cover or lyrics button on Music card to
expand it. Real playback and seeking in preview require **Control music in
Live preview** or the preview permission prompt. The **Shared lyrics**
setting follows the shell's `~/.config/rice/lyrics.json` preference by
default (off when absent). **LRCLIB** sends track metadata to lrclib.net;
**Off** prevents requests. Cached lyrics can still appear. The visualizers
use their own shared `rice-cava` feed. Install `cava` and `pactl` or `wpctl`
for output monitoring. This is separate from the analyser for QSGen designs.

**Appearance and data.** Install Quickshell, Python 3 and Bash. For matching
typography install Google Sans Flex, Material Symbols Rounded and
JetBrainsMono Nerd Font, plus any selected clock font. The original font
fallbacks apply. Existing DarkShadowShell preferences can supply fonts,
language, wallpaper adaptation, frame rate, shadows, progress lines, accent
color and cover-derived colors. Without them, the upstream defaults apply.
The User widget reads `~/.face`. Hardware readings depend on available
sensors. Weather needs `curl` and a place name for wttr.in; an empty field
uses the existing DarkShadowShell location, if set. Displayed data, fonts,
local settings and compositor blur can affect the result.

**Export.** A project with any enabled entry from this folder includes
`DarkShadowShell/Widgets.qml`, the original components, supporting files
and the upstream license. QSGen adapts helper paths, lookup preferences,
preview gates and per-copy storage. Data is under
`$XDG_DATA_HOME/qsgen/<project>/darkshadow/` (default
`~/.local/share/qsgen/<project>/darkshadow/`); preview uses a temporary
directory. Apply explicitly to the QSGen project directory. It makes a backup
when replacing a directory and does not launch or restart a shell.

**Source.** [DarkShadowShell 7.23](https://github.com/shadowww-dev/DarkShadowShell/tree/b202838e85e805d6a591d3638de098ec00fb4d9b)
by shadowww-dev, [MIT](../src/qsgen/DarkShadowShell/LICENSE). The
[manifest](../src/qsgen/DarkShadowShell/source.json) records hashes of the
unmodified upstream files before export adaptations. The original synthesized
[interface sounds](https://github.com/shadowww-dev/DarkShadowShell/blob/b202838e85e805d6a591d3638de098ec00fb4d9b/install/tools/make-sfx.py)
are CC0. The collection covers all 25 entries of `rice-desktop/shell.qml`'s
`allWidgets` list. Shell-wide features such as the dock and lock screen are
separate from that list.

## 0.30.0 — Pulse Studio

![Pulse Studio with live output meters](screenshots/pulse-studio.png)

1. Install **CAVA** (`cava` on your PATH). Play music and open **Pulse Studio**
   in the top toolbar, or press `Ctrl+Shift+M`. **Listen live** starts a local
   audio monitor for the sample layout. Stop listening or close the dialog
   to disconnect it. The regular editor canvas and galleries use sample data.
2. Select **Drift** for long, gentle waves, **Club** for fast equalizer columns,
   or **Afterglow** for expanding halos. Presets enable both surfaces. Uncheck
   **Bar** or **Desktop widgets** to limit the reaction to one. **Idle rhythm**
   also works without CAVA. **Surge** accelerates and coasts; **Double step**
   makes two uneven passes per cycle.
3. Increase **Sensitivity** for a quiet mix or lower it if the meters stay full.
   **Intensity** sets how far the shapes respond. **Release** determines how
   quickly they settle after a peak. Beat detection uses the incoming bass
   before visual smoothing, so longer fades still respond to a fresh kick.
4. **Use settings** commits one undoable change. **Cancel** discards the draft.
   Under **Properties → Pulse Studio · music band**, choose **Auto**, **Bass**,
   **Mids**, **Treble**, **Beat**, **Full mix** or **Off** per copy. Auto spreads
   emphasis across bar items and desktop roles. Beat responds to low-frequency
   attacks rather than estimating a song’s tempo.
5. Try **Live preview** or export again. Use `Ctrl+O` to open the
   [1280 × 720 example](../examples/Pulse.qsgen.json). Its lyrics card uses
   LRCLIB, which sends track metadata online. Choose **Local LRC** or **Off**
   before previewing if you prefer.

**No motion?** Check the live meters first. Stop listening and switch **Audio
input** from Automatic to PipeWire or PulseAudio if necessary. Check that the
default output is the one playing music. The monitor responds to all output
audio and needs no media player metadata. No audio files are saved. The
generated shell starts a single CAVA process only while a visible consumer
needs it. Each visualizer retains its own capture, gain and smoothing settings.

**Motion Off**, zero Material motion and disabled surface animations take
precedence over music effects. **Calm** reduces their intensity. Visualizers
are separate live data displays and remain transparent and click-through.

## 0.29.0 — Sing along

1. Add **Desktop → Live lyrics → Cutaway verse**. Start a song in an MPRIS
   player such as Spotify. Desktop lyrics default to **Auto (LRCLIB)**.
   The bar defaults to **Local LRC**: pick a file or choose Auto to look
   up lyrics online. Auto sends track metadata to LRCLIB.
2. Leave **Colour words as they’re sung** on. Enhanced LRC supplies word
   timestamps. For ordinary synced lines QSGen estimates word positions using
   the line interval and word lengths. Use **Lyrics timing offset (ms)** to
   adjust the alignment. Plain lyrics have no timing and stay uncoloured.
3. Use **Lyric highlight color** for your own shade. Long lines advance in
   phrases on compact cards and the bar. **Karaoke** highlights tiles;
   **Transcript** shows nearby lines. Click a synced row to jump to it.
4. The canvas is an illustration. In **Live preview**, press a playback
   control, choose **Enable controls**, then click the control again. This
   permission lasts until the preview restarts. To keep it across automatic
   preview restarts, select **Control music in Live preview** in Properties.
   If a button is dim, check the selected player supports that action.

## 0.28.0 — Widget copies and music controls

1. Select a widget on the bar or desktop. In **Properties**, click **Add
   copy** once or twice. The new copy starts with your widget settings and a
   different style. To choose the exact design before adding a desktop copy,
   select a style in its folder and click **Add as another copy**.
2. Select each copy in its bar zone or in the **Desktop** selector. Change
   **Item style** on the bar (Inherit, Tonal, Filled, Outline or Plain), or
   **Appearance style** on the desktop. **Use style on copy** changes the
   selected card. Each clock can have its own Clock Studio setup.
3. **Disable widget** hides one copy and keeps its slot. Select it again and
   click **Enable widget** to restore it. Copies keep their numbers when you
   move them. Saved notes, tasks and placement use separate files with `_2`
   and `_3` suffixes. The original widget keeps its existing files.

Media controls, Live lyrics and Control center follow the playing MPRIS
player. To have separate controls for two players, enter a different
**Preferred player name** on each copy. Matching ignores case and accepts
part of the name. If the preferred player disconnects, automatic selection
resumes. Buttons dim when a player does not support an action.

The editor canvas selects widgets. For real playback and seeking, select a
music widget, check **Control music in Live preview**, and start **Live
preview**. This option affects all music widgets in this editor session.
It starts off and is not saved in projects. Exported configurations enable
playback automatically. Right-click a desktop player or lyrics card for the
transport menu. Regenerate older exports to get these changes.

## 0.27.1 — Show album covers in Live lyrics

Select **Live lyrics** and enable **Show album cover** in **Widget settings**.
This is on for new widgets. Saved projects keep their previous setting.

- **Desktop:** search for **album cover**. Try **Album & verse** for a large
  circular cover or **Cutaway verse** for a small sleeve next to the title.
  Text-only layouts keep their reading area.
- **Bar:** enable **Show icon / prefix** and leave **Prefix** empty. The
  cover uses **Symbol size** and the same space as the lyrics icon.
- **Live preview:** start a song in an MPRIS player. The artwork follows
  the same player as the lyrics, including **Preferred player name**. The
  editor canvas and gallery show a sample sleeve without accessing playback.

The music symbol is the fallback during loading and when a cover is missing
or unreadable. No separate cover search is performed. **Local LRC** and
**Off** skip online lyrics lookup, but the player's image URL can be remote.
Disable **Show album cover** to prevent loading it.

## 0.27.0 — Tidelines

**Find the new designs.** In Desktop, open **Compare styles** and select
**Tidelines · New** in the collection menu. Each widget has 20 additions.
**Cut Paper** filters to the previous 31. **All styles** shows both.
Pinning keeps the left design while you change collections. Select
**Use style** to update the project, or **Cancel** to discard the choice.

**See the bar move.** Choose **Boardwalk** in Bar. Look behind the text:
the fill rises from the lower edge. **Stair rail** and **Semaphore** use a
diagonal fold, **Sea foam** and **Breakwater** meet in the middle, and
**Lagoon**, **Lanterns** and **Fanlights** include spinning petals.
Hover to inspect an item. Press it or open its popover to hold its motion.
Closing the popover lets that item continue.

If the bar looks still, check **General**:

1. Select **Lively** or **Calm** for **Widget motion** and set **Expressive
   spring strength** above zero. Off and zero disable decorative motion.
2. Enable **Animate Material bar and popovers**, then **Animate bar fills and
   petals**. Turn only the second off to keep press and popover transitions.
3. **Animate desktop widget shapes** affects the desktop separately.
   **Continuous cycle duration** affects both. At 6000 ms in Lively, a fill
   repeats in six seconds and a petal turns in 24 seconds.
4. Inspect the Bar editor or open a fresh **Live preview**. A previously
   exported shell keeps its own files until you explicitly **Apply**.

**Clock Studio** now has two rows of dials. Try **Bellflower** for six deep
lobes or **Sunburst** for 24 fine rays. The eight dials stay centered and
circular inside tall or wide cards. Select **Still** under **Petal motion**
to stop just the rim.

[Watch the four fill patterns](screenshots/tidelines-bars.gif) ·
[All bar presets](screenshots/tidelines-bars.png) ·
[Clock and spectrum sheet](screenshots/tidelines-dials-and-spectra.png)

## 0.26.0 — Cut Paper

The new artworks replace the old appearances in place. Older sections below
use historical style names. A saved appearance selects its replacement on
open; the project file is only written when you save.

1. In **Desktop → Compare styles**, pin **Cutaway weather** and select
   **Marigold weather**. The first puts the city in a cutout header. The
   second uses two separate shapes for the reading and weather symbol.
   The symbol is illustrative; the temperature comes from the configured
   location. The gallery supplies samples and never requests a location.
2. Try **Parcel storage** for free space first. Its two rows show used
   space, filling the upper row first. **Folio resources** puts CPU on the
   left and RAM on the right. **Inkwell battery** uses a wave whose filled
   portion represents charge. Motion does not change the reported value.
3. Open **Clock Studio** to switch between Marigold, Pinwheel, Water lily
   and Aster. Wide or tall widgets leave space around the circular dial.
   The default turn takes 24 seconds; Half speed takes 48 seconds and
   Quarter speed takes 96 seconds with the default rhythm and duration.
4. **Tandem tasks** places the count beside the list. In narrow fields,
   **+** adds the typed item and **✓** saves the list. The checkbox on a
   task changes its completion state. **Bookmark calendar** has a column
   of months, and **Billboard calendar** shows adjacent months together.
5. In **Bar**, select an architecture. **Folded console**, **Bookends**,
   **Observatory**, **Color blocks**, **Flower market**, **Index cards**,
   **Loose tiles**, **Single fold**, **Paper tape**, **Keyboard**,
   **Envelopes** and **Bonbons** are starting points. Adjust height, gaps,
   group alignment and emphasis separately. Press Escape to close a popover.

[Native motion sample](screenshots/cut-paper.gif) ·
[Gallery](screenshots/cut-paper-gallery.png) ·
[Compare the 12 bars](screenshots/cut-paper-bars.png) ·
[See all dials and spectra](screenshots/cut-paper-dials-and-spectra.png)

## 0.25.0 — compare styles, tune color and motion

1. In **Desktop**, open a widget folder and click **Compare styles** under
   the library. You can also switch widgets at the top of the comparison.
2. Select a thumbnail and **Pin on left** to hold it for comparison.
   The large panes animate together. The thumbnails show single frames.
   Gallery examples use your widget's dimensions and illustrative content;
   they do not read external notes, poll weather or start audio capture.
3. Click **Use style** or double-click a thumbnail. Choosing a preset clears
   per-card surface overrides so its shape is visible, and switches a spectrum
   to **Wave shape → Preset**. Edit those overrides again in Properties.
   **Cancel** leaves the project alone.
4. In **General**, choose **Dynamic color**. Expressive shifts the main hue
   away from the source. Vibrant keeps a saturated primary. Tonal spot stays
   closer to the seed at lower chroma. Monochrome emphasizes differences in
   lightness. Turn off **Build Expressive colors from the selected palette**
   to use the seed field instead. Explicit widget text colors take precedence.
5. **Shape rhythm** changes the timing of morphs and corners. At the default
   6000 ms cycle, petals take four cycles per turn. Calm lengthens cycles.
   **Animate the widgets themselves** controls continuous decorative motion.
   **Motion Off** also disables transitions. Time, progress and live audio
   continue to represent real inputs.

Try **Storage → Split** for free space next to percentage used, **Resources →
Duo** for paired CPU/RAM meters, or **Tasks → Ripple** for a count, completion
cells and a list. Use **Live preview** to check real controls and current data.

## 0.21.0 — new document structures and continuous motion

In Desktop, compare calendar **Split**, **Stadium**, **Orbit**, **Lift**, **Quiet**
and **Window**. These are date/month, horizontal week, radial dates, quarter,
minimal month and year/month-selector presentations—not the same grid in
different corners. Split and other multi-part views share the selected day.
Today restores the actual month/year and selected day. Right-click or use the
Menu key for month navigation even in a minimal composition.

Notes keep **one editable plain-text note**. Summary/word-count areas are derived
from it, not separate documents; choosing a style does not split or rewrite saved
text. Some views are intentionally narrow and scroll. Ruled/sticky legacy choices,
font customization and the existing save path remain.

Tasks have board, column, card, numbered, compact, step and focus structures.
The entry area may be above, below or beside the task list; narrow views fall
back from a side entry rail. Add/Enter, completion, removal and Save still act
on the original tasks, not reordered copies.

Media layouts range from cover/transport splits to compact docks, type posters,
records and bento cells. Sliders follow real playback and only seek when the
player allows it outside isolated preview. Right-click/Menu-key controls retain
previous/play/next in the minimal styles.

Split/Orbit/Duo/Satellite/Connected/Balance status styles now allocate meaningful
space to secondary values. Resources use CPU, RAM and real network throughput;
weather does not invent forecasts, extra sensors or weather conditions.
Hero clock emphasizes offset hour/minute typography; Quiet stays unboxed.

**General → Continuous smooth ambient loops** controls slow surface breathing,
shape interpolation and decorative orbits. It is saved with the project.
**Widget motion → Off** or zero spring strength stops the loops too. Hidden
native widgets stop their loop. Text, controls and editing targets do not drift;
audio spectra remain exclusively audio-driven. Existing hover response remains.

Updating the editor does not update old generated QML. Restart preview, or
regenerate/re-export and explicitly Apply. Apply never starts/restarts a shell.

## 0.20.0 — independently composed lyric widgets

Open **Desktop → Lyrics** and choose a named appearance. **Bare type**, **Subtitle**,
**Conversation**, **Record sleeve**, **Karaoke**, **Transcript**, **Headline**,
**Bento** and **Timecode** make good starting points for comparing structures.
The library describes the reading order and follows the selected light/dark tone.
The common title/artist/control frame is gone.

Named appearances no longer get overridden by the old Quote/Spotlight layout
variant. Global/custom continues to resolve that saved variant.

Native lyric widgets provide a **right-click menu** for Play/pause, Follow lyrics
and Retry lyrics; focus the widget and press the **Menu key** for keyboard access.
These actions remain available even in a minimal composition without a button dock.
Playback and seeking require a capable player and explicit permission in preview.

Transcript and Timecode scroll; click a timed row to seek when allowed.
Facing pages use the context-line setting, and Card stack shows previous/current/
next lines on overlapping sheets. Karaoke follows the player clock.
Motion Off removes its decorative transitions, not live updates.
Unsynced lyrics remain selectable plain text in a scrollable reading view.

Choose the tone that suits your wallpaper for unboxed type. Custom surface/text/
font settings still win; arbitrary user palettes and backgrounds cannot guarantee
contrast. Updating the editor does not update an old running shell: restart
preview, or regenerate/re-export and explicitly Apply.

## 0.19.0 — centered compositions, dark mode and lyric reading layouts

Use the header's **Dark mode** toggle to change the whole editor and generated
theme. The setting is saved in your project and stays synchronized with
**General → Expressive tone**. Apply remains explicit; an already running shell
is not changed just by toggling the editor.

The left navigation rail selects Bar, Desktop or Themes. Primary widget readouts,
captions and actions use defined centerlines. The starter composition is centered;
existing cards are not moved. Shapes use shared smooth outlines in the editor and
actual QML, with distinct pebble/pillow/diamond/leaf/bloom families.

Lyrics no longer use a single document layout. Try **Center stage**, **Karaoke**,
**Type poster**, **Album & verse**, **Transcript**, **Timeline**, **Line stack**,
**Duet**, **Subtitle** or **Quotation**. Transcript/timeline/stack layouts scroll;
click a timed transcript line to seek when the player allows it.
Use Follow lyrics to resume following after manually scrolling.
Unsynced lyrics remain selectable/readable plain text, never interpreted markup.

See [the design contract](MATERIAL-EXPRESSIVE.md) for the two new references and
how their guidance is adapted to desktop use.

## 0.18.0 — one Material-only application and observable motion

The editor, theme gallery, settings and widget previews use the same Material
roles as native widgets, bars and popovers. The catalog was authored anew instead
of recoloring old designs. Legacy Original JSON flags are normalized on load.
All existing appearance IDs, content, geometry, locks and explicit overrides
remain; the obsolete alternate-language selector is no longer offered.

The Desktop toolbar includes **Replay motion**. Choosing an appearance replays
the canvas's staggered spring arrival; the style preview animates too. The canvas
and gallery are explicitly labeled illustrations, not live service data. Their
timers stop when hidden or when Motion is Off.

Native widget arrivals wait for visible windows. Hover lifts/morphs the actual
composition. Analog second hands and the seconds-dot track follow real time;
data/control changes animate where appropriate. Idle notes do not continually
wiggle, consistent with the guidance to limit hero moments.

Roboto Flex is bundled and exported offline with its SIL Open Font License.
Your explicit font overrides still win. Palette linking is the new default, so
choosing a palette affects the whole system. Setting a seed manually unlinks it.

See [the design contract](MATERIAL-EXPRESSIVE.md) for the seven expressive tactics,
Spatial/Effects motion distinction, implementation mapping and font provenance.

## 0.17.0 — Material throughout the shell

**Shell design language → Material 3 Expressive** covers every appearance,
Global/custom and every layout variant, plus the bar, popovers and controls.
No saved ID/content/placement rewrite is required. Original remains an explicit
compatibility language; it is not one of the Material styles.

The **Material 3 Expressive bar** preset chooser changes bar geometry and Material
roles without removing/reordering widgets or clearing explicit color overrides.
Customize surface role, shape, item treatment, emphasis, spacing, width and motion
independently afterward. Custom outer corners respect the older radius setting.

Animated state layers do not run actions or consume clicks. Actual controls
still dispatch each action once. Popover closing is animated; hidden popup
content does not replace unsaved documents. Motion Off snaps decorative
transitions; bar motion can be disabled independently.

The Focus timer supports Start/Pause, reset, work/break state and real elapsed
progress. Its animated track is decoration, not a fabricated countdown.

Restart preview or regenerate/re-export and explicitly Apply to update.

## 0.16.0 — Material-inspired faces

In **General → Desktop cards**, choose **Material 3 Expressive**, an Auto/Light/Dark
tone and a seed color. Palette linking uses your palette accent as the seed.
The widget-level **Use global palette** switch also uses that palette accent.
**Original** restores the previous face materials.

Choose a named **Appearance**, not **Global/custom**, to use the composed faces.
New widgets added with Add start with a named face; existing projects keep their
appearance IDs and content. Explicit font, text-color and surface overrides are
preserved. Clear overrides if you want the new defaults.

Entry, value, gauge, hand, control and selection animations are event-driven.
Use **Motion → Off** for reduced motion; Expressive spring strength 0 disables
the added Expressive effects. Audio motion still follows actual audio input.
Restart the isolated preview after changing the design. Export/Apply is explicit;
Apply does not restart or launch a running shell.

## 0.15.0 — complete face replacement

0.14 changed content grids but retained too much shared shell/card language.
The 25 named choices for every desktop widget now use complete authored layer
compositions: native surfaces no longer draw a common card, title, icon badge,
lock button or content inset. There are 325 compositions across 13 widgets.
The visualizer remains an exception to interactive surfaces: always click-through,
without a container, and now with 25 distinct preset geometries.

### Choosing and comparing designs

Open a Desktop widget folder and choose a widget-specific name: for example,
Flip clock, Stone watch, Time in words, Boarding pass, Concrete tower or
Bauhaus balance. The Appearance selector and folder show the same names.
Existing appearance IDs are retained so saved projects stay compatible.
Global/custom deliberately keeps its legacy layout rather than overwriting it.

Clock/calendar/task/lyric/player designs now use different representation
structures, not just corner radius or a different font. Calendar examples include
a radial month, selected-day poster, week strip and vertical month list. Task
views include actual two-column pending/done lists and tile/bubble layouts.
The cells remain interactive and retain their real backing data.

`docs/screenshots/identities-<widget>.png` contains a contact sheet for every
widget. `face-redesign.png` compares six actual clocks. These are native QML
renders with labeled original sample content, not illustrations of promised UI.
The editor thumbnails are static illustrations of the same authored layers.

### Materials and customization

Different places need different materials: cream paper, ceramic, LCD green,
black terminal, neon, saturated poster and open typography are intentional.
By default named faces use those authored palettes. Enable **Use global palette
instead of this face's materials** in Properties for palette-derived colors.
Explicit text color/font overrides take precedence. Clear a saved font override
if you want the face's default typeface; Qt falls back when a font is absent.
Fonts/artwork are not downloaded or bundled from third-party shells.

Surface background/border/radius/opacity overrides are forwarded to the face's
existing material layers. They do not add a generic backing rectangle to a bare
design, or turn a geometric cutout into a conventional card. Global card padding,
density and hover-outline controls still apply to Global/custom, not to the
authored normalized face layouts.

Layout variants remain independent: analog/split clocks, ruled/sticky notes,
compact/board tasks, calendar tiles, player variants and lyric emphasis modes
are layered onto the chosen composition. The 25 face definitions are the main
structural choice; some variants affect only compatible primitives.

### Editing and runtime behavior

Resize and lock placement in the editor. Named faces have no permanent drag
header or lock badge; **Alt+left-drag** moves an unlocked face at runtime.
Ordinary pointer/keyboard input reaches notes, tasks, calendar cells and controls
without requiring a modifier. Legacy Global/custom retains header dragging.
There are still no preview/applied resize grips.

Notes/tasks retain `desktop-notes`/`desktop-todos` storage keys, explicit saves,
corrupt-data protection and preview isolation. A restyle does not create a new
document. Lyrics retain local/online/off choices, provider rate limits and real
word timing when supplied. Text is escaped before rich-text highlighting.
Artwork still comes only from the player, with lyrics artwork opt-in.

The implementation shares low-level drawing/editor components and data services,
not an outer card/grid. Inert authored composition data is in `faces.py` and
exported inside `Theme.widgetFaces`; no user text is evaluated as QML/JavaScript.
All generated QML remains editable.

After upgrading, **choose a named face, restart preview or regenerate/re-export,
and deliberately Apply**. Updating QSGen never overwrites an applied shell.

## 0.14.0 — beyond the frame

### Off-screen placement and recovery

Enable **General → Desktop cards → Allow widgets beyond monitor edges**.
The Desktop editor zooms out slightly to expose a gutter. Dragging, keyboard
nudging, edge/corner resizing and library drops can cross the monitor boundary.
Properties accepts Left/Top from −8192 through 8192; dimensions remain bounded
by widget minimums and 4096px, not the reference output size. Entirely off-screen
widgets stay in the project/library and are not deleted.

The generated layer-shell surface covers only its intersection with the actual
selected output. Its inner body keeps the full authored size and offset: cropping
does not squeeze the design or force coordinates back inside. Entirely outside
widgets hide their output window. This is screen-local clipping, not placing one
widget across multiple outputs. Output changes retain overflow geometry.

Select an unlocked widget and use **Bring widget onto monitor** to center/recover
it. Turning overflow off explicitly clamps all widgets back into the reference
screen; undo restores the earlier geometry. Old projects default to overflow off.
Placement locks remain respected by movement, resizing and the recovery button;
changing the global bounds policy can reposition even locked cards.

### Different design identities, not just card skins

The 25 existing appearance IDs now carry authored typefaces, content grids,
reading order, data-mark placement, gauge language, wave geometry, note paper,
task rows and calendar treatments. Architect/Blueprint are instrument-like;
Prism is airy; Floating is literary; Brutalist is heavy/blocky; Editorial and
Ledger use publication/journal structures; Pebble and Wireframe can use analog
clock dials. Existing layout variants remain a second independent choice.

Services/data keys remain shared: a new rendering is not a new task store or an
imported third-party shell. `desktop-identities.json` is editable design data.
Fonts use the installed system with Qt fallback; no fonts are downloaded.
Explicit per-widget font choices take precedence, so reset that override if you
want to see a preset's default typeface. Global/custom keeps its legacy layout.
Content, locks and authored placement are not changed by choosing a new identity.

Generate real labeled contact sheets with:

```sh
python scripts/capture-upgrade.py --widgets clock notes lyrics visualizer
```

Those galleries use original sample lyrics and illustrative spectrum levels.

### Audio wave controls

The visualizer stays wave-only and click-through; no appearance can introduce a
card. **Wave geometry → Preset** follows the selected appearance (unless Mirror
wave/Dot wave layout explicitly chooses its geometry). Explicit geometry choices
are Silk, Mirror, Ribbon, Contour, Orbit, Spikes, Dots and Steps.

Attack smoothing controls how quickly the renderer approaches stronger levels;
release smoothing controls their fall. Bass gain affects the first six bins.
Response curve changes amplitude mapping; visual gain and wave height remain
separate. Halo is a soft multi-stroke line, not a compositor blur. Optional
second color creates a gradient; Ribbon supports a low-opacity fill. Silence
hiding removes the zero-energy baseline. No oscillator invents motion.
Motion Off uses current levels directly. These are frequency-spectrum
projections, not PCM oscilloscopes or accurate beat-detection services.

### Lyrics: transcript, seeking and real word timing

The classic/quote view has a scrollable transcript with the current line kept
near the center. Dragging the transcript suspends follow; **Follow** resumes it.
Spotlight/cinema designs emphasize previous/current/next lines. Context count,
inactive opacity, highlight color, metadata, controls and artwork are configurable.
Click a synced transcript line to seek when the player supports it.
Set the timing offset in Properties.

Enhanced LRC `<mm:ss.xx>` timestamps set the exact highlight times.
Ordinary synced LRC uses estimated word timing. Lyric text is
escaped before rich-text highlighting. Unsynced lyrics remain selectable/
scrollable and labeled unsynced. Retry bypasses a cached miss but never bypasses
the provider's Retry-After. Existing LRCLIB privacy, cancellation and offline
choices remain. Optional artwork loads the player's URL, possibly over HTTP;
it defaults off for lyrics.

### Taskbar settings

General adds width (20–100%) and left/center/right alignment; vertical content
inset, pill/hover corner radius, separate spacing per zone (−1 = global),
background and border overrides, top/bottom/off accent edge and thickness,
hover highlights and reserve-space policy. Reserve space off lets ordinary
windows overlap the bar. These controls are independent of widget typography.
Narrow bars still retain draggable/scrollable overflow zones.

### All-in-one control center

New projects include a **Center** taskbar button. Existing projects are unchanged:
add **All-in-one control center** from the library or General's shortcut.
Its Properties includes button label, width, maximum height, opening page and
the optional network/Bluetooth settings programs. It uses the existing anchored
popup system: Escape, close, second button click and opening another popup dismiss
it. Long pages scroll within the output. It does not open a tiled application.

- **Dashboard:** PipeWire output volume/mute and microphone mute; brightnessctl
  brightness; NetworkManager Wi-Fi radio toggle, BlueZ Bluetooth toggle and links
  to settings apps; CPU/RAM/network and battery status. Missing devices/commands
  leave controls unavailable; there is no fake fallback.
- **Media:** player artwork/title/artist, previous/play/next and supported seeking.
- **Agenda:** navigable month calendar and a separate panel task list.
- **Notes:** separate panel scratchpad, explicitly saved.
- **Power:** existing confirmed lock/suspend/reboot/shutdown actions.

Panel task/note storage keys are `controlcenter-todos` and `controlcenter-notes`;
existing desktop/bar stores are never overwritten by navigation. Unsaved edits
remain in memory across page changes and popup closing; save before ending the
shell session. Preview uses isolated temporary storage and disables mutating
device/media/session controls. Status may still be read from available services.
Network/Bluetooth settings links need their optional installed programs.
This is not a notification daemon, account/event sync or compositor manager.

**Restart preview or regenerate/re-export and explicitly Apply** after upgrading.
Apply remains backed up/atomic and never launches or restarts a shell.

## 0.13.1 — transparent waves and editor-only resizing

The visualizer is always **wave-only**, including Global/custom and all 25
appearance presets. Backgrounds, borders, decorations, headers, lock buttons and
status captions are not drawn, even when an older project has surface overrides.
It is a decorative, click-through surface; move, resize and lock its placement
in the Desktop editor. The selected editor wave has dashed bounds only as an
editing aid; these are never exported.

Choose **Wave**, **Mirror wave** or **Dot wave** under Layout variant. Older
`classic`/`mirror`/`dots` IDs are retained, so saved projects stay compatible.
Wave color, line thickness (1–12px) and visual gain remain customizable. Presets
influence line weight/tint rather than adding a box. Irrelevant text/surface
editors are hidden without deleting saved values.

Cava supplies the 24 frequency magnitudes. The independent Canvas renderer
projects them into smooth contours/dots; it is not raw PCM or a phase-accurate
oscilloscope. Interpolation only follows incoming levels; it does not invent
beats or keep oscillating when silent. Motion Off removes interpolation while
retaining live input. Missing cava/input errors belong in process diagnostics,
not a visible label. The editor uses clearly illustrative sample levels.

Online design references reviewed: [GLava](https://github.com/jarcode-foss/glava),
[Panon](https://github.com/rbn42/panon) and
[Cava raw output](https://github.com/karlstav/cava#output). Transparent desktop
overlays inspired the presentation; no implementation/assets were copied.

All desktop widget resizing is now **editor-only**, not just the visualizer.
Live preview/exported/applied QML has no resize handles/functions/cursors.
Saved legacy runtime width/height overrides are ignored in favor of authored
editor dimensions; position/lock restoration remains compatible. Output
hotplug bounds still clamp sizes to the available output.

**Restart Live preview or regenerate/re-export and deliberately Apply.**
The update never changes an applied shell automatically.

## 0.13.0 — interaction, motion and live lyrics

### Mouse resizing

Unlocked cards can be resized from all four edges and corners in the
editor. Hit regions show horizontal/vertical/diagonal
cursors. Left/top drags preserve the opposite edge; minimum dimensions and the
selected output's bounds are enforced. Generated desktop resizing existed only
in 0.13.0 and was removed in 0.13.1. Runtime movement is saved on release and
remains separate from authored editor placement. An explicitly locked card
cannot move or resize.

The right-hand **General** tab now includes:

| Option | Range/meaning |
|---|---|
| Motion | Off, Calm (arrival/hover/data transitions), Lively (also icon breathing) |
| Duration | 80–1000 ms |
| Hover accent | Accent outline on rounded cards under the pointer |
| Header density | Comfortable / Compact |
| Content padding | 12–40 logical pixels |
| Editor resize hit area | 6–20 logical pixels, with a minimum 6px target on the scaled canvas |
| Editor snap grid | 1–128 logical pixels; applies when Snap to grid is enabled |

These settings are serialized in projects; runtime settings become Theme properties.
Older projects inherit compatible defaults. Large padding/compact dimensions can
leave less room for content; enlarge cards as needed. Off disables decorative
animation, not clocks, meters, lyric timing or actual audio samples.

### Lyrics

New desktop lyrics cards use **Auto (LRCLIB)**. Existing explicit source choices
are preserved; bar lyrics still default to Local LRC. Auto selects a currently
playing MPRIS player (or the configured preferred identity), then uses LRCLIB's
public API. Artist/title are required; album and valid duration improve matching.
An exact miss gets one conservative title/artist/duration-filtered search
fallback, not an arbitrary result.

Track/source changes invalidate pending callbacks immediately. Metadata changes
are debounced 500ms, requests time out after 8 seconds, and `Retry-After` on
429/503 is honored. An in-memory cache is bounded to 32 entries: successful
records are retained for up to an hour, misses for five minutes. It is not
exported or written to disk. Offline/error states are shown rather than
fabricating lyrics. Changing track/source can retry an unavailable result.

Synced LRC follows player position, including backwards seeks and the configured
±10-second timing correction. Previous/current/next lines provide context;
line changes fade/slide unless motion or lyric animation is disabled. Plain
lyrics are scrollable and explicitly unsynced. Local LRC supports multiple timestamps and
`[offset:...]`. **Off** clears old data and cancels pending requests.

Auto/Online transmits song artist, title, album and duration to lrclib.net.
No microphone/audio, ListenBrainz history, token or account is sent. Local LRC
and Off prevent online lookup. See the [LRCLIB API docs](https://lrclib.net/docs.txt).

### Independently implemented concepts

User & greeting adds a local display name, time-of-day greeting, date and Linux
uptime. It does not connect to an account or download an avatar.

Audio visualizer uses optional **cava**: 24 bounded levels, Wave/Mirror wave/Dot wave and
visual gain. Exported `cava.conf` uses mono raw ASCII output at 40 fps. The
selected input backend must work with your audio session. An unavailable backend
or missing program is reported in diagnostics; there is no random fallback. Disable capture
in Properties when not needed. Live preview may capture audio levels when you
enable this widget; the editor illustration never does. Closing preview stops
the owned process tree.

Clock/calendar/weather/music/notes/tasks/focus/resources/battery/storage concepts
already existed. The [DarkShadowShell README](https://github.com/shadowww-dev/DarkShadowShell)
was reviewed for the two additions; no implementation or assets were copied.
Its GPU/temperature, dock, notification, lock-screen and compositor-management
features are not implemented or claimed here.

### Wallhaven palettes

Four SFW Wallhaven images were visually reviewed: yqg6r7 (blossom railway),
k81776 (violet cosmic landscape), w5m6yr (blue facets) and gwm2z3 (forest falls).
Each inspired dark/light companions, bringing the gallery to 46 themes.
`schemas/wallpapers.json` records page/source URLs. Palette selection offers
**Open wallpaper on Wallhaven…**, which only opens your browser. The images
are not bundled, downloaded automatically, installed or relicensed.

The theme contrast tests cover the eight additions. A real rendering contact
sheet with clearly labeled sample lyrics/audio is reproducible with
`python scripts/capture-rendered.py --new-features`. Network lyric tests use a
local HTTP fixture, not public music searches or a user's player.

## 0.12.0 — 38 themes

Twenty-four new themes expand the catalog from 14 to 38: 12 new dark and 12 new
light palettes, with three additions per tone for each bar shape (flat, floating,
islands and pills). The full catalog contains 22 dark and 16 light palettes.
The [README](../README.md) lists the new themes and summarizes every release
from the 0.7.0 baseline through 0.12.0.

Themes live in `schemas/themes.json`. A preset sets the shared palette and bar
geometry; it does not replace widgets, erase tasks/notes, reset typography, move
cards or change their layout/appearance selections. A card's explicit colors
still override the theme. Existing theme IDs and their values are preserved.

For the 24 additions, tests require at least 7:1 primary-text contrast and 4.5:1
accent/secondary-text contrast against the opaque base and default card tint.
These numbers do not promise contrast on transparent wallpaper-dependent cards,
all accent-tinted styles, disabled controls or user-selected colors.

Each theme is rendered with a real bar and minimum-size Soft clock, Chamfer notes
and Spine tasks. The captures feed `scripts/capture-themes.py`; it assembles PNGs
without opening or applying a shell itself. Gallery tests cover reaching the
last theme on a small window, searching, filters and undo/redo.

Gallery buttons are reused across edits rather than recreated on every refresh.
Replaced form controls are hidden, disconnected from active lookup names and
deleted through Qt's deferred cleanup, not destroyed inside their own callbacks.
The local 0.12 AppImage is built with an isolated Python 3.13.18 and PySide6
6.12.1 runtime. The host's Python 3.14 exhibited native failures even in `pip`,
outside QSGen, so it is not used for this release artifact. System Python is
not modified. Source installs still support Python 3.11+ with a compatible
PySide6 wheel; use a stable interpreter build if your distribution's runtime
also crashes in unrelated Python tools.

## 0.11.0 — 25 appearances and different compositions

Ten new appearances join the existing 15 in every widget folder: Brutalist,
Terminal, Ticket, Spine, Editorial, Paper stack, Chamfer, Postage, Ledger and
Duotone. That is 25 choices per widget, or 275 widget/appearance combinations.
The original appearance IDs and independent layout variants are preserved.

Spine uses a vertical title rail and gives the body the full card height.
Editorial puts the title under the content. Terminal and Ledger use compact
headers. These rearrange the frame, not your data or chosen widget layout.
Content bounds and clock size adapt to the available space.

Ticket has transparent side cutouts; Postage has scalloped edges; Chamfer uses
clipped corners. Brutalist and Paper stack have offset layers drawn within the
card's existing bounds. Set custom corners to replace these silhouettes with a
normal rounded rectangle; **Inherit** restores the preset silhouette. Custom
background, alpha and borders still apply to the primary surface.

`CardDecoration.qml` draws the silhouettes and decoration. The editor uses the
same shapes in `ui/card_chrome.py`. Tests check all 550 dark/default and
light/minimum-size render combinations with identical titles (so different
labels cannot make identical designs appear distinct). Pixel assertions verify
transparent cutouts. Pointer checks cover the relocated headers and task input.
These checks use offscreen windows, not a native compositor certification.

## 0.10.0 visual systems

The 15 appearance IDs now carry a complete visual treatment: header type,
surface decoration/gradient, primary display weight, inset corner shape and
open/filled control styling. Preset labels are Architect, Studio, Soft, Pebble,
Capsule, Prism glass, Aurora glass, Floating, Wireframe, Blueprint, Noir,
Color block, Neon edge, Recessed and Ribbon.

The IDs from 0.9 are retained, so saved appearance selections remain valid and
adopt the refreshed designs. Font overrides and custom surface overrides still
win over preset defaults. Headers remain draggable; decoration canvases do not
handle mouse/keyboard input. Resize grips are inset to follow deep card corners.

`Theme.skin()` resolves inner-control tokens from the catalog. Generated bodies
expose `cardAppearance`, which the frame binds to its selected preset; this keeps
inner styling synchronized even when appearances change at runtime. The painter
illustration uses matching geometry in `ui/card_chrome.py`. `CardDecoration.qml`
uses Canvas strokes/fills and normal QML gradients, with no blur dependency.

Tests capture 330 widget/preset/theme/size combinations, assert distinct images,
and verify inner-skin updates and minimum-size media controls. Actual compositor
testing is still required for platform-specific focus and layering behavior.

## 0.9.0 appearance presets: 15 per widget

Every Desktop folder now lists 15 surface appearances: Square, Soft square,
Rounded, Extra rounded, Pill corners, Clear glass, Frosted glass, Ghost,
Rounded outline, Square outline, Borderless, Accent panel, Accent outline,
Inset panel and Flat. These are shared shape/opacity/border/tint presets, available
for all 11 widgets (165 choices). Apply them from the folder or the
**Properties → Appearance style** selector.

The original three per-widget layouts remain in **Properties → Layout variant**.
For example, an analog clock can independently be square, rounded or transparent.
The JSON `style` field retains its layout meaning for backward compatibility;
the new `appearance` field stores the surface preset. Missing `appearance`
means global/custom styling, preserving existing projects.

Selecting a preset resets the five custom surface overrides (background color,
border color, corners, opacity and border width), but keeps content, typography,
layout and geometry. You can override its surface values again afterward.
Transparent presets apply alpha to the background, not the text or controls.
There is no compositor blur setup.

Preset data lives in `schemas/desktop-appearances.json`; the shared
`DesktopFrame.qml.j2` applies it to every widget. The editor uses the same catalog.
`scripts/capture-appearances.py` captures all 15 actual QML surfaces over a
sample backdrop.

Closed editor windows now release their native widget trees and stop their
monitor timers promptly. GUI tests share one session-long QApplication and drain
deferred deletion, avoiding unsafe interpreter-shutdown cleanup.

## 0.8.0 layout variants (now separate from appearance presets)

The 33 layout variants from 0.8 remain available under **Layout variant**.
The Desktop folder browser now lists appearance presets instead. Search matches
widget names, categories, appearance names and descriptions. Bar widgets keep
their existing library and appearance.

Choosing a style reuses that widget's desktop card and personal-data keys.
Fonts, surface overrides, notes/tasks, locks and geometry are preserved; an
explicit drag moves an unlocked card to the drop location. Resized cards are
centered using their actual dimensions. Old projects default to the classic
template. UI illustrations are not live service data; Live preview renders QML.

Source templates live in `templates/desktop/<widget>/<style>.qml.j2`, with a
trusted catalog at `schemas/desktop-styles.json`. Shared templates are included
from those entry points. The generator validates style IDs before selecting a
template and emits the chosen style into the usual `Desktop<Name>.qml` module.
Exports do not need an external style library or an arbitrary-QML evaluator.

## 0.7.1 placement and live task updates

Select **Desktop → Output** to choose a named monitor for both the bar and cards.
The selection matches the reference canvas to that monitor's logical size;
**Use editor's screen** selects the output containing the editor. Coordinates are
screen-local, with rotation and scale reflected by the logical size. One output
is used at a time; disconnected selections fall back to the first output.
Changing output or reference size invalidates old runtime placement overrides.

Tasks can be added with Enter or the **Add** button. Click **Save tasks** to retain
them through automatic preview restarts during editing. Saved scratch notes/tasks
stay isolated in temporary storage; **Stop**, opening another project, or changing
the configuration name discards them. Unsaved task edits are not retained.

**Quickshell Config Generator** — visually assemble a desktop bar and draggable desktop cards, preview them with
the real Quickshell engine, and export QML you can keep editing by hand.

For a quick introduction and installation, see the [repository README](../README.md).

## v0.7 — font controls and individual widget styling

- **Palette → Global typography:** pick an installed font, set the default text
  size (8–48px), and see a font sample. **Use global size for all bar widgets**
  switches existing bar widgets to inheritance in one undoable edit.
- **Select a widget → Properties → Appearance:** choose a separate font or
  check **Global**, set its text size (**Global** / 1–96px), weight, italic
  style, letter spacing, text color and icon visibility. Bar widgets also have
  a vector-symbol size, custom prefix, automatic/fixed width and alignment.
  Settings for a desktop card and its matching bar widget remain independent.
- **Desktop → select card → This card's surface:** set that card's background,
  border color/width, corners and opacity independently. **Global** / an empty
  color field restores the shared card styling. Zero gives square corners,
  no border or a transparent background, as appropriate.
- **Reset widget appearance** resets styling, not notes, tasks, widget-specific
  settings, position, card dimensions or locks. All appearance edits support
  project undo/redo and survive Save/Open/export.

Existing projects retain their explicit font sizes. New bar widgets inherit the
global size; desktop cards keep their larger, widget-specific defaults.
Text sizes are logical pixels; the desktop clock may shrink to fit a short card.
Increase bar/card height when choosing large fonts. Utility headings and
secondary captions retain their own sizes for visual hierarchy. The editor
illustration and generated QML both use the typography settings.
Fonts are not bundled or installed: install the chosen family on the computer
running Quickshell; Qt falls back if a family is unavailable.

### Themes, undo/redo and reliability

- **Eight new themes:** Mocha, Nord Night, Gruvbox, Dracula, Everforest, OLED,
  Sakura and Latte. The gallery now has **14 presets**, with text search,
  light/dark filters and bar-shape filters.
- **Project undo/redo:** use the header arrows, Ctrl+Z, Ctrl+Shift+Z or Ctrl+Y.
  Includes themes, widget settings, ordering and desktop placement. History is
  limited to 100 states and resets when opening another project. It does not
  undo Apply/export or edits in a running Quickshell instance.
- **Better saving:** Save reuses the current path; Save As is Ctrl+Shift+S.
  Unsaved projects offer Save / Discard / Cancel, and the window title marks
  unsaved changes. Keyboard Save commits the field you are currently editing.
- **Reliability fixes:** unchanged fields no longer turn presets into Custom;
  bar-zone toggles cannot accidentally change desktop widgets; repeated
  notes/tasks saves correctly distinguish the saved revision from newer edits.
  Resource stats preload their baselines and handle counter resets. Weather
  refreshes when its location changes, ignores stale replies and switches
  units without another network request. The desktop calendar footer fits
  even at the minimum card size.

### Anchored popovers and desktop cards

**Bar utilities no longer open normal, tiled application windows.** Apps,
calendar, notes, tasks and session controls use compact Quickshell `PopupWindow`
surfaces anchored to their actual button. They open below a top bar or above a
bottom bar, slide/flip at screen edges, dismiss on outside click or Escape, and
only one is open at a time. The clock's calendar is anchored to the clock, not a
hidden helper item. External programs (e.g. Bluetooth managers) remain external
applications; QSGen cannot turn their windows into popovers.

![Actual generated desktop cards](screenshots/rendered-cards.png)

Desktop cards have been redesigned with 24px corners, softly tinted surfaces,
icon chips, quieter hover-revealed placement controls, two-tone clock digits,
custom task rows, pill actions, media artwork/playback controls and inset system
tiles. Choose **Soft**, **Glass** or **Outline** in the Desktop toolbar.
Card corners and opacity can be adjusted under **Bar → Desktop cards**.
Glass means translucency; QSGen does **not** install blur rules or modify your
compositor. Existing card positions, locks, notes and tasks are preserved.

The earlier Apps double-toggle fix and full-height bar click targets are
retained, with actual pointer-event regression tests.

After updating QSGen, restart **Live preview**, or regenerate/re-export your
configuration to get the corrected QML. Updating the editor does not silently
rewrite an existing exported or applied configuration. Legacy projects in
External launcher mode still require their configured program; switch
Launcher → Application launcher to **Built-in** to avoid that dependency.

![Desktop widget editor](screenshots/desktop.png)

The **Desktop** tab adds real, freely placed cards: clock, calendar, notes,
to-dos, CPU/RAM/network, media, lyrics, weather, battery, storage and focus timer.
Drag from the library, double-click to auto-place, or use **Add starter desktop**.
Drag cards to move, use any edge/corner to resize in the editor, and edit exact
coordinates in Properties. Grid snapping, arrow-key nudging, Delete-to-disable,
placement locking and reference-screen sizes are included.

The bar now has a **built-in searchable app launcher** (no fuzzel needed), a
clickable clock/calendar, pointer tooltips, direct drag reordering and
Move earlier/later buttons. Overflowing zones have a horizontal scrollbar and
support dragging and **Shift+wheel**, so controls no longer become unreachable.
New projects detect Hyprland/Niri from the session environment; the Bar inspector
still lets you choose explicitly. Generic Wayland is honest about lacking a
portable workspace-switching API.

![QSGen layout editor](screenshots/layout.png)

![QSGen theme gallery](screenshots/themes.png)

This version replaces the earlier UI: graphite surfaces, restrained sage accents,
compact property groups, accessible custom toggles and a font-independent vector
icon set. Themes have a dedicated full-size gallery. The layout illustration is
a **960px composition scaled to fit**, not a desktop screenshot or live renderer.
It uses the same icons and zone-allocation rules as exported QML.

The exported bars are rebuilt too: 32–38px presets, lighter borders, balanced
spacing, real previous/play/next media buttons and space-aware side zones that
no longer clip everything into fixed thirds. Existing projects keep their
settings; choose a new preset to adopt the redesigned palette and geometry.

- One top/bottom bar with left, center and right zones; drag to add/reorder/move.
- Twenty-one toggleable widgets: clock, workspaces, active title, system tray,
  battery, CPU/RAM/network statistics, media controls, launcher, volume,
  brightness, **lyrics, to-dos, notes, calendar, focus timer, weather, storage,
  network, Bluetooth, clipboard and session/power**.
- Searchable widget library with category filters, direct canvas drops, a widget
  icon browser, and Everyday / Deep work / Now playing / Minimal starter layouts.
- Schema-driven property inspector: typography, width, text alignment, icon/prefix,
  time formats and widget-specific properties.
- Fourteen visual theme presets: **Obsidian, Glacier, Rosewood, Ultraviolet,
  Porcelain, Terracotta, Mocha, Nord Night, Gruvbox, Dracula, Everforest, OLED,
  Sakura and Latte**, with search and light/dark/shape filters.
  Four real bar shapes: **flat, floating, islands and pills**. Presets change
  colors, inset, height, corners and borders without replacing your widgets.
  Custom colors/alpha/font/radius, color pickers, pywal and matugen JSON imports.
- Real temporary Quickshell preview with debounced restarts and explicit Stop.
- Separate **Apply**, with atomic directory replacement and timestamped backup.
- Modular QML export with asynchronous `qmllint` diagnostics.
- Save/open `.qsgen.json` projects. Exports also include `qsgen-project.json`.
  Version-one/two projects migrate without adding cards or changing their bar
  geometry. Existing external launcher commands are kept in External mode.

Inspectors are scrollable and diagnostics are collapsible. Theme thumbnails use
the actual preset colors, symbols, geometry and layout allocator—not placeholder
colored rectangles. Renamed themes retain their original stable project IDs.

This is a **general configuration builder**, not a settings panel for an existing
shell. Its center canvas is a layout illustration, **not** a QML renderer.
Click **Preview** to see actual rendering and live system data.

## Run from source

Linux, Python 3.11+, and a supported PySide6 wheel are required.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
qsgen
```

Install **Quickshell 0.2.1+** separately (0.3.2 is used for local engine checks).
It is a host dependency, **not bundled into QSGen**. Real preview requires a
Wayland session with layer-shell support. The editor works without Quickshell.
Qt 6 `qmllint` is optional; install `qt6-declarative` on Arch.

### Other dependencies

| Widget | Runtime |
|---|---|
| Workspaces | Hyprland native IPC; Niri `niri` CLI; generic Wayland label only |
| Active title | Hyprland IPC or compositor foreign-toplevel support |
| Tray | D-Bus StatusNotifier support; avoid multiple tray providers |
| Battery | UPower |
| CPU / RAM / network | Linux `/proc`; network is aggregate receive throughput excluding loopback |
| Media | An MPRIS player on the session D-Bus |
| Volume | PipeWire |
| Brightness | `brightnessctl` and permission to change backlight |
| Launcher | Built-in desktop-entry search by default; optional external program/JSON argv |
| Lyrics | MPRIS player; local `.lrc` file, or explicitly selected LRCLIB lookup |
| Notes / to-dos / calendar / focus | Qt Quick Controls; `mkdir` (coreutils) for explicit note/task saves |
| Weather | `curl`, wttr.in internet access, an explicitly entered location |
| Storage | `df` (coreutils) |
| Wi-Fi / network | NetworkManager `nmcli`; `nm-connection-editor` for the default click action |
| Bluetooth | BlueZ / Quickshell.Bluetooth; `blueman-manager` for the default click action |
| Clipboard | CopyQ by default (`copyq toggle`); configurable program and argv |
| Session / power | `loginctl` / `systemctl`; requires action selection and confirmation |

Missing hardware/services show a fallback; they do not prevent export.

### Productivity and media utilities

- **Clock** is live and opens a calendar on click. Calendar is also available
  as its own bar button or desktop card.
- **Notes** opens an editable scratchpad. Click **Save note** to persist it.
- **To-dos** opens a task list: add with Enter, tick to complete, remove with ×,
  then click **Save tasks**. Task edits are intentionally explicit-save.
- Notes/tasks use `$XDG_DATA_HOME/qsgen/<config-name>/` (fallback
  `~/.local/share/qsgen/<config-name>/`). Re-exporting or applying a bar does
  **not** overwrite this personal data. Starter text/tasks only seed a new list.
  Invalid/unreadable saved data is preserved, and writes are disabled rather
  than silently replacing it. Close without saving discards unsaved utility edits.
- **Focus timer:** click to start/pause, right-click to reset. It alternates work
  and break durations and pauses at each boundary. No notification/DND takeover.
- **Lyrics:** choose a local LRC file for offline synchronized lines, or explicitly
  choose **LRCLIB (online)** to send the playing artist/title/duration to
  `lrclib.net`. Local LRC supports multiple timestamps and `[offset:…]` metadata.
  Plain, unsynchronized lyrics display their first nonempty line. The first
  MPRIS player is used. No online lookup is made in Local LRC or Off mode.
- **Weather:** no IP geolocation. Entering a location enables requests to
  `wttr.in` (initially, then every 20 minutes). Leave the location blank to
  disable requests. Celsius/Fahrenheit are configurable.
- **Session & power:** a click opens a popover, then an action must be selected
  and confirmed. All session actions are disabled in preview.

Bar widgets use anchored, click-open popovers; Desktop widgets are real inline
cards. Neither replaces your compositor's settings application.
Network/Bluetooth buttons open external managers; clipboard does not capture or
store clipboard contents itself. Nothing installs optional programs automatically.

### Desktop placement and personal data

- Choose **Desktop**, set the reference size to match your monitor's **logical**
  resolution, then add cards from the library. Each card supports three
  copies, independently of the corresponding bar widget.
- The editor records geometry in logical pixels. Dragging commits on release
  (not every mouse move); the inspector can also edit left/top/width/height.
  Snap is 16px; arrows nudge 16px with snap or 1px without, and Shift multiplies
  the step by ten. Locked cards ignore moves/resizes.
- Exported cards use individual **bottom-layer** Wayland surfaces with
  `ExclusionMode.Ignore`: normal windows cover them, and they reserve no desktop
  work area. Input focus is on demand, so a note does not steal focus on launch.
  Drag a runtime card's header or bottom-right corner; the header's lock icon
  appears on hover. **Lock** freezes placement; click its persistent lock icon
  to unlock. The editor's lock checkbox is always available.
- Runtime positions/sizes/locks are saved after gestures to
  `$XDG_DATA_HOME/qsgen/<name>/desktop-layout-<widget>.json`. A newly authored
  layout revision overrides older runtime positions. Runtime gestures do not
  rewrite the exported config or update the editor's JSON project.
- Desktop notes and to-dos use **separate** `desktop-notes.json` /
  `desktop-todos.json` files, avoiding competing unsaved edits with bar popups.
  Use the Save buttons for content; personal data survives Apply/export.
- Cards target the selected output (or first available output as a fallback). On smaller screens they are clamped on-screen;
  this can cause overlap, so use the matching reference size and rearrange them.
  Simultaneous layouts on multiple monitors are not yet implemented.

## Preview, Apply and Export are different

### Preview

**Preview** writes only to a private `qsgen-preview-*` temporary directory, then
launches `quickshell -p <temporary-path>`. Changes restart **only that owned preview
process group**, after 600 ms. Stop, normal exit, SIGINT and SIGTERM clean up the
preview and temporary files. No process can guarantee cleanup after SIGKILL or
power loss.

Preview never reads or replaces your real configuration. However, it is a real
bar: it reserves screen space, connects to desktop services, and its controls
can change volume/brightness or launch your configured program if clicked.
Enabling the tray shows a warning because a second tray host may compete with
the running shell.

Notes, tasks and desktop positions in preview read/write **only the preview's temporary directory**.
Stopping preview discards temporary data. Explicitly saved preview notes/tasks
survive automatic restarts within the same preview session; unsaved edits and
runtime placement gestures do not. Real saved notes and tasks are never loaded
into the preview. Utilities otherwise use their real
services, subject to the explicit online opt-ins above.

### Apply

**Apply does not run Quickshell, restart your shell, install autostart, or change
your compositor configuration.**

1. Validate and generate files into a hidden staging folder on the destination
   filesystem.
2. Flush the files and atomically replace
   `~/.config/quickshell/<name>/` using Linux `renameat2(RENAME_EXCHANGE)`.
3. Keep the old folder at `<name>.backup-<UTC timestamp>/`.

`XDG_CONFIG_HOME` is respected. The old directory remains available throughout
replacement; a failed backup rename rolls back the swap. On filesystems without
atomic exchange support, replacement fails safely instead of falling back to
deleting the old config. Symlink destinations are refused. Backups preserve the
entire previous directory, including files QSGen did not generate.

The UI reports **“Applied. Changes will appear after reboot.”** Editing again
changes the button to **Re-apply**. This assumes your compositor/session already
starts that named config; QSGen does **not** register an autostart entry. You must
set up startup separately once.

Advanced users may stop the current shell manually, then run:

```sh
quickshell -c qsgen
```

This is informational only; QSGen never executes it on Apply.

**Hot-reload caveat:** Quickshell controls its own filesystem watching. QSGen
does not signal any existing instance, but cannot promise that an instance
already watching the same path will not notice a directory replacement. The
“after reboot” message describes QSGen's activation policy, not a way to disable
another process's hot reload. Use a distinct config name for strict isolation.

### Export

Choose a destination **folder name** in Export. Existing destinations require
confirmation and receive the same backup/atomic replacement protection.
The output contains:

```text
shell.qml                 # entry point
Bar.qml                   # three zones and widget property values
Theme.qml                 # singleton with a colors object
WidgetBase.qml            # shared typography
WidgetPanel.qml           # button-anchored, keyboard-friendly PopupWindow
WidgetStore.qml           # explicit, atomic personal-data saves
WidgetButton.qml          # theme-aware utility controls
WidgetSymbol.qml          # vector icon renderer; no Nerd Font dependency
WidgetIconButton.qml      # compact, accessible icon controls
Symbols.js                # shared stroke geometry
Desktop.qml               # optional card instances and authored placement
DesktopFrame.qml          # layer surface, dragging/resizing/locking
Desktop<Name>.qml         # inline card body, generated only when enabled
WidgetClock.qml           # one component per enabled widget
Widget… .qml
qmldir                    # singleton + local component registrations
qsgen-project.json        # reopen in QSGen
README.txt
```

QML uses separate imports, normal bindings and readable comments. Strings and
argv values are quoted as data, never evaluated as QML or passed through a
shell. Only enabled widgets and their service imports are emitted.
Generated output is MIT licensed.

After export, Qt 6 `qmllint` runs in the background if available. Its warnings
appear in the diagnostic pane; missing Quickshell import metadata can produce
tooling warnings even for valid runtime QML. Export is not blocked by lint
warnings. Qt 5's similarly named tool is only a fallback; prefer Qt 6.

## Architecture and extending it

**Why Python + PySide6 / Qt Widgets?** Native Linux controls, mature drag/drop,
no browser runtime, and the same Qt family as Quickshell. Qt Widgets keeps the
editor independent from Quickshell's specialized QML imports. Jinja2 renders
source text; a validated Python model separates state from presentation.

```text
src/qsgen/
  model.py                 # project model and typed value validation
  schemas/widgets.json     # id, category, properties, types, defaults, template
  schemas/themes.json      # color and bar-geometry presets
  schemas/desktop.json     # available cards, sizing constraints and templates
  desktop.py               # placement/clamping/reference-screen rules
  themes.py                # preset and starter-layout application
  visuals.py               # shared symbol geometry and space allocation
  generator.py             # pure model → filename/text map
  templates/               # readable QML templates
  services.py              # atomic install and qmllint
  preview.py               # isolated process-group ownership
  ui/                      # library, layout canvas, inspector
tests/
packaging/{appimage,arch}/
.github/workflows/ci.yml
flake.nix
```

Add a widget by adding a schema entry and a QML template. No central dispatch
switch or GUI code change is needed. Example entry:

```json
{
  "id": "clock",
  "label": "Clock",
  "category": "Information",
  "component": "WidgetClock",
  "template": "WidgetClock.qml.j2",
  "sample": "12:34",
  "zone": "center",
  "props": {
    "format": {
      "type": "string",
      "default": "HH:mm",
      "label": "Qt date/time format"
    }
  }
}
```

Supported property types: `string`, `integer` with bounds, `boolean`, `color`,
`enum`, `stringList`, `font`, `multiline`, `file` and `directory`. Shared
properties are declared under `common`. Templates inherit
`WidgetBase`; generated `color`/`width` values map to `textColor`/`preferredWidth`.
There is deliberately no arbitrary-QML property type.

Palette import accepts pywal's `special`/`colors`, a flat
`background`/`foreground`/`accent`/`muted` object, or matugen's `colors.dark`
containing `background`, `on_surface`, `primary`, `outline` (hex strings or
objects with `default`). Other palette formats need conversion to one of these.

## AppImage (x86_64)

The GitHub Actions workflow builds on **Ubuntu 22.04 / Python 3.12** with pinned
PySide6 6.8.3, uploads the AppImage plus SHA-256 checksum, and gates the artifact on
GUI smoke tests inside **fresh Ubuntu 22.04 and 24.04 containers without Qt,
PySide or Python installed**. The clean tests install only display/driver
libraries, fonts and Xvfb, then exercise the actual AppImage's GUI, every widget
inspector, resources and generator using XCB.

Download the `QSGen-x86_64-AppImage` workflow artifact after a successful run:

```sh
chmod +x QSGen-0.7.1-x86_64.AppImage
./QSGen-0.7.1-x86_64.AppImage
# Without FUSE:
./QSGen-0.7.1-x86_64.AppImage --appimage-extract-and-run
```

**Qt deployment:** this uses PyInstaller's official PySide6 deployment hooks as
the equivalent of linuxdeploy + its Qt plugin. They collect the embedded Python
interpreter, matching wheel Qt libraries, XCB and Wayland platform plugins,
image plugins and their ELF dependencies. A build check fails if either platform
backend or the application schemas/templates is absent. `appimagetool` then
packages the AppDir. The unused TIFF importer is omitted to avoid its legacy
`libtiff.so.5` dependency.

Mixing system Qt from linuxdeploy with the PySide wheel's Qt can break private
ABIs; we intentionally use only one matching Qt distribution. The AppImage does
not require system Qt, but does require a compatible glibc (2.35+) and host
graphics/Wayland/X11 libraries. Host tools such as Quickshell and qmllint get a
sanitized environment, so bundled Qt plugins/libraries do not leak into them.
Upstream wheel license notices are included under `usr/share/licenses/qsgen`;
Qt/PySide remain under their respective upstream LGPL/commercial licenses.

Build locally on Ubuntu 22.04 using the packages in the workflow:

```sh
python -m pip install -r packaging/appimage/requirements.txt
python -m pip install --no-deps .
bash packaging/appimage/build.sh
```

`appimagetool` is checksum-pinned. If its upstream continuous asset changes, the
build fails closed: review the release and update the SHA-256 in `build.sh`.
Local builds on newer distributions inherit their glibc baseline and are not
portable substitutes for the CI build.

### Arch / AUR

`packaging/arch/PKGBUILD` is a local recipe and publishing hint, **not an existing
AUR package**. Before publishing, replace the repository placeholder and use a
versioned source URL with a real checksum. Its local-source instructions assume
you have initialized/committed this repository.

### Nix

```sh
nix run .
nix develop
```

`flake.nix` supplies native Python/Qt packaging for x86_64/aarch64 Linux.
Run `nix flake lock` and commit the resulting lockfile when adopting it; Nix is
not required to build the AppImage. Install Quickshell separately for preview.

## Development and test coverage

```sh
ruff check .
QT_QPA_PLATFORM=offscreen pytest -q
QT_QPA_PLATFORM=offscreen qsgen --smoke-test
```

Tests cover model validation, malicious strings, all widget/compositor templates,
palette imports, atomic backup/rollback, symlink rejection, Apply never spawning
a process, preview restart/process-group cleanup, editor reordering/toggling,
and Apply/Re-apply states. Optional Qt 6 `qmllint` tests check generated syntax.
When Quickshell is installed, an offscreen real-engine test loads all widgets;
it substitutes a `FloatingWindow` for `PanelWindow` because offscreen has no
Wayland layer-shell backend. All four bar shapes are exercised, along with
actual utility popovers, note/task saves in normal and preview modes, corrupt
data preservation, LRC parsing/local-file loading, calendar leap years and focus
reset behavior. This is **not** an end-to-end compositor test.

UI tests render at 1080×720, 1440×900 and 1920×1080, exercise the real mouse/
keyboard toggles and theme buttons, and check that default widgets are not
clipped in the canvas. Real-engine tests capture each of the 14 themed bars
offscreen and verify non-overlapping zones at 1280px. The test only substitutes
the native window surface, not the widget rendering or layout calculations.
Additional tests drag and resize cards using actual Qt input events, verify
locking and independent bar/desktop properties, capture all 11 generated card
bodies in Quickshell, check runtime placement persistence/revision overrides
and preview isolation, launch a controlled test desktop entry only on explicit
selection, and verify overflowing bar zones remain scrollable.
When the Qt 6 QtTest QML module is installed, pointer tests click the generated
bar (including top-edge hit areas), verify popup open/close state, and check
external actions execute once without displaying the built-in launcher.
Popup tests additionally verify button anchors, top/bottom direction, compact
rendered dimensions, one-popover-at-a-time behavior, clock/calendar anchoring
and Escape from the focused search field. Card captures exercise all three
surface styles, with the existing persistence/isolation checks.
Regression coverage also checks bounded undo/redo and branching history,
history reset on Open, composed theme filters, unchanged-field handling,
Save/Save As and unsaved-dialog outcomes, Ctrl+S with a focused field,
keyboard undo/redo, repeated/asynchronous note/task saves, resource counter
resets and weather location/unit changes using a local fake provider (no
network requests).
Typography tests inspect actual generated caption fonts, inheritance, weight,
italic style and letter spacing, then render all desktop card bodies with
custom fonts and surfaces. UI tests exercise font pickers, global-size adoption,
appearance reset, independent surface styling and undo/redo. Old projects retain
explicit sizes; invalid appearance values are rejected.

Recreate the editor screenshots with `python scripts/capture-ui.py`. Run
`python scripts/capture-rendered.py` to capture actual generated QML offscreen:
the contact sheet uses sample notes/tasks but real clock/system data. Both
scripts leave the user's config untouched.

Before a release, manually verify on Hyprland and Niri:

- Preview/Stop and debounced changes, without touching an existing config.
- Workspace activation, title updates, tray menus, media actions, volume,
  battery, brightness, and actual bar transparency/clipping.
- Apply backup, unchanged running shell, session autostart after restart.
- The packaged AppImage on a Wayland desktop without system Qt.
- Bottom-layer card stacking, on-demand note input, runtime dragging/resizing/
  locking and position persistence on both compositors.
- Popover placement near screen edges, outside-click dismissal and keyboard
  focus on both compositors. Offscreen tests cannot replace compositor testing.

### Current limits

Single bar and desktop cards on one selected output; three copies per widget per
surface; centered middle zone
and bounded side zones; genuine overflow scrolls instead of overlapping.
No docks, multi-monitor editor or autostart editing. Canvas samples are not
live data. Niri workspaces poll once per second; active title depends on protocol
support. Media requires an MPRIS player. Notification counting is deferred:
claiming the session notification service would interfere with existing daemons.
Fourteen built-in themes; no palette-generating external commands are executed.
Edits to exported QML do not round-trip back into the editor; reopen the JSON
project to change its schema state. Run only one editor against a given target.

## Design reference and desktop coverage

[DarkShadowShell](https://github.com/shadowww-dev/DarkShadowShell) was an early
reference for QSGen's independently implemented widgets. The dedicated
**DarkShadow’s Shell** folder introduced in 0.31.0 uses upstream source and
assets as described above.

The current set covers launching, workspaces, window context, date/time,
productivity, media, hardware status, connectivity and explicit session actions.
A complete desktop can also need notification history, a lock screen, wallpaper
management, screen capture, audio-device switching, accessibility and monitor
configuration. Those are **future integrations**, not placeholder buttons:
they need service ownership, compositor-specific APIs and additional safety work.
QSGen deliberately does not take over a notification daemon, change system
settings or install another shell when you pick a widget or theme.

## License

MIT. Contributions welcome.
