# Caelestia integration validation (development)

The initial artifact and regression totals below are a historical baseline.
Follow-up preview/synchronization fixes are recorded at the end of this file;
use the follow-up artifact rather than the initial development AppImage.

This is a local development integration on top of QSGen 0.34.1. No new release
number has been selected, no release was published, and the installed shell was
not restarted.

## Source and build

- All **491** Caelestia v2.5.0 source files match the pinned provenance manifest.
- Original QSGen MIT `LICENSE`, DarkShadowShell desktop source and its original
  Settings source retain their notices/provenance.
- The wheel includes all 491 upstream files, including hidden files and native
  build sources, with matching SHA256s.
- Private native build: Caelestia v2.5.0, Quickshell
  `2d3b3e9c70ef380dff751b61d334dc88df016c29`, M3Shapes
  `32ad9ce328bb77ed349b40a3be10ee9ea610b8ab`, CLI
  `6b84ee5090ec50f36aa1a53990d57ab0013925a0`, Qt 6.11.2.
- Qt archives were verified against Arch signing keys; remaining bootstrap
  packages and upstream source archives have recorded SHA256s.
- The independent runtime bundle has **5,799** checksum-manifested files.
  Native settings/image/lyrics path adapters are separate from pristine source.

## Regression coverage

The final collection contains **942 distinct test cases**, covered by passing
test batches rather than one monolithic invocation:

| Area | Distinct cases |
| --- | ---: |
| Editor, themes, model/generator, Apply, settings, typography, upgrades | 284 |
| Desktop, faces/styles, copies/playback, DarkShadowShell, lyrics | 198 |
| Bar, idle motion, cut paper, Material, Pulse, wave editors/overlays | 155 |
| Real Quickshell runtime, live widgets, task input | 117 |
| Clock studio, expressive designs, intrinsic motion, Nocturne, visuals | 161 |
| New Caelestia model/runtime/nested tests | 27 |
| **Total** | **942** |

An old Nocturne assertion assumed every Settings export was text and contained
no service modules. It now applies specifically to the original QSGen chrome;
the separately hosted real Nexus services have dedicated isolation tests.
The corrected Nocturne tests pass. One earlier full-suite process hit its time
limit; coverage above comes from the completed smaller batches, not that run.

Ruff and packaging shell syntax checks pass.

## Native integration checks

- Real `Nexus.Pages`/`NexusState`/controls navigate inside the existing Settings
  host; Taskbar and all five nested Taskbar routes are blocked.
- Actual native debounced settings writes reach project drafts and round-trip
  through project JSON. Conflict detection, Keep/Discard, taskbar validation,
  mode switching and preserved QSGen layout are tested.
- The original Dashboard “Show on hover” switch updates the private draft.
  Its original controls are GPU-rendered and captured in the nested compositor.
  Offscreen/software-only testing is insufficient for upstream shader masks.
- The full original shell loads in one `ShellRoot` with QSGen desktop widgets.
- A Wayland virtual-input test performs Alt+drag, verifies the exact saved
  position and unchanged dimensions, and captures the combined shell.
- Three independently styled note copies render differently and save separate
  content/placement while the full upstream shell is running.
- Both QSGen and original DarkShadow visualizers retain transparent surfaces
  and empty input regions, including when placed over the real drag target.
- Original DarkShadow notes/tasks render and save through their own components
  and project-private storage. The existing editor moves one native clock copy
  without resizing it, moving the other copies, or changing their styles.
- The original notification server receives a notification on the private bus.
- The original StatusNotifier host is registered on that same private bus.
- Tests use only the nested compositor and sandbox D-Bus. Host-input forwarding
  is disabled in the automated child test so real pointer events cannot compete
  with virtual input. Exported defaults are unchanged.
- Apply is backed-up/atomic and is explicitly tested with process launching
  forbidden, including Caelestia mode.
- The normal QSGen `DesktopFrame.qml.j2` remains byte-identical to the 0.34.1
  baseline; the integration did not replace its styling or drag implementation.

## Packaging and limits

