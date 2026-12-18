#!/usr/bin/env python3
"""Build a private offscreen EGL parent from checksum-pinned Arch packages.

Usage: python packaging/bundle-caelestia-offscreen.py BUILD_ROOT NEW_DESTINATION
Nothing is installed. Preserve the package archives/manifests as build inputs.
This parent is separate from unchanged Caelestia, Quickshell and Hyprland.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.request

root, dest = map(lambda value: pathlib.Path(value).absolute(), sys.argv[1:3])
if dest.exists():
    raise SystemExit("Refusing to overwrite "+str(dest))
pins = [
    ("libliftoff-0.5.0-1-x86_64.pkg.tar.zst", "59cf08c21500673a14287b83b89b6db5389134cc24c97d9222c7cddefa639ccf"),
    ("wlroots0.20-0.20.2-1-x86_64.pkg.tar.zst", "8b1da3fbf29cc45908d8de771bd22a5813b298a9049462df5b8952f23c3ffb8f"),
    ("libsfdo-0.1.4-1-x86_64.pkg.tar.zst", "a35b1bf01a858c06ca24efd57fbf9326a4714597d8661cad4e02a50355ccc550"),
    ("labwc-0.20.3-2-x86_64.pkg.tar.zst", "46ece611875259d94f940c18cccac4209e7f453d6b879df1daa494cff813e117"),
    ("wlr-randr-0.5.0-1-x86_64.pkg.tar.zst", "cbefba7fd65a384eb44b12df6fbd36d871782827f21a4c793bff171a298887c9"),
]
sysroot = root/"offscreen-sysroot"
sysroot.mkdir(parents=True, exist_ok=True)
records = []
for name, digest in pins:
    url = "https://archive.archlinux.org/packages/"+name[0]+"/"+name.split("-0.")[0]+"/"+name
    package = root/"packages"/name
    package.parent.mkdir(parents=True, exist_ok=True)
    if not package.exists():
        # Current mirror first; archive is retained as a fallback for older pins.
        mirror = "https://ftp.rnl.tecnico.ulisboa.pt/pub/archlinux/extra/os/x86_64/"+name
        try:
            response = urllib.request.urlopen(mirror, timeout=90)
        except OSError:
            response = urllib.request.urlopen(url, timeout=90)
        with response, package.open("wb") as stream:
            shutil.copyfileobj(response, stream)
    if hashlib.sha256(package.read_bytes()).hexdigest() != digest:
        raise SystemExit("Package checksum mismatch: "+name)
    subprocess.run(["bsdtar", "-xf", str(package), "-C", str(sysroot), "usr"], check=True)
    records.append(dict(package=name, sha256=digest, archive=url))

(dest/"bin").mkdir(parents=True)
(dest/"lib").mkdir()
for name in ("labwc", "wlr-randr"):
    shutil.copy2(sysroot/"usr/bin"/name, dest/"bin"/name)
project = pathlib.Path(__file__).resolve().parent.parent
capture = root/"capture-build"
subprocess.run([sys.executable,str(project/"packaging/build-caelestia-capture.py"),str(capture)],check=True)
shutil.copy2(capture/"qsgen-capture",dest/"bin/qsgen-capture")
(dest/"source").mkdir()
for name in ("caelestia-capture.c","build-caelestia-capture.py"):
    shutil.copy2(project/"packaging"/name,dest/"source"/name)
protocol = project/"build/caelestia-private/sources/quickshell/quickshell/src/wayland/screencopy/wlr_screencopy/wlr-screencopy-unstable-v1.xml"
shutil.copy2(protocol,dest/"source"/protocol.name)
shutil.copy2(project/"LICENSE",dest/"source/LICENSE-QSGen-MIT")
for path in (sysroot/"usr/lib").rglob("lib*.so*"):
    if path.is_file():
        shutil.copy2(path, dest/"lib"/path.name)
system = re.compile(
    r"^(?:ld-linux|lib(?:c|m|dl|pthread|rt|resolv|util|nss_[^.]*)\.so|"
    r"lib(?:GL|EGL|GLES|OpenGL|GLX|GLdispatch|gbm|drm|nvidia)[^.]*\.so)"
)
env = os.environ | {"LD_LIBRARY_PATH": str(dest/"lib")}
queue = [*list((dest/"bin").iterdir()), *list((dest/"lib").iterdir())]
seen, owners = set(), set()
while queue:
    path = queue.pop()
    if path in seen:
        continue
    seen.add(path)
    result = subprocess.run(["ldd", str(path)], env=env, capture_output=True, text=True)
    if "not found" in result.stdout:
        raise SystemExit(str(path)+"\n"+result.stdout)
    for name, source in re.findall(r"^\s*(\S+) => (/\S+) \(", result.stdout, re.M):
        if system.match(name):
            continue
        target = dest/"lib"/name
        if not target.exists():
            shutil.copy2(source, target)
            queue.append(target)
            owner = subprocess.run(["pacman", "-Qqo", source], capture_output=True, text=True)
            if owner.returncode == 0:
                owners.add(owner.stdout.strip())
licenses = dest/"licenses"
shutil.copytree(sysroot/"usr/share/licenses", licenses)
for owner in owners | {"common"}:
    source = pathlib.Path("/usr/share/licenses")/owner
    if source.is_dir():
        shutil.copytree(source, licenses/owner, dirs_exist_ok=True)
(dest/"packages.json").write_text(json.dumps(records, indent=2)+"\n")
manifest = {
    "purpose": "Offscreen Wayland/EGL allocator parent only; no live display connection",
    "labwc": "0.20.3", "wlroots": "0.20.2",
    "sources": ["https://github.com/labwc/labwc/tree/0.20.3",
                "https://gitlab.freedesktop.org/wlroots/wlroots/-/tree/0.20.2",
                "https://gitlab.freedesktop.org/emersion/wlr-randr/-/tree/v0.5.0"],
    "files": {str(p.relative_to(dest)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in dest.rglob("*") if p.is_file()},
}
(dest/"offscreen-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
print("Private offscreen parent:", dest)
