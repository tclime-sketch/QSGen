# Clock Studio validation — QSGen 0.24.0

**702 distinct cases passed, including rechecks.** The first parallel run
passed 700. One media case ran into a host libgbm load failure and passed
on rerun. The rate-limited lyrics fixture needs ten 350 ms ticks after QML
startup; its outer process timeout was increased from four to six seconds.
The stage-9 recovery check and two-second minimum retry interval remain
unchanged. All four lyrics modes passed on recheck. The application source
and packaged binary were unchanged throughout.

## Geometry and behavior

`tests/test_clock_studio.py` checks the four existing radial appearances in
the editor and in actual generated Quickshell components. It compares the
center crop of square, portrait and landscape cards, checks equal radii at
every petal tip, and maps the native hand pivot back into the parent at sizes
including an odd 319 × 319 square. The odd-sized case caught a one-pixel
rounding error caused by nested Qt center anchors during development.

Native captures hold the clock at 06:30:30 to test hand clearance at the
bottom readout. Two post-arrival images must retain identical central pixels
while the active silhouettes change. Still mode must remain pixel-identical.
Clockwise, counterclockwise and unfurl are checked independently.

A separate end-to-end check used an exported 521 × 231 Bloom, the Iris ink
palette, Hybrid mode and `h:mm AP`. Across 99 samples spanning a complete
rotation, the petal rim averaged 15° per second (one turn per 24 seconds),
wrapped exactly once, and the live second hand continued advancing. The
12-hour suffix and local date were present.

Further checks cover contrast of the eight palettes, all curated looks,
backward-compatible project defaults, customized clock serialization, isolated
bar/desktop formats, dialog cancel, undo/redo, and preservation of locked
geometry. The four clock appearances are identified by their existing IDs:
`extra-rounded`, `frosted`, `editorial`, `cut-corner`. Global Analog resolves
to Bloom through the existing mapping.

## Evidence

Run `python scripts/capture-clock-studio.py` in the project environment to
record the actual Clock Studio editor and generated components. The native
collection uses a fixed demonstration time so motion can be inspected without
changing data. It writes a still and 160 frames encoded as an eight-second GIF.
The editor screenshot uses local time. No installed shell or Apply is involved.

The native checks use Qt's software renderer and isolated offscreen windows.
They do not certify every GPU or compositor. Host Quickshell reports a Qt
6.12.0 build with the 6.12.1 runtime. The portable editor uses Python 3.13.18
and Qt 6.12.1. The release notes record final suite and packaging results.

The portable run passed 57 focused tests. The final AppImage passed three
isolated launches, and its 40 compiled modules and 119 resources matched the
source. Extraction matched all 457 regular files and 27 symlinks. The wheel
matched all 160 application files, the README and the bundled OFL notice.