The PyInstaller development directory, including its independent native
runtime, passes the GUI/schema/generator smoke test and provenance/resource
verification. This does not claim compatibility with older glibc than the
current Arch build host.

The development AppImage also passes its extraction-mode GUI/schema/generator
smoke test. The first artifact hit the current AppImage runtime's duplicate-block
extraction error on a native library. Rebuilding with filesystem deduplication
disabled fixes extraction without changing bundled files; the optional-runtime
build script now uses that setting.

Tested local artifact:
`build/QSGen-Caelestia-development-tested-x86_64.AppImage`

SHA256:
`fbd481c32c6b7b5e86b3e6211f0470c2a7a467ec51fe1d38af58c098f9b83510`

Extraction of that exact image verifies all 491 upstream source files and all
5,799 private-runtime file checksums against their manifests.
The native full-shell, pointer, desktop copies/masks, and Nexus checks also pass
against the private runtime extracted from that exact AppImage.

The new runtime does not make NetworkManager, BlueZ, PipeWire, logind or hardware
devices available in the sandbox. These are deliberately absent there. Mutating
real Wi-Fi/Bluetooth/audio, power, lock and screenshot/recording actions were not
exercised against the user's live session.

Upstream Updates and Plugins pages remain upstream placeholders. No invented
replacement functionality is counted as implemented. GPLv3 and third-party
license obligations apply to Caelestia-enabled binary distributions.

## Follow-up: editor synchronization, preview startup and Settings navigation

The initial validation missed the real editor/Settings handoff and an AppImage
runtime hidden by the sandbox's `/tmp` tmpfs. The follow-up fixes:

- Selecting Caelestia selects Hyprland and requests isolated preview, instead of
  retaining an incompatible generic-Wayland project.
- Draft mode, editor summary/navigation and taskbar locks synchronize before
  Keep; Discard restores the previous mode and preview session.
- The Shell canvas displays actual private-compositor frames. Neither it nor
  the Desktop illustration draws the inactive QSGen bar in Caelestia mode.
- A private runtime mounted/extracted under `/tmp` remains available through an
  explicit read-only sandbox mount. System Quickshell is no longer required
  when the complete Caelestia runtime is bundled.
- Preview failures return to Settings with the actual stopped state and error.
- Nexus uses grouped, scrollable section navigation and the available page
  height, not an overflowing selector and a nested 580-pixel panel.

Follow-up artifact:
`build/QSGen-Caelestia-preview-fix-x86_64.AppImage`

SHA256:
`9ed555dd176de0abc0ae7874766b255c30088d6da4309c52bee8cdc55e2df746`

Verification:

- 113 editor/desktop/copies/settings/services regression cases passed, followed
  by 55 focused cases including failure-state feedback.
- The actual Settings “Use Caelestia” action reaches the editor, starts preview
  with a private runtime under `/tmp`, and synchronizes a later original Nexus
  configuration edit. Discard restores the original project and stops preview.
- The exact follow-up AppImage starts its bundled native runtime in the isolated
  compositor and renders the actual Caelestia bar/wallpaper. Its extraction-mode
  GUI/schema/generator smoke test passes too.
- Both nested GPU checks pass: the complete shell with desktop copies/input
  masks, and original Nexus controls inside the reorganized Settings host.
- Ruff and packaging shell syntax checks pass.

The earlier broad regression totals are not presented as a fresh full-suite
run of this follow-up. Live-device testing limits remain unchanged.

## Follow-up: desktop editing while Settings is open

The preview-fix build still disabled the desktop canvas during an open Settings
draft. Editor additions changed the saved project but were omitted from the
separate draft passed to preview. The widget-fix build keeps desktop editing
enabled and rebases explicit Settings changes onto editor additions, placement
and styles. Discarding shell settings does not discard independent editor edits.

Selecting Caelestia no longer automatically opens a preview window. The Shell
workspace has an **Add desktop widgets** action. Live preview is an explicit,
isolated compositor window, never an automatically installed shell.
Subsequent widget edits update generated files in the same private directory
and use Quickshell's native reload instead of reopening the compositor.

