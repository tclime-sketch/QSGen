# Cut Paper validation — QSGen 0.26.0

## Catalog and rendering

- The desktop catalog has 31 appearances for each of 13 roles. In the
  editor, the comparison renderer painted each at 220 × 146 with motion
  off. Thresholding alpha above 30 removes color. All 465 pairs per role
  differed by at least 20 mask pixels.
- For a second comparison, separate Python processes imported 0.25.0 and
  0.26.0 and rendered the same gallery fixtures. Each new mask was compared
  with **all 31** old masks for the same widget. The closest match differed
  by 421 pixels. For matching saved appearance IDs, the minimum difference
  was 1,020 pixels and the median was 6,158. These checks detect reused
  silhouettes; they do not measure aesthetic preference.
- `tests/test_cut_paper.py` checks reading and action rectangles for
  collisions, validates closed morph paths and checks that every spectrum
  uses all 24 input bins within its bounds. It also checks that old bar
  preset names resolve to the new entries.
- Offscreen Quickshell tests exercise steady-state motion after arrival with
  data frozen. They compare two real frames of every non-audio appearance,
  require at least 60 visibly changed pixels for animated shapes, and check
  that content stays upright. Separate audio fixtures drive the visualizer.
  Clock Studio tests cover equal axes, the hand pivot, motion and settings.

## Regression results

**743 distinct cases passed including rechecks.** The four initial partitions
passed 737 of 743. Board-mode task saving failed with both keyboard and
button entry. The popup now reserves the header, summary, progress, entry
and footer before allocating list height. Both cases were rechecked with
the other task modes, including verification of saved JSON.

The other four initial failures involved two automatic lyric timeouts, one
storage capture and a gallery hover check. Repeated contour literals made
QML expensive to load. Emitting each contour once reduced `Theme.qml` for
the lyric-only preview from 4,576,425 to 828,012 bytes. Normal, fallback,
stale response and rate-limited lyric fixtures passed with the original
deadlines. Storage and hover also passed on recheck. An intermediate run
loaded a changed template into an older Python process; affected tests
were run again from a fresh process. Results count distinct test IDs.

The portable Python 3.13 environment passed **129 distinct cases**, including
rechecks. Ruff and shell syntax checks passed.

## Visual evidence

`python scripts/capture-style-gallery.py` creates the [gallery](screenshots/cut-paper-gallery.png),
[native still](screenshots/cut-paper.png) and [motion sample](screenshots/cut-paper.gif)
offscreen with illustrative data. `python scripts/capture-cut-paper.py`
renders the [bar presets](screenshots/cut-paper-bars.png) and
[clocks and spectra](screenshots/cut-paper-dials-and-spectra.png) with
the editor renderer. The latter uses illustrative audio levels. Neither
script applies a desktop configuration.

## Package

The x86-64 AppImage uses Python 3.13.18 and Qt 6.12.1. All 43 compiled
modules and 119 resources matched the frozen source manifest. Extraction
matched the build (457 files and 27 symlinks). The wheel matched all 163
package files and the README. Three version and smoke checks passed with
separate temporary homes, configuration and runtime directories, and an
offscreen Qt platform. The staged ZIP is read back and checked file by file.

Host Quickshell reports a Qt 6.12.0 build with the 6.12.1 runtime. These
tests do not cover every compositor, display scale or graphics driver.
