"""Compare two actual editor renders without mutating the open project."""
import time

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListView,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..desktop import style_target
from ..expressive_pack import TIDELINES
from ..faces import WIDGET_FACES
from ..intrinsic_motion import desktop_motion
from ..material import material_tokens, resolved_face
from ..model import DESKTOP, WIDGETS, DesktopWidget
from .desktop import DesktopCanvas


def illustration(project,key,appearance,selected=None):
    card=DesktopWidget(key,appearance=appearance)
    existing=style_target(project,key,selected)
    if existing:
        card.style=existing.style
        card.props=existing.props.copy()
        card.width,card.height=existing.width,existing.height
    if key=="visualizer":
        card.props["waveShape"]="Preset"
    if key=="notes" and not card.props["initialText"]:
        card.props["initialText"]="Ideas for the weekend\n\nPick up a sketchbook\nVisit the botanical garden"
    if key=="todos" and not card.props["initialTasks"]:
        card.props["initialTasks"]="Plan the day\nMake something useful\nCall a friend"
    if key=="weather" and not card.props["location"]:
        card.props["location"]="Lisbon"
    return card


def render(renderer,card,painter,bounds):
    # Render in project pixels so type, controls and stroke widths scale together.
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    scale=min(bounds.width()/card.width,bounds.height()/card.height)
    painter.translate(bounds.center())
    painter.scale(scale,scale)
    painter.translate(-card.width/2,-card.height/2)
    renderer.paint_card(painter,card,QRectF(0,0,card.width,card.height))
    painter.restore()


class ComparePane(QWidget):
    def __init__(self,renderer):
        super().__init__()
        self.renderer=renderer
        self.card=None
        self.setMinimumSize(220,158)

    def paintEvent(self,event):
        if self.card:
            p=QPainter(self)
            render(self.renderer,self.card,p,QRectF(self.rect()).adjusted(6,4,-6,-4))
            p.end()


