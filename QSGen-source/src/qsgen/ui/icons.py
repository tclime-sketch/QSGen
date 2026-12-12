from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

from ..visuals import ICONS


def draw_icon(painter, name, rect, color, stroke=1.6):
    data = ICONS.get(name, ICONS["launcher"])
    painter.save()
    painter.translate(rect.x(), rect.y())
    painter.scale(rect.width() / 24, rect.height() / 24)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(color), stroke, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(Qt.NoBrush)
    for x, y, radius in data.get("circles", []):
        painter.drawEllipse(QPointF(x, y), radius, radius)
    for x, y, width, height, radius in data.get("rects", []):
        painter.drawRoundedRect(QRectF(x, y, width, height), radius, radius)
    for line in data.get("lines", []):
        painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in line]))
    painter.restore()


def icon(name, color="#b9bdc6", size=16):
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(Qt.transparent)
    pixmap.setDevicePixelRatio(2)
    painter = QPainter(pixmap)
    draw_icon(painter, name, QRectF(0, 0, size, size), color)
    painter.end()
    return QIcon(pixmap)
