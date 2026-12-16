"""Material editor primitives with interruptible spatial/effects springs."""
import math
import time
from importlib.resources import files

from PySide6.QtCore import QObject, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QPushButton, QWidget

from ..material import material_tokens
from ..model import Project

DEFAULT_ROLES=material_tokens(Project())
_font_loaded=False


def load_typeface():
    global _font_loaded
    if not _font_loaded:
        QFontDatabase.addApplicationFont(str(files("qsgen").joinpath("assets/RobotoFlex.ttf")))
        _font_loaded=True
    return "Roboto Flex"


def roles(widget):
    return getattr(widget.window(),"_materialRoles",DEFAULT_ROLES)


def motion(widget):
    project=getattr(widget.window(),"project",None)
    return project is None or project.motion!="Off" and project.materialMotion>0


class Spring(QObject):
    changed=Signal(float)

    def __init__(self,parent,*,effects=False):
        super().__init__(parent)
        self.value=0.
        self.target=0.
        self.velocity=0.
        self.effects=effects
        self.previous=time.monotonic()
        self.timer=QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.advance)

    def to(self,value,animated=True):
        self.target=float(value)
        if not animated:
            self.value=self.target
            self.velocity=0
            self.timer.stop()
            self.changed.emit(self.value)
            return
        self.previous=time.monotonic()
        self.timer.start()

    def advance(self):
        now=time.monotonic()
        dt=min(.032,max(.001,now-self.previous))
        self.previous=now
        stiffness=360 if self.effects else 260
        damping=38 if self.effects else 23
        self.velocity+=(stiffness*(self.target-self.value)-damping*self.velocity)*dt
        self.value+=self.velocity*dt
        if self.effects:
            self.value=max(0,min(1,self.value))
        if abs(self.target-self.value)<.001 and abs(self.velocity)<.01:
            self.value=self.target
            self.velocity=0
            self.timer.stop()
        self.changed.emit(self.value)


