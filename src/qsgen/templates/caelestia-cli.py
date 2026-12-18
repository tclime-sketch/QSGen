#!/usr/bin/env python3
"""Path/lifecycle adapter for the unmodified, privately installed Caelestia CLI."""
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root/"python"))
for kind in ("CONFIG", "DATA", "STATE", "CACHE"):
    value = os.environ.get("QSGEN_CAELESTIA_"+kind+"_DIR")
    if value:
        # Upstream adds its own /caelestia; shell/QML paths name the final dir.
        path = Path(value)
        path.mkdir(parents=True, exist_ok=True)
        if path.name != "caelestia":
            # Use a private parent with a symlink so upstream and QML see the
            # same state without changing the original CLI's path module.
            parent = path.parent/("cli-"+kind.lower())
            parent.mkdir(parents=True, exist_ok=True)
            link = parent/"caelestia"
            if not link.exists():
                link.symlink_to(path, target_is_directory=True)
            os.environ["XDG_"+kind+"_HOME"] = str(parent)
        else:
            os.environ["XDG_"+kind+"_HOME"] = str(path.parent)

if len(sys.argv) > 1 and sys.argv[1] in ("install", "shell"):
    sys.exit("QSGen owns the combined shell lifecycle. Use its exported launcher manually; automatic install/restart is disabled.")

from caelestia import main  # noqa: E402

main()
