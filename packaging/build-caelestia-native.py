#!/usr/bin/env python3
"""Build upstream-pinned Quickshell/plugins privately against pinned Qt 6.11.2.

Usage: .venv/bin/python packaging/build-caelestia-native.py build/caelestia-private
Sources/packages must already be fetched and verified; no system install occurs.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

root = pathlib.Path(sys.argv[1]).absolute()
project = pathlib.Path(__file__).resolve().parent.parent
qt = root/"qt611/usr"
deps = root/"sysroot/usr"
runtime = root/"runtime611"
runtime.mkdir(exist_ok=True)
cmake = str(deps/"bin/cmake")
env = os.environ | {
    "PATH": str(deps/"bin")+":"+os.environ["PATH"],
    "LD_LIBRARY_PATH": str(qt/"lib")+":"+str(deps/"lib")+":"+str(root/"runtime/lib"),
    "LIBRARY_PATH": str(root/"runtime/lib")+":"+str(deps/"lib"),
    "CPATH": str(deps/"include")+":"+str(root/"runtime/include"),
    "PKG_CONFIG_PATH": str(root/"runtime/lib/pkgconfig")+":"+str(deps/"lib/pkgconfig"),
    "PYTHONPATH": str(root/"build-python"),
}
common = [
    "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
    "-DCMAKE_PREFIX_PATH="+str(qt)+";"+str(deps),
    "-DQT_ADDITIONAL_PACKAGES_PREFIX_PATH="+str(qt),
    "-DCMAKE_INSTALL_PREFIX="+str(runtime),
]

# libcava is the exact 0.10.7 fork selected by Caelestia's pinned nixpkgs.
cava = next((root/"sources/libcava").glob("LukashonakV-*"))
meson = [sys.executable, "-m", "mesonbuild.mesonmain"]
subprocess.run(meson+["setup", str(root/"build-cava"), str(cava),
                     "--prefix="+str(root/"runtime"), "--libdir=lib"], env=env, check=True)
subprocess.run(meson+["compile", "-C", str(root/"build-cava"), "-j", "4"], env=env, check=True)
subprocess.run(meson+["install", "-C", str(root/"build-cava")], env=env, check=True)
cli = next((root/"sources/cli").glob("caelestia-dots-*"))
if not (root/"runtime/python/caelestia").is_dir():
    subprocess.run([sys.executable, "-m", "pip", "install", "--target",
                    str(root/"runtime/python"), str(cli)],
                   env=env | {"SETUPTOOLS_SCM_PRETEND_VERSION": "0.0.0+qsgen.6b84ee5"},
                   check=True)


def build(source, name, extra=()):
    target = root/(name+"-qt611")
    for args in (
        [cmake, "-S", str(source), "-B", str(target), *common, *extra],
        [cmake, "--build", str(target), "--parallel", "4"],
        [cmake, "--install", str(target)],
    ):
        print("RUN", args, flush=True)
        subprocess.run(args, env=env, check=True)


build(root/"sources/quickshell/quickshell", "quickshell", (
    "-DDISTRIBUTOR=QSGen private Caelestia runtime", "-DX11=OFF", "-DI3=OFF",
    "-DGIT_REVISION=2d3b3e9c70ef380dff751b61d334dc88df016c29",
))
sys.path.insert(0, str(project/"src"))
from qsgen.caelestia_export import NATIVE_ADAPTERS, adapt_native  # noqa: E402

adapted = root/"adapted-shell"
if not adapted.exists():
    shutil.copytree(project/"src/qsgen/Caelestia", adapted)
for name in NATIVE_ADAPTERS:
    relative = "plugin/src/Caelestia/"+name
    text = (project/"src/qsgen/Caelestia"/relative).read_text()
    path = adapted/relative
    value = adapt_native(name, text)
    if path.read_text() != value:
        path.write_text(value)
build(adapted, "caelestia", (
    "-DENABLE_MODULES=extras;plugin", "-DVERSION=2.5.0",
    "-DGIT_REVISION=d999d4878ee4cec134168e60d913714566a8cfa6",
    "-DDISTRIBUTOR=QSGen private runtime", "-DINSTALL_QMLDIR=qml", "-DINSTALL_LIBDIR=lib/caelestia",
))
build(next((root/"sources/m3shapes").glob("soramanew-*")), "m3shapes", ("-DINSTALL_QMLDIR=qml",))
shutil.copytree(root/"runtime/python", runtime/"python", dirs_exist_ok=True)
shutil.copytree(root/"runtime/include", runtime/"include", dirs_exist_ok=True)
for path in (root/"runtime/lib").glob("libcava.so*"):
    shutil.copy2(path, runtime/"lib"/path.name)
(runtime/"bin/caelestia").write_bytes((project/"src/qsgen/templates/caelestia-cli.py").read_bytes())
(runtime/"bin/caelestia").chmod(0o755)
manifest = {
    "shell": {"tag": "v2.5.0", "commit": "d999d4878ee4cec134168e60d913714566a8cfa6"},
    "quickshell": "2d3b3e9c70ef380dff751b61d334dc88df016c29",
    "cli": "6b84ee5090ec50f36aa1a53990d57ab0013925a0",
    "m3shapes": "32ad9ce328bb77ed349b40a3be10ee9ea610b8ab",
    "qt": "6.11.2",
    "nativeAdapters": {
        name: hashlib.sha256((adapted/"plugin/src/Caelestia"/name).read_bytes()).hexdigest()
        for name in NATIVE_ADAPTERS
    },
}
(runtime/"runtime-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
print("Private pinned runtime:", runtime, flush=True)
