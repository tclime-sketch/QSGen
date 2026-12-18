"""Private offscreen parent for the real Hyprland/Caelestia scene.

Labwc supplies a headless EGL/Wayland allocator only. It never hosts the shell
directly, connects to the user's display, or changes the live compositor.
"""
import os
import shlex
from pathlib import Path

from .caelestia_runtime import runtime_root


def parent_root():
    runtime = runtime_root()
    candidates = [
        Path(os.environ["QSGEN_CAELESTIA_PARENT"]) if os.environ.get("QSGEN_CAELESTIA_PARENT") else None,
        runtime/"offscreen" if runtime else None,
        Path(__file__).resolve().parents[2]/"build/caelestia-private/offscreen-parent/usr",
    ]
    return next((p for p in candidates if p and (p/"bin/labwc").is_file()), None)


def offscreen_command(directory, project, child, env):
    root = parent_root()
    if root is None:
        raise RuntimeError("The offscreen Caelestia renderer is missing. Build/package the private labwc helper.")
    nodes = sorted(Path("/dev/dri").glob("renderD*"))
    if not nodes:
        raise RuntimeError("Offscreen Caelestia rendering requires a GPU render node.")
    directory = Path(directory)
    config = directory/"offscreen-parent"
    config.mkdir(exist_ok=True)
    (config/"rc.xml").write_text(
        '<labwc_config><core><decoration>server</decoration></core>'
        '<windowRules><windowRule identifier="aquamarine" serverDecoration="no">'
        '<action name="Maximize"/>'
        '</windowRule></windowRules></labwc_config>\n'
    )
    startup = config/"start.sh"
    child_libraries = env.get("LD_LIBRARY_PATH", "")
    # This runs against labwc's private socket. Hyprland replaces its initial
    # Wayland output with a fixed-resolution headless output before QML starts.
    startup.write_text(
        "#!/bin/sh\nset -eu\n"
        +"unset WLR_BACKENDS WLR_RENDERER WLR_RENDER_DRM_DEVICE WLR_HEADLESS_OUTPUTS SWAYSOCK\n"
        +"export LD_LIBRARY_PATH="+shlex.quote(child_libraries)+"\n"
        +"exec "+shlex.join(child)+"\n"
    )
    env.update(
        WLR_BACKENDS="headless", WLR_RENDERER="gles2",
        WLR_RENDER_DRM_DEVICE=str(nodes[0]), WLR_HEADLESS_OUTPUTS="1",
        WLR_LIBINPUT_NO_DEVICES="1", LABWC_UPDATE_ACTIVATION_ENV="0",
    )
    for key in ("WAYLAND_DISPLAY", "DISPLAY", "SWAYSOCK"):
        env.pop(key, None)
    env["LD_LIBRARY_PATH"] = os.pathsep.join(map(str, (
        root/"lib", root/"lib/wlroots-0.20",
    )))+os.pathsep+env.get("LD_LIBRARY_PATH", "")
    return [str(root/"bin/labwc"), "-C", str(config), "-S", shlex.join(["/bin/sh", str(startup)])], root
