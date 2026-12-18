from __future__ import annotations

import copy
import time

from PySide6.QtCore import QEvent, QMimeData, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QListWidget,
    QStyle,
    QStyledItemDelegate,
    QWidget,
)

from ..bar_design import BAR_PRESET_ORDER, MATERIAL_BAR_PRESETS
from ..intrinsic_motion import bar_moving
from ..material import apply_material_bar, material_bar_values
from ..model import WIDGETS
from .icons import draw_icon
from .material_components import roles
from .preview import bar_bounds, draw_bar, wallpaper

MIME = "application/x-qsgen-widget"


class BarPresetDelegate(QStyledItemDelegate):
    """Draw the user's own widget layout without editing the project on hover."""

    def sizeHint(self, option, index):
        return QSize(400, 48 if index.row() else 32)

    def paint(self, painter, option, index):
        name = index.data()
        if name not in MATERIAL_BAR_PRESETS:
            super().paint(painter, option, index)
            return
        picker = self.parent()
        project = copy.copy(picker.window().project)
        apply_material_bar(project, name)
        colors = roles(picker)
        selected = option.state & (QStyle.State_Selected | QStyle.State_MouseOver)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(option.rect).adjusted(2, 1, -2, -1)
        if selected:
            painter.setBrush(QColor(colors["secondaryContainer"]))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(rect, 12, 12)
        painter.setPen(QColor(colors["onSecondaryContainer" if selected else "onSurface"]))
        font = QFont("Roboto Flex")
        font.setPixelSize(13)
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.drawText(rect.adjusted(10, 0, 0, -16), Qt.AlignVCenter, name)
        font.setPixelSize(11)
        font.setWeight(QFont.Normal)
        painter.setFont(font)
        painter.drawText(rect.adjusted(10, 16, 0, 0), Qt.AlignVCenter,
                         f"{project.barMaterialShape} · {project.height} px")
        inset = rect.adjusted(124, 3, -6, -3)
        wallpaper(painter, inset, project.colors, 8)
        scale = (inset.width()-12)/960
        h = project.height*scale
        draw_bar(painter, QRectF(inset.x()+6, inset.center().y()-h/2, inset.width()-12, h), project, scale=scale)
        painter.restore()


