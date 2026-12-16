from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)

from ..visuals import ICONS


def sample_cover(painter, rect, disc=False):
    """Original sleeve illustration for offline editor previews only."""
    painter.save()
    mask=QPainterPath()
    radius=min(rect.width(),rect.height())*.16
    if disc:
        mask.addEllipse(rect)
    else:
        mask.addRoundedRect(rect,radius,radius)
    painter.setClipPath(mask,Qt.IntersectClip)
    side=max(rect.width(),rect.height())
    painter.translate(rect.center())
    painter.scale(side/100,side/100)
    sky=QLinearGradient(0,-50,0,24)
    sky.setColorAt(0,QColor("#56348d"))
    sky.setColorAt(.62,QColor("#ee6574"))
    sky.setColorAt(1,QColor("#ffb458"))
    painter.fillRect(QRectF(-50,-50,100,100),sky)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor("#ffe6a2"))
    painter.drawEllipse(QRectF(-9,-32,37,37))
    for y,tilt,color in ((-4,17,"#923869"),(9,-23,"#45265e"),(24,16,"#1c1942")):
        ridge=QPainterPath(QPointF(-50,y))
        ridge.cubicTo(-18,y-tilt,15,y+tilt*2,50,y-tilt)
        ridge.lineTo(50,50)
        ridge.lineTo(-50,50)
        painter.fillPath(ridge,QColor(color))
    painter.restore()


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
