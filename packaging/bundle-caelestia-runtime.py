#!/usr/bin/env python3
"""Create a relocatable private runtime; never writes to the system or runs it.

Usage: python packaging/bundle-caelestia-runtime.py BUILD_ROOT NEW_DESTINATION
The destination must not already exist. Keep source archives for GPL compliance.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

root = pathlib.Path(sys.argv[1]).absolute()
dest = pathlib.Path(sys.argv[2]).absolute()
if dest.exists():
    raise SystemExit("Refusing to overwrite an existing runtime: "+str(dest))
shutil.copytree(root/"runtime611", dest, symlinks=False)
qt = root/"qt611/usr"
deps = root/"sysroot/usr"
shutil.copytree(qt/"lib/qt6/plugins", dest/"qt/plugins")
# Upstream uses SQLite, not external database servers. Do not ship unused Qt
# SQL drivers whose server client ABIs are not part of this runtime.
for path in (dest/"qt/plugins/sqldrivers").glob("*.so"):
    if path.name != "libqsqlite.so":
        path.unlink()
shutil.copytree(qt/"lib/qt6/qml", dest/"qt/qml")
for path in (qt/"lib").glob("libQt6*.so*"):
    shutil.copy2(path, dest/"lib"/path.name)
(dest/"bin/qt.conf").write_text("[Paths]\nPrefix=../qt\nPlugins=plugins\nQmlImports=qml\n")
for name in ("ddcutil", "swappy"):
    shutil.copy2(deps/"bin"/name, dest/"bin"/name)
python = next(path for path in (deps/"bin").glob("python3.*") if path.is_file() and not path.name.endswith("-config"))
shutil.copy2(python, dest/"bin/python3")
pythonlib = next(path for path in (deps/"lib").glob("python3.*") if path.is_dir())
shutil.copytree(pythonlib, dest/"lib"/pythonlib.name)
# The CLI uses Pillow/materialyoucolor, never Tcl/Tk. Do not pull an unused
# second GUI toolkit (or its absent host ABI) into the shell runtime.
for path in (dest/"lib"/pythonlib.name/"lib-dynload").glob("_tkinter*.so"):
    path.unlink()
for path in (deps/"lib").glob("libpython3*.so*"):
    shutil.copy2(path, dest/"lib"/path.name)

# Bundle the transitive non-driver ELF dependencies. The host supplies glibc,
# its GPU drivers and the Linux desktop/system services. Do not mix the
# editor's PySide Qt libraries into this independently pinned Qt runtime.
system = re.compile(
    r"^(?:ld-linux|lib(?:c|m|dl|pthread|rt|resolv|util|nss_[^.]*)\.so|"
    r"lib(?:GL|EGL|GLES|OpenGL|GLX|GLdispatch|gbm|drm|nvidia)[^.]*\.so)"
)
env = os.environ | {"LD_LIBRARY_PATH": ":".join(map(str, (dest/"lib", qt/"lib", deps/"lib")))}
queue = []
for path in dest.rglob("*"):
    if path.is_file():
        with path.open("rb") as stream:
            if stream.read(4) == b"\x7fELF":
                queue.append(path)
seen = set()
while queue:
    path = queue.pop()
    if path in seen:
        continue
    seen.add(path)
    result = subprocess.run(["ldd", str(path)], env=env, capture_output=True, text=True)
    if "not found" in result.stdout:
        raise SystemExit("Missing runtime dependency for "+str(path)+"\n"+result.stdout)
    for name, source in re.findall(r"^\s*(\S+) => (/\S+) \(", result.stdout, re.M):
        if system.match(name) or name.startswith("libQt6"):
            continue
        target = dest/"lib"/name
        if not target.exists():
            shutil.copy2(source, target)
            queue.append(target)

licenses = dest/"licenses"
licenses.mkdir(exist_ok=True)
for base in (deps/"share/licenses", qt/"share/licenses"):
    if base.is_dir():
        shutil.copytree(base, licenses, dirs_exist_ok=True)
for name in ("cli", "m3shapes", "libcava", "quickshell"):
    directory = next(p for p in (root/"sources"/name).iterdir() if p.is_dir())
    for path in directory.glob("*"):
        if path.is_file() and path.name.upper().startswith(("LICENSE", "COPYING")):
            folder = licenses/name
            folder.mkdir(exist_ok=True)
            shutil.copy2(path, folder/path.name)
project = pathlib.Path(__file__).resolve().parent.parent
shutil.copy2(project/"src/qsgen/Caelestia/LICENSE", licenses/"Caelestia-GPLv3.txt")
shutil.copy2(project/"THIRD-PARTY-NOTICES.md", licenses)
for name in ("qt611-packages.json", "font-provenance.json", "packages.json"):
    shutil.copy2(root/name, dest/name)
sources = {}
for path in (root/"sources").glob("*/source.tar.gz"):
    sources[path.parent.name] = hashlib.sha256(path.read_bytes()).hexdigest()
(dest/"source-archives.json").write_text(json.dumps(sources, indent=2)+"\n")
manifest = json.loads((dest/"runtime-manifest.json").read_text())
manifest["files"] = {
    str(path.relative_to(dest)): hashlib.sha256(path.read_bytes()).hexdigest()
    for path in dest.rglob("*") if path.is_file() and path.name != "runtime-manifest.json"
}
(dest/"runtime-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
print("Private relocatable runtime:", dest)
print("Retain corresponding sources from", root/"sources", "with any binary distribution.")
