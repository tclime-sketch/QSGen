import shutil
import sys
import sysconfig
from importlib.metadata import distribution
from pathlib import Path

destination = Path(sys.argv[1])
for name in ("PySide6", "PySide6_Essentials", "PySide6_Addons", "shiboken6", "Jinja2", "MarkupSafe"):
    dist = distribution(name)
    for file in dist.files or []:
        if "license" in str(file).lower() or "copying" in str(file).lower():
            source = Path(dist.locate_file(file))
            if source.is_file():
                target = destination / name / str(file).replace("..", "_")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
python_license = Path(sysconfig.get_path("stdlib")) / "LICENSE.txt"
if python_license.exists():
    shutil.copyfile(python_license, destination / "PYTHON-LICENSE.txt")
