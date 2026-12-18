from __future__ import annotations

import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from ..desktop import clamp_geometry, resize_edges, style_target
from ..desktop_styles import DESKTOP_APPEARANCES
from ..faces import WIDGET_FACES
from ..intrinsic_motion import desktop_motion
from ..material import material_tokens
from ..model import DESKTOP_SPECS as DESKTOP
from ..shadow import SHADOW, natural_size, thumbnail
from .faces import paint_face
from .layout import MIME
from .material_components import Spring, roles
from .preview import draw_bar, wallpaper
from .waveform import paint_wave


class DesktopCanvas(QWidget):
    selected = Signal(str)
    placed = Signal(str, int, int)
    stylePlaced = Signal(str, str, int, int)
    geometryChanged = Signal(str, int, int, int, int)
    geometryPreview = Signal(str, int, int, int, int)
    removed = Signal(str)

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.live_frame = None
        self.selection = None
        self.snap = True
        self.regions = []
        self.screen_rect = QRectF()
        self.scale = 1.0
        self._pressed = None
        self._draft = None
        self.motion_phase=0.
        self.held_phase=0.
        self.phase_offsets={}
        self.motion_started=time.monotonic()-2
        self.hover_key=None
        self.hover_motion=Spring(self)
        self.hover_motion.changed.connect(lambda _:self.update())
        self.motion_timer=QTimer(self)
        self.motion_timer.setInterval(33)
        self.motion_timer.timeout.connect(self.animate)
        self.setMinimumSize(380, 300)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setToolTip("Drag a card to move it. Drag any edge or corner to resize. Arrow keys nudge; Delete disables.")

    def showEvent(self,event):
        self.replay_motion()
        super().showEvent(event)

    def hideEvent(self,event):
        self.motion_timer.stop()
        super().hideEvent(event)

    def replay_motion(self):
        self.motion_started=time.monotonic()
        self.animate()

    def animate(self):
        enabled=(self.isVisible() and self.project.shellMode != "Caelestia"
                 and self.project.motion!="Off" and self.project.materialMotion>0)
        self.motion_phase=time.monotonic()-self.motion_started if enabled else 0
        if enabled and not self.motion_timer.isActive():
            self.motion_timer.start()
        elif not enabled:
            self.motion_timer.stop()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor(roles(self)["surface"]))
        gutter = .25 if self.project.desktopAllowOverflow else 0
        self.scale = min((self.width() - 32) / (self.project.desktopWidth*(1+2*gutter)),
                         (self.height() - 64) / (self.project.desktopHeight*(1+2*gutter)))
        width, height = self.project.desktopWidth * self.scale, self.project.desktopHeight * self.scale
        self.screen_rect = QRectF((self.width() - width) / 2, (self.height() - height) / 2, width, height)
        live = self.project.shellMode == "Caelestia"
        ready = (live and self.live_frame is not None
                 and self.live_frame.width() == self.project.desktopWidth
                 and self.live_frame.height() == self.project.desktopHeight)
        if ready:
            p.drawImage(self.screen_rect, self.live_frame)
        elif live:
            p.fillRect(self.screen_rect, QColor(roles(self)["surfaceContainerLow"]))
            p.setPen(QColor(roles(self)["onSurfaceVariant"]))
            p.drawText(self.screen_rect.adjusted(20,20,-20,-20), Qt.AlignCenter | Qt.TextWordWrap,
                       "Loading the real Caelestia desktop…\nBar, wallpaper and widgets render here.\n"
                       "If stopped, start Live preview. No separate window is opened.")
        else:
            wallpaper(p, self.screen_rect, self.project.colors, 10)
        p.setPen(QPen(QColor(roles(self)["outlineVariant"]), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(self.screen_rect, 10, 10)
        p.save()
        p.setClipRect(QRectF(8,28,self.width()-16,self.height()-56) if gutter else self.screen_rect)
        if self.snap and self._pressed:
            p.setPen(QColor(roles(self)["outline"]))
            for x in range(0, self.project.desktopWidth, 80):
                for y in range(0, self.project.desktopHeight, 80):
                    p.drawPoint(self.map_point(x, y))
        inset, h = self.project.margin * self.scale, self.project.height * self.scale
        bar_y = self.screen_rect.top() + inset if self.project.position == "top" else self.screen_rect.bottom() - inset - h
        if self.project.shellMode != "Caelestia":
            draw_bar(p, QRectF(self.screen_rect.left() + inset, bar_y, width - inset * 2, h), self.project, scale=self.scale,phase=self.motion_phase)
        self.regions = []
        cards = [w for w in self.project.desktopWidgets if w.enabled]
        for card in cards:
            geometry = self._draft if self._pressed and self._pressed[0] == card.key and self._draft else (card.x, card.y, card.width, card.height)
            rect = QRectF(self.map_point(*geometry[:2]), self.map_point(geometry[0] + geometry[2], geometry[1] + geometry[3]))
            self.regions.append((rect, card.key))
            if not live:
                self.paint_card(p, card, rect)
            elif card.key == self.selection or self._pressed and self._pressed[0] == card.key:
                # The actual scene supplies ALL widget pixels. The editor adds
                # placement chrome only, never a second illustrated widget.
                p.setPen(QPen(QColor(self.project.colors["accent"]), 2, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawRect(rect.adjusted(1,1,-1,-1))
                for corner in (rect.topLeft(), rect.topRight(), rect.bottomLeft(), rect.bottomRight()):
                    p.fillRect(QRectF(corner.x()-3,corner.y()-3,6,6), QColor(self.project.colors["accent"]))
        if not cards and not live:
            p.setPen(QColor("#b7c8be"))
            font = QFont("Roboto Flex")
            font.setPixelSize(17)
            p.setFont(font)
            p.drawText(self.screen_rect, Qt.AlignCenter, "Drop desktop widgets here")
        p.restore()
        p.setPen(QColor(roles(self)["onSurfaceVariant"]))
        font = QFont("Roboto Flex")
        font.setPixelSize(10)
        p.setFont(font)
        p.drawText(QRectF(16, 5, self.width() - 32, 20), Qt.AlignVCenter,
                    f"{'CAELESTIA DESKTOP' if self.project.shellMode == 'Caelestia' else 'DESKTOP'}  ·  {self.project.desktopWidth} × {self.project.desktopHeight} logical px")
        p.drawText(QRectF(8, self.height() - 26, self.width() - 16, 20), Qt.AlignCenter,
                     "Real Caelestia scene · Drag widgets to place · Drag edges to resize" if live else
                     "Drag beyond monitor edges · exact signed coordinates in Properties" if gutter else
                     "DarkShadow’s Shell · sample captures · use Live preview for original motion" if any(c.id in SHADOW for c in cards) else
                      "Animated illustration · sample data · drag/resize to edit · Live preview uses Quickshell")
        p.end()

    def map_point(self, x, y):
        return QPointF(self.screen_rect.left() + x * self.scale, self.screen_rect.top() + y * self.scale)

    def world_point(self, point):
        return QPointF((point.x() - self.screen_rect.left()) / self.scale,
                       (point.y() - self.screen_rect.top()) / self.scale)

    def paint_card(self, p, card, rect):
        selected = card.key == self.selection
        p.save()
        p.setClipRect(rect)
        colors = self.project.colors
        if card.id in SHADOW:
            # Captures of the original QML; no hover, spring or Pulse pass.
            image = QPixmap(str(thumbnail(card.id, card.props.get("variant", ""))))
            p.save()
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.setOpacity(card.props["opacity"]/100)
            if card.id == "dssVisualizer" and card.props["variant"] != "orb":
                edge = card.props["edge"]
                p.translate(rect.center())
                if edge == "top":
                    p.scale(1, -1)
                elif edge in ("left", "right"):
                    p.rotate(90 if edge == "left" else -90)
                w, h = rect.width(), rect.height()
                if edge in ("left", "right"):
                    w, h = h, w
                p.drawPixmap(QRectF(-w/2, -h/2, w, h), image, QRectF(image.rect()))
            else:
                w, h = natural_size(card)
                scale = min(rect.width()/w, rect.height()/h)
                target = QRectF(rect.x(), rect.y(), w*scale, h*scale)
                if card.id == "dssVisualizer":
                    target.moveCenter(rect.center())
                p.drawPixmap(target, image, QRectF(image.rect()))
            p.restore()
        elif card.id!="visualizer":
            progress=1.
            if self.motion_timer.isActive() and desktop_motion(self.project,card.id):
                index=next((i for i,w in enumerate(self.project.desktopWidgets) if w.key==card.key),0)
                elapsed=max(0,self.motion_phase-index*.035)
                progress=1-math.exp(-7*elapsed)*math.cos(10*elapsed)
            p.translate(rect.center())
            grow=.85+.15*progress
            hover=self.hover_motion.value if self.hover_key==card.key and self.project.motion!="Off" and self.project.materialMotion else 0
            p.scale(grow,grow)
            p.translate(-rect.center())
            p.setOpacity(min(1,max(0,progress)))
            phase=self.held_phase if self._pressed and self._pressed[0]==card.key else self.motion_phase
            paint_face(p,card,rect,colors,self.scale,self.project,phase=phase-self.phase_offsets.get(card.key,0),hover=hover)
        else:
            preset = DESKTOP_APPEARANCES.get(card.appearance)
            wave = WIDGET_FACES["visualizer"].get(card.appearance)
            tokens=material_tokens(self.project,seed=colors["accent"] if card.props["useThemeColors"] else None)
            color = QColor(card.props["color"] or tokens["primary"])
            color.setAlphaF(color.alphaF()*(.6+.4*preset["opacity"]/100 if preset else 1))
            stroke = (card.props["lineWidth"]*(preset["weight"]/600 if preset else 1)
                      + (preset["borderWidth"]*.12 if preset else 0))*self.scale
            p.setBrush(Qt.NoBrush)
            shape = card.props["waveShape"].lower() if card.props["waveShape"]!="Preset" else wave["wave"] if wave else card.style if card.style!="classic" else "silk"
            options=card.props
            if not options["color"] and not options["secondaryColor"]:
                options=options|{"secondaryColor":tokens["tertiary"]}
            paint_wave(p, rect, shape, color, stroke, options["sensitivity"]/100,options)
        if selected:
            edge = QColor(colors["accent"])
            edge.setAlphaF(.65)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(edge, 1, Qt.DashLine))
            p.drawRect(rect.adjusted(.5,.5,-.5,-.5))
        p.restore()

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
        card = next(w for w in self.project.desktopWidgets if w.key == key)
        if card.locked:
            return
        resize = self.resize_edges_at(rect, event.position())
        self.held_phase=self.motion_phase
        self._pressed = (key, self.world_point(event.position()), (card.x, card.y, card.width, card.height), resize)
        self._draft = self._pressed[2]
        self.update()

    def mouseMoveEvent(self, event):
        if not self._pressed:
            hit = self.card_at(event.position())
            key=hit[1] if hit else None
            if key!=self.hover_key:
                self.hover_key=key
                self.hover_motion.to(1 if key else 0,self.project.motion!="Off")
            edges = self.resize_edges_at(hit[0], event.position()) if hit else ""
            locked = hit and next(w for w in self.project.desktopWidgets if w.key == hit[1]).locked
            cursor = Qt.ArrowCursor if locked else Qt.SizeFDiagCursor if edges in ("lt","rb") else Qt.SizeBDiagCursor if len(edges)==2 else Qt.SizeHorCursor if edges in ("l","r") else Qt.SizeVerCursor if edges else Qt.ArrowCursor
            self.setCursor(cursor)
            return
        key, start, original, resize = self._pressed
        delta = self.world_point(event.position()) - start
        card = next(w for w in self.project.desktopWidgets if w.key == key)
        x, y, width, height = original
        if resize:
            self._draft = resize_edges(self.project, card, original, delta.x(), delta.y(), resize,
                                       self.project.desktopGridSize if self.snap else 0)
        else:
            x, y = x + delta.x(), y + delta.y()
            self._draft = clamp_geometry(self.project, card, x, y, width, height, self.project.desktopGridSize if self.snap else 0)
        if self.project.shellMode == "Caelestia":
            self.geometryPreview.emit(key,*self._draft)
        self.update()

    def resize_edges_at(self, rect, point):
        hit = max(6, self.project.resizeHandleSize*self.scale)
        return (("l" if point.x()-rect.left() < hit else "r" if rect.right()-point.x() < hit else "")
                + ("t" if point.y()-rect.top() < hit else "b" if rect.bottom()-point.y() < hit else ""))

    def mouseReleaseEvent(self, event):
        if self._pressed and self._draft:
            key = self._pressed[0]
            self.phase_offsets[key]=self.phase_offsets.get(key,0)+self.motion_phase-self.held_phase
            geometry = self._draft
            self._pressed = self._draft = None
            self.geometryChanged.emit(key, *geometry)
        self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            if self._pressed and self.project.shellMode == "Caelestia":
                key, _start, original, _resize = self._pressed
                self.geometryPreview.emit(key,*original)
            self._pressed = self._draft = None
            self.update()
            return
        card = next((w for w in self.project.desktopWidgets if w.key == self.selection and w.enabled), None)
        if card is None:
            return
        if event.key() == Qt.Key_Delete:
            self.removed.emit(card.key)
            return
        if card.locked:
            return
        delta = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0), Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1)}.get(event.key())
        if delta:
            step = (self.project.desktopGridSize if self.snap else 1) * (10 if event.modifiers() & Qt.ShiftModifier else 1)
            geometry = clamp_geometry(self.project, card, card.x + delta[0] * step, card.y + delta[1] * step, card.width, card.height)
            self.geometryChanged.emit(card.key, *geometry)
            event.accept()

    def dragEnterEvent(self, event):
        # Import lazily: the folder browser uses this canvas to paint thumbnails.
        from .desktop_library import STYLE_MIME, decode_style
        if event.mimeData().hasFormat(STYLE_MIME):
            event.acceptProposedAction() if decode_style(event.mimeData()) else event.ignore()
            return
        key = bytes(event.mimeData().data(MIME)).decode(errors="replace")
        if key in DESKTOP:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        from .desktop_library import STYLE_MIME, decode_style
        if event.mimeData().hasFormat(STYLE_MIME):
            choice = decode_style(event.mimeData())
            if choice and (self.screen_rect.contains(event.position()) or self.project.desktopAllowOverflow):
                key, style = choice
                point = self.world_point(event.position())
                card = style_target(self.project,key,self.selection)
                width, height = (card.width, card.height) if card else (DESKTOP[key]["width"], DESKTOP[key]["height"])
                self.stylePlaced.emit(key, style, round(point.x() - width / 2), round(point.y() - height / 2))
                event.acceptProposedAction()
            else:
                event.ignore()
            return
        key = bytes(event.mimeData().data(MIME)).decode(errors="replace")
        if key not in DESKTOP or not (self.screen_rect.contains(event.position()) or self.project.desktopAllowOverflow):
            event.ignore()
            return
        point = self.world_point(event.position())
        card = style_target(self.project,key,self.selection)
        width, height = (card.width, card.height) if card else (DESKTOP[key]["width"], DESKTOP[key]["height"])
        self.placed.emit(key, round(point.x() - width / 2), round(point.y() - height / 2))
        event.acceptProposedAction()

