from __future__ import annotations

from PySide6.QtCore import QEvent, QMimeData, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QListWidget,
    QStyle,
    QStyledItemDelegate,
    QWidget,
)

from ..model import WIDGETS
from .icons import draw_icon
from .preview import draw_bar, wallpaper

MIME = "application/x-qsgen-widget"


class WidgetDelegate(QStyledItemDelegate):
    """Consistent vector icons, quiet selection and accessible model-backed toggles."""
    def __init__(self, compact=False, parent=None):
        super().__init__(parent)
        self.compact = compact

    def sizeHint(self, option, index):
        return QSize(150, 40 if self.compact else 53)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(option.rect).adjusted(2, 1, -2, -1)
        selected = bool(option.state & QStyle.State_Selected)
        hovered = bool(option.state & QStyle.State_MouseOver)
        if selected or hovered:
            painter.setBrush(QColor("#293b33" if selected else "#252a30"))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(rect, 6, 6)
        widget_id = index.data(Qt.UserRole)
        schema = WIDGETS[widget_id]
        checked = index.data(Qt.CheckStateRole) in (Qt.Checked, Qt.Checked.value)
        size = 17 if self.compact else 19
        glyph = QRectF(rect.x() + 10, rect.center().y() - size / 2, size, size)
        draw_icon(painter, widget_id, glyph, "#adcfbd" if selected else "#8f98a6")
        font = QFont("Sans Serif")
        font.setPixelSize(12)
        font.setWeight(QFont.Medium)
        painter.setFont(font)
        painter.setPen(QColor("#e4e9e6" if checked else "#a5adb7"))
        text_rect = QRectF(glyph.right() + 11, rect.y(), max(0, rect.width() - size - 57), rect.height())
        if not self.compact:
            text_rect.setHeight(24)
            text_rect.moveTop(rect.top() + 6)
        title = painter.fontMetrics().elidedText(schema["label"], Qt.ElideRight, int(text_rect.width()))
        painter.drawText(text_rect, Qt.AlignVCenter, title)
        if not self.compact:
            font.setPixelSize(10)
            font.setWeight(QFont.Normal)
            painter.setFont(font)
            painter.setPen(QColor("#747e8b"))
            painter.drawText(text_rect.translated(0, 17), Qt.AlignVCenter, schema["category"])
        toggle = QRectF(rect.right() - 28, rect.center().y() - 5, 19, 10)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#83bfa1" if checked else "#414851"))
        painter.drawRoundedRect(toggle, 5, 5)
        painter.setBrush(QColor("#15271e" if checked else "#a1a7b0"))
        painter.drawEllipse(QRectF(toggle.x() + (11 if checked else 3), toggle.y() + 2, 6, 6))
        painter.restore()

    def editorEvent(self, event, model, option, index):
        mouse = event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton
        keyboard = event.type() == QEvent.KeyPress and event.key() == Qt.Key_Space
        if keyboard or (mouse and event.position().x() >= option.rect.right() - 36):
            checked = index.data(Qt.CheckStateRole) in (Qt.Checked, Qt.Checked.value)
            return model.setData(index, Qt.Unchecked if checked else Qt.Checked, Qt.CheckStateRole)
        return False


class WidgetList(QListWidget):
    moved = Signal(str, str, int)

    def __init__(self, zone="", parent=None):
        super().__init__(parent)
        self.zone = zone
        self.setItemDelegate(WidgetDelegate(bool(zone), self))
        self.setDragEnabled(True)
        self.setAcceptDrops(bool(zone))
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setSpacing(1)

    def startDrag(self, actions):
        item = self.currentItem()
        if item is None:
            return
        data = QMimeData()
        data.setData(MIME, item.data(Qt.UserRole).encode())
        drag = QDrag(self)
        drag.setMimeData(data)
        drag.exec(Qt.MoveAction)

    def dragEnterEvent(self, event):
        if self.zone and event.mimeData().hasFormat(MIME):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        widget_id = bytes(event.mimeData().data(MIME)).decode(errors="replace")
        if widget_id not in WIDGETS:
            event.ignore()
            return
        item = self.itemAt(event.position().toPoint())
        index = self.row(item) if item else self.count()
        if item and event.position().y() > self.visualItemRect(item).center().y():
            index += 1
        self.moved.emit(widget_id, self.zone, index)
        event.acceptProposedAction()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.zone and not self.count():
            painter = QPainter(self.viewport())
            painter.setPen(QColor("#646f7b"))
            painter.drawText(self.viewport().rect(), Qt.AlignCenter, "Drop a widget here")
            painter.end()


