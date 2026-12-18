#!/usr/bin/env python3
"""Compile persistent private-output capture. No system packages are installed."""
import hashlib
import pathlib
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parent.parent
protocol = root/"build/caelestia-private/sources/quickshell/quickshell/src/wayland/screencopy/wlr_screencopy/wlr-screencopy-unstable-v1.xml"
destination = pathlib.Path(sys.argv[1]).absolute()
destination.mkdir(parents=True, exist_ok=True)
if not protocol.is_file():
    raise SystemExit("Fetch the pinned Quickshell sources first")
if hashlib.sha256(protocol.read_bytes()).hexdigest() != "0f50f6187965b02782a12ba346ad950d6031454f6af6e1ac5b341a279ef16d56":
    raise SystemExit("Pinned capture protocol checksum mismatch")
subprocess.run(["wayland-scanner","client-header",str(protocol),str(destination/"screencopy.h")],check=True)
subprocess.run(["wayland-scanner","private-code",str(protocol),str(destination/"screencopy.c")],check=True)
subprocess.run(["gcc","-O2","-std=c11","-Wall","-Wextra",str(root/"packaging/caelestia-capture.c"),
                str(destination/"screencopy.c"),"-I"+str(destination),"-lwayland-client",
                "-o",str(destination/"qsgen-capture")],check=True)
print("Capture protocol SHA256:",hashlib.sha256(protocol.read_bytes()).hexdigest())
print(destination/"qsgen-capture")
