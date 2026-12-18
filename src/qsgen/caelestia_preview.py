"""Full upstream preview in a read-only sandbox and a private Hyprland session."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

from .caelestia_runtime import environment, executable, preflight, runtime_root


@lru_cache(maxsize=1)
def lua_compositor():
    result = subprocess.run(["Hyprland", "--version"], capture_output=True, text=True, timeout=5)
    version = re.search(r"\bv?(\d+)\.(\d+)\.(\d+)", result.stdout)
    if not version:
        raise RuntimeError("Could not identify Hyprland for isolated preview.")
    return tuple(map(int, version.groups())) >= (0, 55, 0)


def command(directory, project, *, capture=False, embedded=None, frame_format="png"):
    if frame_format not in ("png", "ppm", "shared"):
        raise ValueError("Unsupported private preview frame format")
    embedded = capture if embedded is None else embedded
    preflight(project)
    directory = Path(directory).absolute()
    required = ("bwrap", "dbus-run-session", "Hyprland")
    missing = [name for name in required if not shutil.which(name)]
    if missing:
        raise RuntimeError("Safe Caelestia preview requires: "+", ".join(missing))
    display = os.environ.get("WAYLAND_DISPLAY", "")
    parent = Path(display) if display.startswith("/") else Path(os.environ.get("XDG_RUNTIME_DIR", ""))/display
    if not embedded and (not display or not parent.is_socket()):
        raise RuntimeError("Caelestia preview needs a connected Wayland desktop for its isolated preview window.")
    qs = executable()
    env = environment(directory, preview=True)
    for key in ("HYPRLAND_INSTANCE_SIGNATURE", "DBUS_SESSION_BUS_ADDRESS", "DBUS_STARTER_ADDRESS",
        "DBUS_STARTER_BUS_TYPE", "DISPLAY", "SSH_AUTH_SOCK", "WAYLAND_SOCKET",
        "XDG_ACTIVATION_TOKEN", "DESKTOP_STARTUP_ID", "SWAYSOCK"):
        env.pop(key, None)
    runtime = directory/"runtime"
    runtime.mkdir(mode=0o700, exist_ok=True)
    for kind in ("home", "config", "cache", "data", "state"):
        (directory/kind).mkdir(exist_ok=True)
    env.update(
        HOME=str(directory/"home"), XDG_RUNTIME_DIR="/run/user/"+str(os.getuid()),
        XDG_CONFIG_HOME=str(directory/"config"), XDG_CACHE_HOME=str(directory/"cache"),
        XDG_DATA_HOME=str(directory/"data"), XDG_STATE_HOME=str(directory/"state"),
        QT_QPA_PLATFORM="wayland",
        HYPRLAND_NO_SD_NOTIFY="1", HYPRLAND_NO_SD_VARS="1", HYPRLAND_NO_RT="1",
    )
    env["WAYLAND_DISPLAY"] = "/run/qsgen-parent-wayland"
    lua = lua_compositor()
    runner = directory/"preview-shell.sh"
    output_setup = ""
    if embedded:
        # Aquamarine needs a Wayland parent to obtain the GPU allocator. Once
        # initialized, render ONLY on a fixed-size virtual Hyprland output.
        # Parent window configure events can no longer resize the editor scene.
        output_setup = ("hyprctl output create headless QSGen-Editor\n"
                        "hyprctl output remove WAYLAND-1\n")
    capture_script = ""
    if capture:
        if frame_format == "shared":
            from .caelestia_scene import parent_root
            helper = parent_root()
            binary = helper/"bin/qsgen-capture" if helper else None
            if binary is None or not binary.is_file():
                raise RuntimeError("The persistent scene-capture helper is missing from this runtime.")
            capture_script = (
                shlex.join([str(binary),str(directory/"preview-frame.shm")])+
                " > "+shlex.quote(str(directory/"capture.log"))+" 2>&1 &\n"
                "capture_pid=$!\ntrap 'kill \"$capture_pid\" 2>/dev/null || true' EXIT\n"
            )
        elif not shutil.which("grim"):
            raise RuntimeError("Caelestia's live editor view needs grim (Wayland screen capture).")
        if frame_format != "shared":
            frame = shlex.quote(str(directory/"preview-frame"))
            options = "-t ppm " if frame_format == "ppm" else "-l 1 "
            interval = "0.05" if frame_format == "ppm" else "0.2"
            capture_script = (
                "(while :; do grim "+options+("-o QSGen-Editor " if embedded else "")
                +frame+".tmp."+frame_format+" 2>/dev/null && mv -f -- "
                +frame+".tmp."+frame_format+" "+frame+"."+frame_format+"; sleep "+interval+"; done) &\n"
                "capture_pid=$!\ntrap 'kill \"$capture_pid\" 2>/dev/null || true' EXIT\n"
            )
    runner.write_text(
        "#!/bin/sh\n"+output_setup+capture_script+shlex.join([qs, "-n", "-p", str(directory)])+
        " > "+shlex.quote(str(directory/"preview-shell.log"))+" 2>&1\n"
        # This command inherits only the nested compositor's signature.
        +("hyprctl eval "+shlex.quote("hl.dispatch(hl.dsp.exit())") if lua else "hyprctl dispatch exit")
        +" >/dev/null 2>&1\n"
    )
    config = directory/("preview-hyprland.lua" if lua else "preview-hyprland.conf")
    if lua:
        config.write_text(
            'hl.monitor({output="",mode='+json.dumps(f"{project.desktopWidth}x{project.desktopHeight}@60")+
            ',position="auto",scale=1})\n'
            'hl.config({misc={disable_hyprland_logo=true,disable_splash_rendering=true,disable_watchdog_warning=true},'
            'general={gaps_in=0,gaps_out=0,border_size=0},animations={enabled=false},'
            'input={kb_layout="us"},xwayland={enabled=false}})\n'
            'hl.on("hyprland.start",function() hl.exec_cmd('+
            json.dumps(shlex.join(["/bin/sh", str(runner)]))+') end)\n'
        )
    else:
        config.write_text(
            f"monitor = ,{project.desktopWidth}x{project.desktopHeight}@60,auto,1\n"
            "misc {\n  disable_hyprland_logo = true\n  disable_splash_rendering = true\n}\n"
            "general {\n  gaps_in = 0\n  gaps_out = 0\n  border_size = 0\n}\n"
            "animations {\n  enabled = false\n}\n"
            "input {\n  kb_layout = us\n}\n"
            # Separate config, no exec-once imports or existing autostart.
            "exec-once = "+shlex.join(["/bin/sh", str(runner)])+"\n"
        )
    args = [
        shutil.which("bwrap"), "--die-with-parent", "--unshare-all",
        "--ro-bind", "/", "/", "--tmpfs", "/tmp", "--tmpfs", "/run",
        "--bind", str(directory), str(directory), "--dev", "/dev", "--proc", "/proc",
        "--bind", str(runtime), env["XDG_RUNTIME_DIR"],
    ]
    # AppImages mount/extract their private runtime under /tmp. The private
    # tmpfs must not hide the executable, Qt, fonts and plugins we just selected.
    # Expose only this pinned runtime read-only, not the editor's entire /tmp.
    root = runtime_root()
    if root and any(root.is_relative_to(Path(p)) for p in ("/tmp", "/run")):
        args += ["--ro-bind", str(root), str(root)]
    if not embedded:
        args += ["--ro-bind", str(parent), "/run/qsgen-parent-wayland"]
    if Path("/dev/dri").is_dir():
        # Render nodes only: never expose a DRM display device or input device.
        for node in Path("/dev/dri").glob("renderD*"):
            args += ["--dev-bind", str(node), str(node)]
    for node in Path("/dev").glob("nvidia*"):
        if node.is_char_device() and node.name != "nvidia-modeset":
            args += ["--dev-bind", str(node), str(node)]
    child = [shutil.which("Hyprland"), "-c", str(config)]
    if embedded:
        from .caelestia_scene import offscreen_command
        child, helper = offscreen_command(directory, project, child, env)
        if any(helper.is_relative_to(Path(p)) for p in ("/tmp", "/run")):
            args += ["--ro-bind", str(helper), str(helper)]
    args += ["--", shutil.which("dbus-run-session"), "--", *child]
    return args, env