Artifact:
`build/QSGen-Caelestia-widget-fix-x86_64.AppImage`

SHA256:
`02111477be5c7c8ad7dbde59de9922aceafb5865b97bf523cff268da6bd94be6`

Verification:

- 115 editor/desktop/copies/settings/services cases passed.
- The end-to-end workflow adds independently styled notes and moves a copy with
  Settings still open. Both notes render in the actual native runtime, save
  placement, and leave the compositor process ID unchanged.
- Both packaged/editor preview checks pass, as do the four nested/native
  shell, pointer/mask, Nexus and native-draft checks.
- The rebuilt AppImage passes its extraction-mode GUI/schema/generator smoke
  test. The installed shell is not replaced or restarted.

These are targeted fixes and tests, not a guarantee that every possible
hardware-dependent or upstream bug has been eliminated.

## Follow-up: real scene in the placement workspace (current)

The earlier widget-fix artifact still used QPainter illustrations in Desktop
and opened a nested window for native rendering. The current build replaces
that split presentation with one real offscreen scene in the placement canvas.

Investigation established:

- The generator emits the same Desktop/Widget/Face/Theme/DarkShadow components
  for QSGen and Caelestia. The primary visual mismatch was illustrated editor
  artwork versus native QML, not a separate Caelestia widget implementation.
- Windowed Aquamarine outputs inherit parent configure sizes. These can differ
  from project dimensions and trigger native fit-to-screen/clamping.
- Headless-only Aquamarine cannot obtain its GPU allocator on this host.
  Weston and Sway prototypes also exposed protocol-version mismatches; no
  upstream binary was patched to work around them.
- An unchanged private labwc/wlroots headless EGL parent supplies the allocator.
  Hyprland replaces its initial Wayland output with a fixed-resolution
  `QSGen-Editor` output before Caelestia starts. The sandbox exposes no host
  Wayland socket, display device, input device or system D-Bus.

The Desktop canvas now paints the actual bar, wallpaper and widget pixels from
that scene. It adds only selection/resize outlines; it never redraws fake
widgets on top. Fixed logical dimensions are shared with placement hit-testing.
Opening Caelestia Desktop starts the inline scene without another window.
Widget edits reload the same private shell/compositor process.

Current artifact:
`build/QSGen-Caelestia-inline-desktop-x86_64.AppImage`

SHA256:
`e63ef12e7ecc7901a3618400d2c7efdc5185eb201028ea4889793a4217aec9e0`

Verification:

- 119 editor/desktop/copies/settings/services and scene-regression cases pass.
- The end-to-end editor test displays a 1920×1080 native scene, adds two styled
  notes, performs a real pointer drag on the placement canvas and verifies the
  resulting native placement while retaining the compositor process ID.
- Pixel/coordinate mapping tests prevent illustrated overlays and reject a
  wrongly sized frame instead of stretching it into misleading coordinates.
- Generated widget/Theme/DarkShadow source identity across modes is tested.
- The exact AppImage renders with its own bundled offscreen parent under `/tmp`,
  without a development-runtime override. Its extraction-mode smoke test passes.
- The four existing native shell/input-mask/Nexus checks pass.
- Private offscreen-parent binaries/dependencies have their own checksum
  manifest and license notices, checked during AppImage preparation.
- Independent no-host-display EGL tests pass at 1280×720, 1600×900 and
  2560×1440. The final focused run passes 62 cases; its three opt-in EGL
  cases are exercised in that separate six-case scene run.
- Automatically started inline scenes report their state back to Settings;
  Discard restores the pre-draft preview session, and asynchronous status
  replies preserve acknowledged placement geometry.

The tested placement screenshot is
`docs/screenshots/caelestia-placement.png`. GPU/EGL testing used the current
NVIDIA/Arch host; no cross-distribution or universal-driver claim is made.
The installed shell and original MIT grant remain unchanged.

## Follow-up: inline viewer performance

The fast build replaces per-frame PNG encoding/decoding with lossless PPM
transport, keeps atomic latest-frame replacement, and reduces capture pacing
from 200 ms to 50 ms. The editor checks for new frames every 50 ms rather than
200 ms. Caelestia canvases no longer run the unrelated 30 Hz illustration
animation timer; native widget animations remain unchanged.

