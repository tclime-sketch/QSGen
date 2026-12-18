# Third-party code and combined shell licensing

QSGen's original code remains under the MIT license in `LICENSE`. The original
DarkShadowShell code retains its MIT notices.

## Caelestia shell

`src/qsgen/Caelestia/` is the actual upstream source of
[Caelestia shell v2.5.0](https://github.com/caelestia-dots/shell/releases/tag/v2.5.0),
commit `d999d4878ee4cec134168e60d913714566a8cfa6`.
Its GNU GPL version 3 license is preserved at
`src/qsgen/Caelestia/LICENSE`. It is **not** MIT-licensed.

The original source is kept unchanged. SHA256 and upstream Git blob hashes for
all 491 files are recorded in `src/qsgen/caelestia-source.json`. Integration
adapters must be identified separately from upstream files.

A combined Caelestia-enabled shell must be distributed in compliance with
GPLv3, including corresponding source, build instructions, notices, and the
licenses of its dependencies. The MIT license for QSGen's original code does
not make the combined Caelestia shell MIT-only.

The fonts and other assets retain their respective upstream license files.

## Private offscreen rendering parent

The optional native bundle includes an unchanged labwc 0.20.3 executable
(GPL-2.0-only), wlroots 0.20.2 and their dependencies with their own notices.
They provide a headless Wayland/EGL allocator inside the preview sandbox;
Caelestia still runs on genuine Hyprland, not labwc.
`packaging/bundle-caelestia-offscreen.py` records checksum-pinned package inputs,
source URLs and a file manifest. Its licenses are retained in
`caelestia-runtime/offscreen/licenses/`. Preserve corresponding sources when
redistributing this optional binary helper. QSGen's original MIT grant is
unchanged.
