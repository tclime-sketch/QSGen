"""Record the actual editor's motion, not a mockup or a launched shell."""
import os
import subprocess
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from qsgen.ui.window import MainWindow  # noqa: E402

app=QApplication([])
window=MainWindow()
window.resize(1440,900)
window.show()
window.workspace.setCurrentIndex(1)
window.add_starter_desktop()
window.choose_desktop_appearance("clock","expressive-soft")
window.select("clock")
QTest.qWait(500)
canvas=window.desktop_canvas
target=next(rect for rect,key in canvas.regions if key=="clock")
QTest.mouseMove(canvas,target.center().toPoint())
canvas.setFocus()
QTest.qWait(1800)  # Neither arrival nor a hover transition should make this move.
assert canvas.selection=="clock" and canvas.hover_key=="clock"
snapshot=window.project.to_json()
with tempfile.TemporaryDirectory(prefix="q19-editor-movie-",dir="/tmp/opencode") as temporary:
    directory=Path(temporary)
    for frame in range(120):
        QTest.qWait(50)
        assert window.grab().save(str(directory/f"frame-{frame:03}.png"))
    assert window.project.to_json()==snapshot
    assert window.applied_snapshot is None and not window.preview_wanted
    subprocess.run(["ffmpeg","-v","error","-y","-framerate","20","-i",str(directory/"frame-%03d.png"),
                    "-filter_complex","[0:v]scale=1152:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                    "-loop","0","docs/screenshots/editor-expressive-motion.gif"],check=True)
window.saved_snapshot=window.project.to_json()
window.close()
print("Captured steady editor motion with the clock selected, hovered and canvas focused; no shell or Apply.")