class StyleGallery(QDialog):
    def __init__(self,project,key,appearance=None,parent=None,selected=None):
        super().__init__(parent)
        self.setWindowTitle("Compare styles")
        self.resize(1020,760)
        self.project=project
        self.selected=selected
        self.renderer=DesktopCanvas(project)
        self.renderer.setParent(self)
        self.renderer.hide()
        self.renderer.motion_phase=1.2
        self.started=time.monotonic()
        self.timer=QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self.animate)
        outer=QVBoxLayout(self)
        outer.setContentsMargins(22,16,22,18)
        header=QHBoxLayout()
        title=QLabel("Compare styles")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch()
        self.collection=QComboBox()
        self.collection.setAccessibleName("Style collection")
        self.collection.addItems(("All styles","Tidelines","Cut Paper","Nocturne · New"))
        self.collection.currentIndexChanged.connect(self.filter_styles)
        header.addWidget(self.collection)
        self.family=QComboBox()
        self.family.setAccessibleName("Widget")
        for role in DESKTOP:
            self.family.addItem(WIDGETS[role]["label"],role)
        self.family.setCurrentIndex(self.family.findData(key))
        self.family.currentIndexChanged.connect(lambda _:self.populate())
        header.addWidget(self.family)
        outer.addLayout(header)
        row=QHBoxLayout()
        self.reference=ComparePane(self.renderer)
        self.candidate=ComparePane(self.renderer)
        self.titles=[]
        for pane in (self.reference,self.candidate):
            panel=QWidget()
            panel.setObjectName("panel")
            column=QVBoxLayout(panel)
            title=QLabel()
            title.setAlignment(Qt.AlignCenter)
            title.setObjectName("section")
            column.addWidget(title)
            column.addWidget(pane,1)
            self.titles.append(title)
            row.addWidget(panel,1)
        outer.addLayout(row,5)
        self.items=QListWidget()
        self.items.setObjectName("style-thumbnails")
        self.items.setAccessibleName("Available styles")
        self.items.setViewMode(QListView.IconMode)
        self.items.setMovement(QListView.Static)
        self.items.setResizeMode(QListView.Adjust)
        self.items.setIconSize(QSize(156,98))
        self.items.setGridSize(QSize(185,136))
        self.items.setVerticalScrollMode(QListView.ScrollPerPixel)
        self.items.setMinimumHeight(155)
        self.items.currentRowChanged.connect(self.choose)
        self.items.itemDoubleClicked.connect(self.accept)
        outer.addWidget(self.items,5)
        actions=QHBoxLayout()
        self.help=QLabel()
        self.help.setObjectName("muted")
        self.help.setWordWrap(True)
        actions.addWidget(self.help,1)
        for text,callback in (("Pin on left",self.pin),("Cancel",self.reject),("Use style",self.accept)):
            button=QPushButton(text)
            button.clicked.connect(callback)
            button.setAutoDefault(False)
            actions.addWidget(button)
        button.setDefault(True)
        button.setObjectName("primary")
        outer.addLayout(actions)
        self.populate(appearance)

    def populate(self,appearance=None):
        self.key=self.family.currentData()
        faces=WIDGET_FACES[self.key]
        current=style_target(self.project,self.key,self.selected)
        key=resolved_face(current) if current else "square"
        self.items.clear()
        self.cards={}
        shade=QColor(material_tokens(self.project)["surfaceContainerLow"])
        for style,face in faces.items():
            card=illustration(self.project,self.key,style,self.selected)
            self.cards[style]=card
            pixmap=QPixmap(312,196)
            pixmap.fill(shade)
            painter=QPainter(pixmap)
            render(self.renderer,card,painter,QRectF(4,4,304,188))
            painter.end()
            icon=QIcon(pixmap)
            icon.addPixmap(pixmap,QIcon.Selected)
            item=QListWidgetItem(icon,face["name"])
            item.setData(Qt.UserRole,style)
            item.setToolTip(face.get("description",face["name"]))
            self.items.addItem(item)
        self.reference.card=self.cards.get(key,self.cards["square"])
        self.titles[0].setText("Pinned  ·  "+faces[self.reference.card.appearance]["name"])
        self.reference.update()
        selected=appearance if appearance in faces else key if key in faces else "square"
        self.items.setCurrentRow(list(faces).index(selected))
        self.filter_styles()
        if self.isVisible():
            self.update_timer()

    def filter_styles(self):
        collection=self.collection.currentIndex()
        visible=[]
        for row in range(self.items.count()):
            item=self.items.item(row)
            key=item.data(Qt.UserRole)
            family=3 if key=="nocturne" else 1 if key in TIDELINES else 2
            item.setHidden(collection!=0 and family!=collection)
            if not item.isHidden():
                visible.append(row)
        if self.items.currentRow() not in visible:
            self.items.setCurrentRow(visible[0])
        self.items.scrollToItem(self.items.currentItem())
        self.help.setText("Illustrative spectrum · Use style sets Wave shape to Preset." if self.key=="visualizer"
                          else f"{len(visible)} styles  ·  Sample data. Pin a favorite, then select another to compare.")

    def choose(self,row):
        if row<0:
            return
        self.appearance=self.items.item(row).data(Qt.UserRole)
        self.candidate.card=self.cards[self.appearance]
        self.titles[1].setText("Selected  ·  "+WIDGET_FACES[self.key][self.appearance]["name"])
        self.candidate.update()

    def pin(self):
        self.reference.card=self.candidate.card
        self.titles[0].setText("Pinned  ·  "+WIDGET_FACES[self.key][self.appearance]["name"])
        self.reference.update()

    def animate(self):
        self.renderer.motion_phase=time.monotonic()-self.started
        self.candidate.update()
        self.reference.update()

    def update_timer(self):
        if desktop_motion(self.project,self.key):
            self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self,event):
        super().showEvent(event)
        self.update_timer()
        self.items.scrollToItem(self.items.currentItem())

    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)
