import sys

from PySide6.QtCore import QRectF
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

app = QGuiApplication([])
image = QImage(256, 256, QImage.Format_ARGB32)
image.fill(0)
painter = QPainter(image)
QSvgRenderer("packaging/qsgen.svg").render(painter, QRectF(0, 0, 256, 256))
painter.end()
if not image.save(sys.argv[1]):
    raise SystemExit("Failed to render AppImage icon")