Measured on this host at 1920×1080:

| Measurement | Previous | Fast build |
| --- | ---: | ---: |
| Qt frame decode, 25 iterations | 20.65 ms PNG | 2.48 ms PPM |
| Median native capture interval | 315.7 ms | 81.9 ms |
| Native capture throughput | 3.27 fps | 13.19 fps |

These are local measurements, not guaranteed rates on other GPUs. PPM uses
larger temporary frames (about 6 MiB at 1080p) to avoid compression work; only
the current completed frame and the next in-progress frame are retained.
There is no JPEG compression, resolution reduction or widget restyling.

The real editor add/style/drag workflow passes with the new transport.
83 editor/desktop/Settings/scene regression cases and 61 focused cases pass;
the three optional resolution cases are skipped in those non-EGL runs.
Ruff passes.

Artifact: `build/QSGen-Caelestia-fast-x86_64.AppImage`.
The exact packaged build passes its private-renderer preview test without a
development runtime override.
Its extraction-mode application smoke test also passes. SHA256:
`d32b9af82b7d60f669657c33e9e3a945e31025e09b95e35a2666ae45d34a2ff7`.

## Follow-up: persistent shared capture and live placement

The realtime build removes the remaining screenshot-process and image-file
transport. A private persistent Wayland client (`packaging/caelestia-capture.c`)
uses the standard pinned wlr-screencopy protocol and alternating wl_shm buffers.
It publishes a sequence/slot header; Qt reads only a stable completed buffer
and copies it into an owned image. There is no PNG/PPM encoding, per-frame
process startup or per-frame image-file replacement. Capture is capped at 60 Hz.

The local 1920×1080 benchmark measures **59.76 capture FPS** and **0.71 ms median
read/copy time**, versus 13.19 capture FPS for the preceding PPM build.
These are capture measurements on this GPU, not guaranteed displayed FPS on
every machine.

The second bottleneck was placement: the real widget did not move until release,
debounce and QML reload. A preview-only, generation-scoped geometry bridge now
updates actual QSGen/DarkShadow surfaces during drag and resize. Geometry-only
updates skip generation/reload; release commits project placement and Escape
restores the original. Other edits retain normal QML reload behavior. This
bridge is not applied to exported or installed configurations.

Tests cover owned images, completed-slot selection, interrupted/invalid headers,
file replacement, Y inversion, geometry-only no-regeneration, native copy scale,
and the real editor drag workflow. The capture protocol and helper sources plus
the MIT notice are included in the private helper bundle.

Artifact: `build/QSGen-Caelestia-realtime-x86_64.AppImage`.
The exact packaged build passes its native-preview test and extraction-mode
application smoke test. SHA256:
`81b79cb0c4a0ff22ad48e58cd7c2330dcd21e98468507d0ae4e4ae9423cc9cb5`.

## Follow-up: first-class shell workspace

The project shell switcher is now always visible immediately below the main
toolbar, alongside a direct shell-settings action. Caelestia is no longer
discoverable only through a Settings page. Selecting it enters Desktop with
the native scene and updates the Bar destination to Shell. The redundant
Configure bar action is hidden while Caelestia owns the bar.

The switch is a normal undoable project edit. Desktop widgets and the saved
QSGen bar survive switching in either direction. An open Settings draft blocks
switching until kept/discarded; draft and undo changes synchronize the visible
selector. Nexus remains the original settings implementation. Apply and the
installed shell lifecycle are unchanged.

62 Settings/UI cases pass, including shell switching, widget preservation,
draft guards and undo synchronization. The 1440×900 layout was visually checked.
Artifact: `build/QSGen-Caelestia-workspace-x86_64.AppImage`.
The exact packaged native-preview test and extraction-mode smoke test pass.
The direct Caelestia settings action also passes its focused regression.
SHA256: `e36dffff275b3e97662f2598575d3fa9932530d639505ada6ffee2a8de54a5ed`.