class BarCanvas(QWidget):
    selected = Signal(str)
    moved = Signal(str, str, int)

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.selection = None
        self.regions = []
        self.dragging = False
        self.overflow = False
        self._pressed_id = None
        self._press_position = None
        self.setMinimumSize(380, 280)
        self.setAcceptDrops(True)
        self.setToolTip("Editor-width illustration. Live preview renders Quickshell on your actual monitor.")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#121518"))
        width = min(self.width() - 32, (self.height() - 66) * 2.4)
        height = width / 2.4
        screen = QRectF((self.width() - width) / 2, (self.height() - height) / 2 - 3, width, height)
        # A restrained outline around a clean desktop canvas; no fake utility cards.
        p.setPen(QPen(QColor("#333b41"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(screen.adjusted(-1, -1, 1, 1), 11, 11)
        wallpaper(p, screen, self.project.colors, 10)
        scale = width / 960
        inset = self.project.margin * scale
        bar_height = self.project.height * scale
        y = screen.top() + inset if self.project.position == "top" else screen.bottom() - inset - bar_height
        self.bar_rect = QRectF(screen.left() + inset, y, max(0, screen.width() - inset * 2), bar_height)
        self.regions, self.overflow = draw_bar(p, self.bar_rect, self.project, self.selection, scale)
        if self.dragging:
            for index, zone in enumerate(("Left", "Center", "Right")):
                target = QRectF(self.bar_rect.left() + self.bar_rect.width() * index / 3,
                                self.bar_rect.top(), self.bar_rect.width() / 3, self.bar_rect.height())
                p.setPen(QPen(QColor("#9cdbc0"), 1, Qt.DashLine))
                p.setBrush(QColor("#dd203329"))
                p.drawRoundedRect(target.adjusted(1, 1, -1, -1), 5, 5)
                p.setPen(QColor("#d0eadb"))
                p.drawText(target, Qt.AlignCenter, zone)
        font = QFont("Sans Serif")
        font.setPixelSize(10)
        p.setFont(font)
        p.setPen(QColor("#75808d"))
        p.drawText(QRectF(screen.left(), screen.top() - 23, screen.width(), 18),
                   Qt.AlignLeft | Qt.AlignVCenter, "DESKTOP CANVAS")
        p.drawText(QRectF(screen.left(), screen.top() - 23, screen.width(), 18),
                   Qt.AlignRight | Qt.AlignVCenter, f"960 px composition · fit {round(scale * 100)}%")
        p.setPen(QColor("#c8ac75" if self.overflow else "#697583"))
        footer = "Overflow: exported zones support drag, scrollbar and Shift+wheel." if self.overflow else "Drag bar widgets to reorder · click to inspect · illustration only"
        p.drawText(QRectF(8, self.height() - 24, self.width() - 16, 20), Qt.AlignCenter, footer)
        p.end()

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(MIME):
            self.dragging = True
            self.update()
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dragLeaveEvent(self, event):
        self.dragging = False
        self.update()

    def dropEvent(self, event):
        self.dragging = False
        self.update()
        widget_id = bytes(event.mimeData().data(MIME)).decode(errors="replace")
        if widget_id not in WIDGETS or not hasattr(self, "bar_rect") or not self.bar_rect.adjusted(0, -12, 0, 12).contains(event.position()):
            event.ignore()
            return
        x = event.position().x() - self.bar_rect.left()
        zone = ("left", "center", "right")[max(0, min(2, int(x / max(1, self.bar_rect.width() / 3))))]
        peers = [w for w in self.project.widgets if w.zone == zone]
        index = 999
        for rect, key in self.regions:
            peer = next((w for w in peers if w.id == key), None)
            if peer and rect.width() > 0 and rect.center().x() > event.position().x():
                index = peers.index(peer)
                break
        self.moved.emit(widget_id, zone, index)
        event.acceptProposedAction()

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        for rect, widget_id in self.regions:
            if rect.contains(event.position()):
                self._pressed_id = widget_id
                self._press_position = event.position()
                self.selected.emit(widget_id)
                return

    def mouseMoveEvent(self, event):
        if not self._pressed_id or not event.buttons() & Qt.LeftButton:
            return
        if (event.position() - self._press_position).manhattanLength() < QApplication.startDragDistance():
            return
        data = QMimeData()
        data.setData(MIME, self._pressed_id.encode())
        self._pressed_id = None
        drag = QDrag(self)
        drag.setMimeData(data)
        drag.exec(Qt.MoveAction)

    def mouseReleaseEvent(self, event):
        self._pressed_id = self._press_position = None
