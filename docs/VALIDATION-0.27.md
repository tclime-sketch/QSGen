# Tidelines validation — QSGen 0.27.0

## Bar animation

The editor and generated bar previously tied continuous motion to the
desktop shape switch. Some presets animated the radius of a transparent
control, with no visible effect. The bar now draws two tonal fills inside
fixed corners. It has its own motion gate.

`tests/test_bar_idle_motion.py` checks the editor at two points in the
cycle for all 20 presets. The Notes image must change while hit regions
stay identical. Turning off either bar switch, selecting global Motion Off
or setting spring strength to zero makes both images identical. An additional
offscreen check of a visible `BarCanvas` with Bookends verified that the
timer resumes after re-enabling motion and stops when the canvas hides.

The native test captures the **Notes control alone** at 700 and 1,200 ms,
before opening the popover. Desktop shape motion is disabled. The corner
radius, scale and rotation must stay fixed. The following pixel counts
come from an isolated Quickshell run, counting a pixel once if any RGBA
channel changes by more than 10. Frame timing can vary slightly.

| Bar | Changed pixels | Total pixels |
|---|---:|---:|
| Default | 770 | 3,476 |
| Stair rail | 807 | 3,652 |
| Lagoon | 901 | 3,984 |
| Sea foam | 822 | 3,984 |
| Bookends | 774 | 3,320 |

The same test opens the popover, verifies that its control holds the
current phase and confirms motion resumes after closing it. Separate
tests exercise pointer activation, popup placement, overflow, centering,
hidden bars and reduced motion.

## Desktop designs

- 51 styles for each of 13 roles. The editor comparison thresholds alpha
  above 30 at 220 × 146 with motion off. For each role all 1,275 pairs
  must differ by at least 20 mask pixels. Tests separately check actual
  reading and control rectangles for collisions.
- Native steady-state tests freeze values and compare two captures of
  every non-audio appearance after arrival. Moving surfaces must change
  at least 60 pixels. Contents stay upright. The dial tests check the
  petal radius and compare the same dial inside wide, tall and square cards.
- Spectrum tests exercise all 24 input bins and check transparent outside
  edges, the absence of a frame, and the empty pointer region. Captures
  include custom surface overrides and both minimum and normal sizes.
- The new gallery filter keeps the pinned design while switching
  collections. Cancel leaves the project untouched. Pointer and keyboard
  fixtures test editing, completing, removing and saving real content.

## Regression results

**827 distinct tests passed, including rechecks.** The first six partitions
passed 820 cases. A minimum-size lyrics capture missed its deadline under
parallel load and passed in isolation with the original deadline. Six
visualizer cases detected excessive coverage from neighboring halos on
Quay and Apron. Shortening the uprights and tassels reduced minimum-size
coverage to 40.11% and 43.92% respectively with the same audio sample,
including the glow. All six cases passed with the original threshold.

During the portable run a Notes capture missed its deadline. A separate
one-window reproduction exposed a QML binding loop on initial text. Reading
the initial text before observing its dirty flag avoids re-entering the
values binding. The note layout tests now check for that warning directly.
Concurrent capture runs during packaging also missed the minimum Dark
Notes deadline. All four Notes layouts (Light/Dark at both sizes) passed
in isolation at the original deadline on both runtimes. **168 distinct
cases passed on portable Python 3.13**, including rechecks.

## Packaging

Ruff and packaging shell syntax checks passed. The wheel matched all
163 package files and the README. The x86-64 AppImage uses Python 3.13.18
and Qt 6.12.1. Its 43 compiled modules and 119 resources matched the
source manifest. Extraction matched 457 files and 27 symbolic links in
the build. Three isolated version and smoke runs passed using separate
temporary home, runtime, configuration and data directories.

Quickshell on the host reports a Qt 6.12.0 build with a 6.12.1 runtime.
Offscreen Qt tests do not cover every compositor or graphics driver.

## Reproduce the illustrations

Run `python scripts/capture-style-gallery.py` in the project environment
with Quickshell and FFmpeg for the [gallery](screenshots/tidelines-gallery.png)
and [native sample](screenshots/tidelines.gif). Run
`python scripts/capture-cut-paper.py` for the
[four bar fills](screenshots/tidelines-bars.gif), [all presets](screenshots/tidelines-bars.png)
and [dials and spectra](screenshots/tidelines-dials-and-spectra.png).
The bar comparison uses fixed sample values and disables desktop animation.
The spectrum examples use illustrative levels. Neither script applies a
desktop configuration.
