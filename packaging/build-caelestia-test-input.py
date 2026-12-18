#!/usr/bin/env python3
"""Build test-only Wayland input; these devices are used only inside the sandbox."""
import hashlib
import pathlib
import subprocess
import sys
import urllib.request

root = pathlib.Path(sys.argv[1]).absolute()
root.mkdir(parents=True, exist_ok=True)
pins = (
    ("pointer", "https://raw.githubusercontent.com/swaywm/wlr-protocols/master/unstable/wlr-virtual-pointer-unstable-v1.xml",
     "3ff6d540be0bc5228195bf072bde42117ea17945a5c2061add5d3cf97d6bb524"),
    ("keyboard", "https://raw.githubusercontent.com/swaywm/wlroots/master/protocol/virtual-keyboard-unstable-v1.xml",
     "7ad7870003ecd592cae47dc19d277a609b7f18fd7b7be012623cf3225a7294f5"),
)
for name, url, digest in pins:
    path = root/(name+".xml")
    data = path.read_bytes() if path.exists() else urllib.request.urlopen(url, timeout=60).read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit("Test protocol checksum mismatch: "+name)
    path.write_bytes(data)
    subprocess.run(["wayland-scanner", "client-header", str(path), str(root/(name+".h"))], check=True)
    subprocess.run(["wayland-scanner", "private-code", str(path), str(root/(name+"-protocol.c"))], check=True)
source = pathlib.Path(__file__).resolve().parent.parent/"tests/caelestia_pointer.c"
subprocess.run(["gcc", str(source), str(root/"pointer-protocol.c"), str(root/"keyboard-protocol.c"),
                "-I"+str(root), "-lwayland-client", "-lxkbcommon",
                "-o", str(root/"qsgen-test-pointer")], check=True)
print(root/"qsgen-test-pointer")
