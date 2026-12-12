from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..desktop import clamp_geometry
from ..model import DESKTOP, WIDGETS
from .icons import draw_icon
from .layout import MIME
from .preview import blend, draw_bar, sample_text, wallpaper, widget_font


class DesktopCanvas(QWidget):
    selected = Signal(str)
    placed = Signal(str, int, int)
    geometryChanged = Signal(str, int, int, int, int)
    removed = Signal(str)

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.selection = None
        self.snap = True
        self.regions = []
        self.screen_rect = QRectF()
        self.scale = 1.0
        self._pressed = None
        self._draft = None
        self.setMinimumSize(380, 300)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setToolTip("Drag a card to move it. Drag the bottom-right corner to resize. Arrow keys nudge; Delete disables.")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#121518"))
        self.scale = min((self.width() - 32) / self.project.desktopWidth,
                         (self.height() - 64) / self.project.desktopHeight)
        width, height = self.project.desktopWidth * self.scale, self.project.desktopHeight * self.scale
        self.screen_rect = QRectF((self.width() - width) / 2, (self.height() - height) / 2, width, height)
        wallpaper(p, self.screen_rect, self.project.colors, 10)
        p.setPen(QPen(QColor("#344039"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(self.screen_rect, 10, 10)
        p.save()
        p.setClipRect(self.screen_rect)
        if self.snap and self._pressed:
            p.setPen(QColor("#40544c"))
            for x in range(0, self.project.desktopWidth, 80):
                for y in range(0, self.project.desktopHeight, 80):
                    p.drawPoint(self.map_point(x, y))
        inset, h = self.project.margin * self.scale, self.project.height * self.scale
        bar_y = self.screen_rect.top() + inset if self.project.position == "top" else self.screen_rect.bottom() - inset - h
        draw_bar(p, QRectF(self.screen_rect.left() + inset, bar_y, width - inset * 2, h), self.project, scale=self.scale)
        self.regions = []
        cards = [w for w in self.project.desktopWidgets if w.enabled]
        for card in cards:
            geometry = self._draft if self._pressed and self._pressed[0] == card.id and self._draft else (card.x, card.y, card.width, card.height)
            rect = QRectF(self.map_point(*geometry[:2]), self.map_point(geometry[0] + geometry[2], geometry[1] + geometry[3]))
            self.regions.append((rect, card.id))
            self.paint_card(p, card, rect)
        if not cards:
            p.setPen(QColor("#b7c8be"))
            font = QFont("Sans Serif")
            font.setPixelSize(17)
            p.setFont(font)
            p.drawText(self.screen_rect, Qt.AlignCenter, "Drop desktop widgets here")
        p.restore()
        p.setPen(QColor("#87948e"))
        font = QFont("Sans Serif")
        font.setPixelSize(10)
        p.setFont(font)
        p.drawText(QRectF(16, 5, self.width() - 32, 20), Qt.AlignVCenter,
                   f"DESKTOP  ·  {self.project.desktopWidth} × {self.project.desktopHeight} logical px")
        p.drawText(QRectF(8, self.height() - 26, self.width() - 16, 20), Qt.AlignCenter,
                   "Drag to move · corner to resize · arrows to nudge · samples, not live data")
        p.end()

    def map_point(self, x, y):
        return QPointF(self.screen_rect.left() + x * self.scale, self.screen_rect.top() + y * self.scale)

    def world_point(self, point):
        return QPointF((point.x() - self.screen_rect.left()) / self.scale,
                       (point.y() - self.screen_rect.top()) / self.scale)

    def paint_card(self, p, card, rect):
        selected = card.id == self.selection
        p.save()
        p.setClipRect(rect)
        colors = self.project.colors
        light = QColor(colors["background"]).lightnessF() > 0.6
        background = QColor(card.backgroundColor) if card.backgroundColor else blend(colors["background"], colors["accent"], 0.025 if light else 0.065)
        inset = blend(background, "#ffffff" if light else "#000000", 0.48 if light else 0.15)
        tint = blend(background, colors["accent"], 0.18)
        alpha = min(0.78, self.project.desktopOpacity / 100) if self.project.desktopStyle == "Glass" else 0.06 if self.project.desktopStyle == "Outline" else self.project.desktopOpacity / 100
        if card.cardOpacity >= 0:
            alpha = card.cardOpacity / 100
        background.setAlphaF(background.alphaF() * alpha)
        p.setBrush(background)
        border = QColor(card.borderColor) if card.borderColor else QColor(colors["muted"]) if self.project.desktopStyle == "Outline" else blend(background, colors["foreground"], 0.12)
        border_width = (card.cardBorderWidth if card.cardBorderWidth >= 0 else 1) * self.scale
        p.setPen(QPen(QColor(colors["accent"]), 1.3) if selected else QPen(border, border_width) if border_width else Qt.NoPen)
        radius = (card.cornerRadius if card.cornerRadius >= 0 else self.project.desktopRadius) * self.scale
        p.drawRoundedRect(rect.adjusted(0.7, 0.7, -0.7, -0.7), radius, radius)
        size = 15 * self.scale
        margin = 24 * self.scale
        header_height = 64 * self.scale
        badge = QRectF(rect.x() + 22 * self.scale, rect.y() + (header_height - 30 * self.scale) / 2, 30 * self.scale, 30 * self.scale)
        p.setPen(Qt.NoPen)
        p.setBrush(tint)
        if card.props["showIcon"]:
            p.drawRoundedRect(badge, 11 * self.scale, 11 * self.scale)
            draw_icon(p, card.id, QRectF(badge.center().x() - size / 2, badge.center().y() - size / 2, size, size), colors["accent"])
        font = QFont(card.props["fontFamily"] or self.project.font)
        font.setPixelSize(max(6, round(14 * self.scale)))
        font.setWeight(QFont.DemiBold)
        p.setFont(font)
        p.setPen(QColor(self.project.colors["foreground"]))
        title = {"resources": "System", "media": "Now playing", "notes": "Notes", "lyrics": "Lyrics", "focus": "Focus"}.get(card.id, WIDGETS[card.id]["label"])
        title_rect = QRectF(rect.x() + (63 if card.props["showIcon"] else 24) * self.scale, rect.y(), max(0, rect.width() - 115 * self.scale), header_height)
        p.drawText(title_rect, Qt.AlignVCenter, p.fontMetrics().elidedText(title, Qt.ElideRight, int(title_rect.width())))
        if selected or card.locked:
            draw_icon(p, "lock" if card.locked else "unlock", QRectF(rect.right() - 39 * self.scale, rect.y() + 24 * self.scale, 15 * self.scale, 15 * self.scale), colors["muted"])
        body = rect.adjusted(margin, header_height, -margin, -margin)
        p.setClipRect(body)
        font = widget_font(self.project, card, self.scale, QFont.DemiBold)
        self._card_font = QFont(font)
        text_size = card.props["fontSize"] or self.project.fontSize
        p.setFont(font)
        p.setPen(QColor(card.props["color"] or self.project.colors["foreground"]))
        if card.id == "clock":
            alignment = {"left": Qt.AlignLeft, "center": Qt.AlignHCenter, "right": Qt.AlignRight}[card.props["alignment"]]
            font.setPixelSize(max(3, round(min(text_size, body.height() / self.scale - 34) * self.scale)))
            if card.props["textStyle"] == "Default":
                font.setWeight(QFont.Bold)
            p.setFont(font)
            text = sample_text(card)
            measured = p.fontMetrics().horizontalAdvance(text)
            x = body.x() if alignment == Qt.AlignLeft else body.right() - measured if alignment == Qt.AlignRight else body.center().x() - measured / 2
            time_y = body.y() + max(0, (body.height() - font.pixelSize() - 20 * self.scale) / 2)
            if card.props["format"] == "HH:mm":
                p.setPen(QColor(card.props["color"] or colors["accent"]))
                p.drawText(QRectF(x, time_y, measured, font.pixelSize() + 8), Qt.AlignLeft, "12")
                advance = p.fontMetrics().horizontalAdvance("12")
                p.setPen(QColor(card.props["color"] or colors["foreground"]))
                p.drawText(QRectF(x + advance, time_y, measured, font.pixelSize() + 8), Qt.AlignLeft, ":48")
            else:
                p.drawText(QRectF(x, time_y, measured, font.pixelSize() + 8), Qt.AlignLeft, text)
            self.small_text(p, QRectF(body.x(), time_y + font.pixelSize() + 9 * self.scale, body.width(), 18 * self.scale), "Friday, 11 December", alignment=alignment)
        elif card.id == "notes":
            if card.props["textStyle"] == "Default":
                font.setWeight(QFont.Normal)
            p.setFont(font)
            p.drawText(body, Qt.TextWordWrap, card.props["initialText"] or "A thought worth keeping…")
            self.small_text(p, QRectF(body.x(), body.bottom() - 24 * self.scale, body.width() * 0.6, 24 * self.scale), "Saved on this device")
            self.paint_pill(p, QRectF(body.right() - 84 * self.scale, body.bottom() - 34 * self.scale, 84 * self.scale, 34 * self.scale), "Save note", colors["accent"], colors["background"])
        elif card.id == "todos":
            tasks = [t.strip() for t in card.props["initialTasks"].splitlines() if t.strip()] or ["Add your first task…"]
            self.small_text(p, QRectF(body.x(), body.y(), body.width(), 22 * self.scale), f"{len(tasks)} things left to do")
            for index, text in enumerate(tasks[:max(1, int((body.height() / self.scale - 104) // 47))]):
                row = QRectF(body.x(), body.y() + (32 + index * 47) * self.scale, body.width(), 42 * self.scale)
                p.setPen(Qt.NoPen)
                p.setBrush(inset)
                p.drawRoundedRect(row, 12 * self.scale, 12 * self.scale)
                p.setPen(QPen(QColor(colors["muted"]), 0.7))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(QRectF(row.x() + 12 * self.scale, row.y() + 11 * self.scale, 19 * self.scale, 19 * self.scale), 6 * self.scale, 6 * self.scale)
                self.small_text(p, row.adjusted(43 * self.scale, 0, -12 * self.scale, 0), text, foreground=True)
            field = QRectF(body.x(), body.bottom() - 85 * self.scale, body.width(), 38 * self.scale)
            p.setBrush(inset)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(field, 12 * self.scale, 12 * self.scale)
            self.small_text(p, field.adjusted(12 * self.scale, 8 * self.scale, 0, 0), "+ Add a task, press Enter")
            self.paint_pill(p, QRectF(body.right() - 84 * self.scale, body.bottom() - 34 * self.scale, 84 * self.scale, 34 * self.scale), "Save tasks", colors["accent"], colors["background"])
        elif card.id == "calendar":
            self.small_text(p, QRectF(body.x(), body.y(), body.width(), 30 * self.scale), "December 2026", foreground=True)
            cell_width = body.width() / 7
            for index, name in enumerate(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")):
                self.small_text(p, QRectF(body.x() + index * cell_width, body.y() + 46 * self.scale, cell_width, 24 * self.scale), name, alignment=Qt.AlignHCenter)
            for day in range(1, 32):
                index = day  # December 2026 starts on Tuesday.
                cell = QRectF(body.x() + index % 7 * cell_width, body.y() + (78 + index // 7 * 36) * self.scale,
                              cell_width - 3 * self.scale, 32 * self.scale)
                if day == 11:
                    self.paint_pill(p, cell, str(day), colors["accent"], colors["background"])
                else:
                    self.small_text(p, cell, str(day), foreground=True, alignment=Qt.AlignHCenter)
            self.paint_pill(p, QRectF(body.x(), body.bottom() - 34 * self.scale, 63 * self.scale, 34 * self.scale), "Today", colors["accent"], colors["background"])
        elif card.id == "media":
            art = QRectF(body.x(), body.y(), 62 * self.scale, 62 * self.scale)
            p.setBrush(tint)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(art, 16 * self.scale, 16 * self.scale)
            draw_icon(p, "media", art.adjusted(18 * self.scale, 18 * self.scale, -18 * self.scale, -18 * self.scale), colors["accent"])
            self.small_text(p, QRectF(art.right() + 14 * self.scale, body.y() + 6 * self.scale, body.width() - 76 * self.scale, 24 * self.scale), "Nothing playing", foreground=True)
            self.small_text(p, QRectF(art.right() + 14 * self.scale, body.y() + 35 * self.scale, body.width() - 76 * self.scale, 24 * self.scale), "Your music belongs here")
            p.setBrush(tint)
            p.drawRoundedRect(QRectF(body.x(), body.y() + 78 * self.scale, body.width(), 3 * self.scale), 2, 2)
            for index, glyph in enumerate(("previous", "play", "next")):
                control = QRectF(body.center().x() + (index - 1) * 55 * self.scale - 21 * self.scale,
                                 body.y() + 95 * self.scale, 42 * self.scale, 42 * self.scale)
                if glyph == "play":
                    p.setBrush(QColor(colors["accent"]))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(control)
                draw_icon(p, glyph, control.adjusted(12 * self.scale, 12 * self.scale, -12 * self.scale, -12 * self.scale),
                          colors["background"] if glyph == "play" else colors["muted"])
        elif card.id == "focus":
            font.setPixelSize(max(3, round(text_size * self.scale)))
            p.setFont(font)
            p.setPen(QColor(card.props["color"] or colors["accent"]))
            p.drawText(QRectF(body.x(), body.y(), body.width(), 58 * self.scale), Qt.AlignHCenter, f"{card.props.get('workMinutes', 25)}:00")
            self.small_text(p, QRectF(body.x(), body.y() + 64 * self.scale, body.width(), 24 * self.scale), "A moment to find your focus.", alignment=Qt.AlignHCenter)
            control = QRectF(body.center().x() - 38 * self.scale, body.y() + 100 * self.scale, 42 * self.scale, 42 * self.scale)
            p.setBrush(QColor(colors["accent"]))
            p.setPen(Qt.NoPen)
            p.drawEllipse(control)
            draw_icon(p, "play", control.adjusted(12 * self.scale, 12 * self.scale, -12 * self.scale, -12 * self.scale), colors["background"])
            draw_icon(p, "reset", control.translated(52 * self.scale, 0).adjusted(12 * self.scale, 12 * self.scale, -12 * self.scale, -12 * self.scale), colors["foreground"])
        elif card.id == "resources":
            for index, (label, text, fraction) in enumerate((("CPU", "8%", 0.08), ("MEMORY", "42%", 0.42))):
                tile = QRectF(body.x() + index * (body.width() + 12 * self.scale) / 2, body.y(), (body.width() - 12 * self.scale) / 2, 96 * self.scale)
                p.setBrush(inset)
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(tile, 18 * self.scale, 18 * self.scale)
                self.small_text(p, tile.adjusted(14 * self.scale, 10 * self.scale, 0, 0), label)
                font.setPixelSize(max(8, round(text_size * self.scale)))
                p.setFont(font)
                p.setPen(QColor(card.props["color"] or colors["foreground"]))
                p.drawText(tile.adjusted(14 * self.scale, 33 * self.scale, 0, 0), Qt.AlignTop, text)
                track = QRectF(tile.x() + 14 * self.scale, tile.bottom() - 18 * self.scale, tile.width() - 28 * self.scale, 4 * self.scale)
                p.setBrush(tint)
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(track, 2, 2)
                track.setWidth(track.width() * fraction)
                p.setBrush(QColor(colors["accent"]))
                p.drawRoundedRect(track, 2, 2)
            self.small_text(p, QRectF(body.x(), body.y() + 110 * self.scale, body.width(), 20 * self.scale), "Download                      12 KB/s")
        else:
            text = {"media": "Now playing", "lyrics": "Your favorite line…", "weather": "18°C" if card.props.get("location") else "Set location",
                    "battery": "82%", "storage": "42%", "focus": f"{card.props.get('workMinutes', 25)}:00"}[card.id]
            p.drawText(body, Qt.TextWordWrap, text)
            caption = {"media": "Previous    Play    Next", "lyrics": "Local LRC or opt-in LRCLIB", "weather": card.props.get("location") or "No automatic location lookup",
                       "battery": "Battery charge", "storage": "Used space", "focus": "Start / pause       Reset"}[card.id]
            self.small_text(p, QRectF(body.x(), body.bottom() - 32 * self.scale, body.width(), 32 * self.scale), caption)
        p.setClipping(False)
        if selected and not card.locked:
            p.setPen(QPen(QColor(self.project.colors["accent"]), 1.5))
            p.drawLine(rect.bottomRight() - QPointF(12, 3), rect.bottomRight() - QPointF(3, 12))
            p.drawLine(rect.bottomRight() - QPointF(7, 3), rect.bottomRight() - QPointF(3, 7))
        p.restore()

    def paint_pill(self, p, rect, text, background, foreground):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(background))
        p.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        p.setPen(QColor(foreground))
        font = QFont(self._card_font)
        font.setPixelSize(max(6, round(12 * self.scale)))
        p.setFont(font)
        p.drawText(rect, Qt.AlignCenter, text)

    def small_text(self, p, rect, text, foreground=False, alignment=Qt.AlignLeft):
        font = QFont(self._card_font)
        font.setPixelSize(max(6, round(13 * self.scale)))
        p.setFont(font)
        p.setPen(QColor(self.project.colors["foreground" if foreground else "muted"]))
        p.drawText(rect, Qt.TextWordWrap | alignment, text)

    def card_at(self, position):
        return next(((rect, key) for rect, key in reversed(self.regions) if rect.contains(position)), None)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        self.setFocus()
        hit = self.card_at(event.position())
        if not hit:
            return
        rect, key = hit
        self.selection = key
        self.selected.emit(key)
        card = next(w for w in self.project.desktopWidgets if w.id == key)
        if card.locked:
            return
        resize = event.position().x() >= rect.right() - 14 and event.position().y() >= rect.bottom() - 14
        self._pressed = (key, self.world_point(event.position()), (card.x, card.y, card.width, card.height), resize)
        self._draft = self._pressed[2]
        self.update()

    def mouseMoveEvent(self, event):
        if not self._pressed:
            return
        key, start, original, resize = self._pressed
        delta = self.world_point(event.position()) - start
        card = next(w for w in self.project.desktopWidgets if w.id == key)
        x, y, width, height = original
        if resize:
            width, height = width + delta.x(), height + delta.y()
        else:
            x, y = x + delta.x(), y + delta.y()
        self._draft = clamp_geometry(self.project, card, x, y, width, height, 16 if self.snap else 0)
        self.update()

    def mouseReleaseEvent(self, event):
        if self._pressed and self._draft:
            key = self._pressed[0]
            geometry = self._draft
            self._pressed = self._draft = None
            self.geometryChanged.emit(key, *geometry)
        self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._pressed = self._draft = None
            self.update()
            return
        card = next((w for w in self.project.desktopWidgets if w.id == self.selection and w.enabled), None)
        if card is None:
            return
        if event.key() == Qt.Key_Delete:
            self.removed.emit(card.id)
            return
        if card.locked:
            return
        delta = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0), Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1)}.get(event.key())
        if delta:
            step = (16 if self.snap else 1) * (10 if event.modifiers() & Qt.ShiftModifier else 1)
            geometry = clamp_geometry(self.project, card, card.x + delta[0] * step, card.y + delta[1] * step, card.width, card.height)
            self.geometryChanged.emit(card.id, *geometry)
            event.accept()

    def dragEnterEvent(self, event):
        key = bytes(event.mimeData().data(MIME)).decode(errors="replace")
        if key in DESKTOP:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        key = bytes(event.mimeData().data(MIME)).decode(errors="replace")
        if key not in DESKTOP or not self.screen_rect.contains(event.position()):
            event.ignore()
            return
        point = self.world_point(event.position())
        self.placed.emit(key, round(point.x() - DESKTOP[key]["width"] / 2), round(point.y() - DESKTOP[key]["height"] / 2))
        event.acceptProposedAction()