class MaterialButton(QPushButton):
    """Keeps native button semantics; only its rendering and motion are custom."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.press_motion=Spring(self)
        self.hover_motion=Spring(self,effects=True)
        self.press_motion.changed.connect(lambda _:self.update())
        self.hover_motion.changed.connect(lambda _:self.update())
        self.pressed.connect(lambda:self.press_motion.to(1,motion(self)))
        self.released.connect(lambda:self.press_motion.to(0,motion(self)))
        self.ripple_started=0.
        self.ripple_origin=None

    def sizeHint(self):
        size=super().sizeHint()
        font=QFont(load_typeface())
        font.setPixelSize(13)
        width=QFontMetrics(font).horizontalAdvance(self.text().replace("&",""))+32+(27 if not self.icon().isNull() else 0)
        return QSize(max(size.width(),width),max(40,size.height()))

    def enterEvent(self,event):
        self.hover_motion.to(1,motion(self))
        super().enterEvent(event)

    def leaveEvent(self,event):
        self.hover_motion.to(0,motion(self))
        super().leaveEvent(event)

    def mousePressEvent(self,event):
        self.ripple_origin=event.position()
        self.ripple_started=time.monotonic() if motion(self) else 0
        super().mousePressEvent(event)

    def paintEvent(self,event):
        colors=roles(self)
        painter=QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if self.objectName()=="navigation":
            from .icons import draw_icon
            selected=self.isChecked()
            badge=QRectF(8,4,self.width()-16,34)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(colors["secondaryContainer"] if selected else colors["surfaceContainer"] if self.underMouse() else colors["surfaceContainerLow"]))
            painter.drawRoundedRect(badge,17 if selected else 12,17 if selected else 12)
            draw_icon(painter,self.property("glyph") or ("activeWindow" if self.text()=="Bar" else "workspaces" if self.text()=="Desktop" else "palette"),
                      QRectF(self.width()/2-11,10,22,22),colors["onSecondaryContainer"] if selected else colors["onSurfaceVariant"])
            font=QFont(load_typeface())
            font.setPixelSize(11)
            font.setWeight(QFont.DemiBold if selected else QFont.Medium)
            painter.setFont(font)
            painter.setPen(QColor(colors["onSurface"] if selected else colors["onSurfaceVariant"]))
            painter.drawText(QRectF(0,42,self.width(),24),Qt.AlignCenter,self.text())
            if self.hasFocus():
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(QColor(colors["primary"]),2))
                painter.drawRoundedRect(badge.adjusted(-2,-2,2,2),19,19)
            painter.end()
            return
        primary=self.objectName() in ("primary","preview")
        selected=self.isCheckable() and self.isChecked()
        ghost=self.objectName()=="ghost"
        fill=colors["primary"] if primary else colors["secondaryContainer"] if selected else colors["surfaceContainerHigh"]
        ink=colors["onPrimary"] if primary else colors["onSecondaryContainer"] if selected else colors["onSurface"]
        box=QRectF(self.rect()).adjusted(1,1,-1,-1)
        shrink=max(0,self.press_motion.value)*min(3,box.height()*.06)
        box.adjust(shrink,shrink,-shrink,-shrink)
        radius=box.height()/2
        painter.setPen(Qt.NoPen)
        painter.setOpacity(1 if self.isEnabled() else .38)
        if not ghost or selected:
            painter.setBrush(QColor(fill))
            painter.drawRoundedRect(box,radius,radius)
        path=QPainterPath()
        path.addRoundedRect(box,radius,radius)
        painter.setClipPath(path)
        state=QColor(ink)
        state.setAlphaF(.08*min(1,self.hover_motion.value)+.10*min(1,max(0,self.press_motion.value)))
        painter.fillPath(path,state)
        elapsed=time.monotonic()-self.ripple_started
        if self.ripple_origin is not None and 0<elapsed<.5:
            color=QColor(ink)
            color.setAlphaF(.15*(1-elapsed/.5))
            painter.setBrush(color)
            radius=math.hypot(box.width(),box.height())*(1-(1-elapsed/.5)**3)
            painter.drawEllipse(self.ripple_origin,radius,radius)
            QTimer.singleShot(16,self.update)
        painter.setClipping(False)
        if self.hasFocus():
            painter.setPen(QPen(QColor(colors["primary"]),2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),self.height()/2,self.height()/2)
        font=QFont(load_typeface())
        font.setPixelSize(13)
        font.setWeight(QFont.DemiBold if primary or selected else QFont.Medium)
        painter.setFont(font)
        painter.setPen(QColor(ink))
        label=self.text().replace("&","")
        text=QRectF(box)
        if not self.icon().isNull():
            size=min(19,round(box.height()*.5))
            total=painter.fontMetrics().horizontalAdvance(label)+size+8
            x=box.center().x()-total/2
            image=self.icon().pixmap(size,size)
            tint=QPainter(image)
            tint.setCompositionMode(QPainter.CompositionMode_SourceIn)
            tint.fillRect(image.rect(),QColor(ink))
            tint.end()
            painter.drawPixmap(round(x),round(box.center().y()-size/2),image)
            text.setLeft(x+size+8)
            text.setRight(x+total)
        painter.drawText(text.adjusted(-1,0,3,0),Qt.AlignCenter,label)
        painter.end()


class PageMotion(QObject):
    """Animate only a tab's new page, never replace/recreate the document."""
    def __init__(self,tabs):
        super().__init__(tabs)
        self.tabs=tabs
        self.progress=Spring(self,effects=True)
        self.progress.value=1
        self.progress.target=1
        self.progress.changed.connect(self.apply)
        tabs.currentChanged.connect(self.start)
        self.overlay=None

    def start(self,*_):
        if not motion(self.tabs):
            return
        self.progress.to(0,False)
        self.progress.to(1)

    def apply(self,value):
        page=self.tabs.currentWidget()
        if page is None:
            return
        if self.overlay is None:
            self.overlay=QWidget(self.tabs)
            self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents)
        color=QColor(roles(self.tabs)["surface"])
        color.setAlphaF(max(0,min(1,1-value)))
        self.overlay.setStyleSheet("background: "+color.name(QColor.HexArgb)+";border:0;")
        self.overlay.setGeometry(page.geometry())
        self.overlay.setVisible(value<.999)
        self.overlay.raise_()
