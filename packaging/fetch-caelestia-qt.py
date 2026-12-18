#!/usr/bin/env python3
"""Extract signed Qt 6.11.2 packages privately; never invoke package installation.

6.11.2 is the Qt version in Caelestia v2.5.0's pinned nixpkgs input.
An Arch build host/keyring is required by this development bootstrap.
"""
import concurrent.futures
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

root = pathlib.Path(sys.argv[1]).absolute()
packages = root/"qt-packages"
prefix = root/"qt611"
packages.mkdir(parents=True, exist_ok=True)
prefix.mkdir(exist_ok=True)
keyring = root/"archlinux-verification.gpg"
if not keyring.exists():
    with keyring.open("wb") as stream:
        subprocess.run(["gpg", "--batch", "--dearmor"],
                       input=pathlib.Path("/usr/share/pacman/keyrings/archlinux.gpg").read_bytes(),
                       stdout=stream, check=True)


def fetch(name):
    base = f"https://archive.archlinux.org/packages/q/{name}/"
    listing = urllib.request.urlopen(base, timeout=60).read().decode()
    pattern = rf'{name}-6\.11\.2-(\d+)-x86_64\.pkg\.tar\.zst'
    matches = re.findall(pattern, listing)
    if not matches:
        raise RuntimeError("Pinned Qt archive is missing: "+name)
    filename = f"{name}-6.11.2-{max(map(int,matches))}-x86_64.pkg.tar.zst"
    path = packages/filename
    for suffix in ("", ".sig"):
        dest = packages/(filename+suffix)
        if not dest.exists():
            with urllib.request.urlopen(base+filename+suffix, timeout=90) as response, dest.open("wb") as stream:
                while chunk := response.read(1024*1024):
                    stream.write(chunk)
    subprocess.run(["gpgv", "--keyring", str(keyring),
                    str(path)+".sig", str(path)], check=True, capture_output=True)
    subprocess.run(["bsdtar", "-xf", str(path), "-C", str(prefix), "usr"],
                   check=True, capture_output=True)
    print("Signed private Qt package verified:", filename, flush=True)
    return {"package": filename, "url": base+filename, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


names = ["qt6-"+name for name in ("base", "declarative", "wayland", "shadertools",
                                 "svg", "imageformats", "5compat")]
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    manifest = list(pool.map(fetch, names))
(root/"qt611-packages.json").write_text(json.dumps(manifest, indent=2)+"\n")