class BarPresetBox(QComboBox):
    def __init__(self):
        super().__init__()
        self.addItems(("Bar presets…", *BAR_PRESET_ORDER))
        self.setItemDelegate(BarPresetDelegate(self))
        self.setStyleSheet("QComboBox { combobox-popup: 0; }")
        self.setMaxVisibleItems(9)
        self.view().setMinimumWidth(432)
        self.textActivated.connect(self.choose)
        self.setToolTip("Preview each design with your widgets. Select a preset to change the bar, keeping widget order and overrides.")

    def choose(self, name):
        if name in MATERIAL_BAR_PRESETS:
            self.window().choose_material_bar(name)
        else:
            self.match(self.window().project)

    def match(self, project):
        self.setCurrentIndex(next((i for i, name in enumerate(BAR_PRESET_ORDER, 1)
                                   if all(getattr(project, k)==v for k,v in material_bar_values(name).items())), 0))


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
        colors=roles(self.parent())
        if selected or hovered:
            painter.setBrush(QColor(colors["secondaryContainer"] if selected else colors["surfaceContainerHigh"]))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(rect, 20, 20)
        widget_id = index.data(Qt.UserRole).partition("_")[0]
        schema = WIDGETS[widget_id]
        checked = index.data(Qt.CheckStateRole) in (Qt.Checked, Qt.Checked.value)
        size = 17 if self.compact else 19
        glyph = QRectF(rect.x() + 10, rect.center().y() - size / 2, size, size)
        painter.setBrush(QColor(colors["primaryContainer"]))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(glyph.adjusted(-5,-5,5,5),10,10)
        draw_icon(painter, widget_id, glyph, colors["onPrimaryContainer"])
        font = QFont("Roboto Flex")
        font.setPixelSize(12)
        font.setWeight(QFont.Medium)
        painter.setFont(font)
        painter.setPen(QColor(colors["onSurface"] if checked else colors["onSurfaceVariant"]))
        text_rect = QRectF(glyph.right() + 11, rect.y(), max(0, rect.width() - size - 57), rect.height())
        if not self.compact:
            text_rect.setHeight(24)
            text_rect.moveTop(rect.top() + 6)
        label = index.data(Qt.DisplayRole) if self.compact else schema["label"]
        title = painter.fontMetrics().elidedText(label, Qt.ElideRight, int(text_rect.width()))
        painter.drawText(text_rect, Qt.AlignVCenter, title)
        if not self.compact:
            font.setPixelSize(10)
            font.setWeight(QFont.Normal)
            painter.setFont(font)
            painter.setPen(QColor(colors["onSurfaceVariant"]))
            painter.drawText(text_rect.translated(0, 17), Qt.AlignVCenter, schema["category"])
        toggle = QRectF(rect.right() - 28, rect.center().y() - 5, 19, 10)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(colors["primary"] if checked else colors["outlineVariant"]))
        painter.drawRoundedRect(toggle, 5, 5)
        painter.setBrush(QColor(colors["onPrimary"] if checked else colors["outline"]))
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
        if widget_id not in WIDGETS and not any(widget_id==w.key for w in self.project.widgets):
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
        self.live_frame = None
        self.selection = None
        self.regions = []
        self.dragging = False
        self.overflow = False
        self._pressed_id = None
        self._press_position = None
        self.motion_phase=0.
        self._motion_started=time.monotonic()
        self.motion_timer=QTimer(self)
        self.motion_timer.setInterval(33)
        self.motion_timer.timeout.connect(self.animate)
        # A tall preview bar may reserve some of the editor's own output.
        self.setMinimumSize(380, 180)
        self.setAcceptDrops(True)
        self.setToolTip("Editor-width illustration. Live preview renders Quickshell on your actual monitor.")

    def showEvent(self,event):
        self.animate()
        super().showEvent(event)

    def hideEvent(self,event):
        self.motion_timer.stop()
        super().hideEvent(event)

    def animate(self):
        active=self.isVisible() and self.project.shellMode != "Caelestia" and bar_moving(self.project)
        self.motion_phase=time.monotonic()-self._motion_started if active else 0
        if active and not self.motion_timer.isActive():
            self.motion_timer.start()
        elif not active:
            self.motion_timer.stop()
        self.update()

    def paintEvent(self, event):
        active=self.isVisible() and self.project.shellMode != "Caelestia" and bar_moving(self.project)
        if active!=self.motion_timer.isActive():
            self.animate()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(roles(self)["surface"]))
        if self.project.shellMode == "Caelestia":
            self.regions, self.overflow = [], False
            area = QRectF(self.rect()).adjusted(16, 30, -16, -32)
            if self.live_frame is not None:
                ratio = self.live_frame.width()/self.live_frame.height()
                w = min(area.width(), area.height()*ratio)
                h = w/ratio
                p.drawImage(QRectF(area.center().x()-w/2, area.center().y()-h/2, w, h), self.live_frame)
            else:
                p.setPen(QColor(roles(self)["onSurfaceVariant"]))
                p.drawText(area, Qt.AlignCenter | Qt.TextWordWrap,
                           "Caelestia · original shell\nStart Live preview to see its real bar, drawers and desktop.")
            p.setPen(QColor(roles(self)["onSurfaceVariant"]))
            p.drawText(QRectF(8, self.height()-26, self.width()-16, 20), Qt.AlignCenter,
                       "Real offscreen Caelestia scene · place widgets in Desktop · taskbar editing is locked")
            p.end()
            return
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
        bounds = QRectF(screen.left() + inset, y, max(0, screen.width() - inset * 2), bar_height)
        self.bar_rect = bar_bounds(bounds,self.project)
        self.regions, self.overflow = draw_bar(p, bounds, self.project, self.selection, scale,phase=self.motion_phase)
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
        if (widget_id not in WIDGETS and not any(widget_id==w.key for w in self.project.widgets)
                or not hasattr(self, "bar_rect") or not self.bar_rect.adjusted(0, -12, 0, 12).contains(event.position())):
            event.ignore()
            return
        x = event.position().x() - self.bar_rect.left()
        zone = ("left", "center", "right")[max(0, min(2, int(x / max(1, self.bar_rect.width() / 3))))]
        peers = [w for w in self.project.widgets if w.zone == zone]
        index = 999
        for rect, key in self.regions:
            peer = next((w for w in peers if w.key == key), None)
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
