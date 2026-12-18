#!/usr/bin/env python3
"""Reproducible private bootstrap for Arch build hosts. No package is installed."""
import concurrent.futures
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tarfile
import urllib.request

root = pathlib.Path(sys.argv[1]).absolute()
pins = {
    "cli": ("https://api.github.com/repos/caelestia-dots/cli/tarball/6b84ee5090ec50f36aa1a53990d57ab0013925a0",
            "8990680a50aeef64a019b55ee02c081f7bbd7221449323e6a2ffebdcf24a2c4f"),
    "m3shapes": ("https://api.github.com/repos/soramanew/m3shapes/tarball/32ad9ce328bb77ed349b40a3be10ee9ea610b8ab",
                 "2fcd7bbee61d11e23915730a97b3085882e95d60f7e249bad8a19427b71ea864"),
    "quickshell": ("https://git.outfoxxed.me/outfoxxed/quickshell/archive/2d3b3e9c70ef380dff751b61d334dc88df016c29.tar.gz",
                   "02e52f3682a2d3f87c789e12c197198a10484a4f21c186940aefbeadb6f125fd"),
    "libcava": ("https://api.github.com/repos/LukashonakV/cava/tarball/0.10.7",
                "5df5f26a8d84df154af6d56672a3d2b10539946c5ed9a8188ac4551d3074a8ec"),
}


def download(url, path, digest):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        if url.startswith("file://"):
            shutil.copy2(url.removeprefix("file://"), path)
        else:
            with urllib.request.urlopen(url, timeout=90) as response, path.open("wb") as stream:
                shutil.copyfileobj(response, stream)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError("Checksum mismatch: "+str(path))


def source(item):
    name, (url, digest) = item
    directory = root/"sources"/name
    archive = directory/"source.tar.gz"
    download(url, archive, digest)
    if not any(path.is_dir() for path in directory.iterdir()):
        with tarfile.open(archive) as tar:
            tar.extractall(directory, filter="data")
    print("Source verified:", name, flush=True)


with concurrent.futures.ThreadPoolExecutor(4) as pool:
    list(pool.map(source, pins.items()))
packages = ["cmake", "qt6-shadertools", "libqalculate", "aubio", "ddcutil", "swappy",
            "ttf-material-symbols-variable", "ttf-cascadia-code-nerd", "cli11", "cpptrace",
            "vulkan-headers", "python"]
lines = subprocess.check_output(["pacman", "-Sp", "--print-format", "%n %l %h", *packages], text=True).splitlines()
(root/"sysroot").mkdir(exist_ok=True)


def package(line):
    name, url, digest = line.split()
    path = root/"packages"/url.split("/")[-1]
    download(url, path, digest)
    subprocess.run(["bsdtar", "-xf", str(path), "-C", str(root/"sysroot"), "usr"], check=True, capture_output=True)
    print("Private package verified:", name, flush=True)


with concurrent.futures.ThreadPoolExecutor(4) as pool:
    list(pool.map(package, lines))
(root/"packages.json").write_text(json.dumps(lines, indent=2)+"\n")
for path in (root/"sysroot/usr/lib/pkgconfig").glob("*.pc"):
    text = path.read_text()
    prefix = root/"sysroot/usr"
    for old, new in (("prefix=/usr", "prefix="+str(prefix)), ("exec_prefix=/usr", "exec_prefix="+str(prefix)),
                     ("libdir=/usr/lib", "libdir="+str(prefix/"lib")), ("includedir=/usr/include", "includedir="+str(prefix/"include"))):
        text = text.replace(old, new)
    path.write_text(text)
