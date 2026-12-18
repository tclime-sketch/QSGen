#!/usr/bin/env python3
"""Stage the actual upstream-required fonts and notices in the private runtime."""
import hashlib
import json
import pathlib
import shutil
import sys
import urllib.request

root = pathlib.Path(sys.argv[1]).absolute()
dest = root/"runtime611/share/fonts"
dest.mkdir(parents=True, exist_ok=True)
for name, target in (
    ("MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf", "MaterialSymbolsRounded.ttf"),
    ("CaskaydiaCoveNerdFont-Regular.ttf", "CaskaydiaCove-Regular.ttf"),
):
    shutil.copy2(root/"sysroot/usr/share/fonts/TTF"/name, dest/target)
commit = "e09ebe46ba39be6077deb3fe9a866fce278bb9f8"
pins = (
    ("Rubik%5Bwght%5D.ttf", "Rubik.ttf", "1b3a7437ba2af80e465e773ed60c5036d1ba6ace492d89046dbcf18fb31e4e88"),
    ("OFL.txt", "Rubik-OFL.txt", "472cbe7c25441df63e9c7864b43eb3c0f4b3df950c66a76224e6cfe1eae843fb"),
)
manifest = {"rubikCommit": commit, "files": {}}
for source, name, digest in pins:
    url = f"https://raw.githubusercontent.com/google/fonts/{commit}/ofl/rubik/{source}"
    path = dest/name
    data = path.read_bytes() if path.exists() else urllib.request.urlopen(url, timeout=60).read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit("Font checksum mismatch: "+name)
    path.write_bytes(data)
    manifest["files"][name] = {"url": url, "sha256": digest}
(root/"font-provenance.json").write_text(json.dumps(manifest, indent=2)+"\n")
