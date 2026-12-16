"""Desktop widget folders with selectable, draggable visual styles."""
import json
import math
import time

from PySide6.QtCore import QMimeData, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QDrag, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..clock_dials import DIALS
from ..desktop_styles import DESKTOP_APPEARANCES, DESKTOP_STYLES
from ..faces import WIDGET_FACES
from ..intrinsic_motion import desktop_motion
from ..material import material_tokens
from ..model import DESKTOP, INSTANCE_SLOTS, WIDGETS
from ..shadow import SHADOW, thumbnail
from .desktop import DesktopCanvas
from .icons import icon
from .material_components import MaterialButton as QPushButton
from .preview import wallpaper
from .style_gallery import StyleGallery, illustration, render

STYLE_MIME = "application/x-qsgen-desktop-style"


def decode_style(mime):
    try:
        value = json.loads(bytes(mime.data(STYLE_MIME)))
        key, style = value["widget"], value["style"]
        if key in SHADOW and style == "global":
            return key, style
        if key in DESKTOP_STYLES and (style in DESKTOP_APPEARANCES or style in DESKTOP_STYLES[key]):
            return key, style
    except (ValueError, KeyError, TypeError):
        pass
    return None


class StyleTree(QTreeWidget):
    def resizeEvent(self,event):
        # A longer description can shrink the list after selection. Keep the
        # just-selected row in view for activation and keyboard navigation.
        super().resizeEvent(event)
        if self.currentItem() and not self.currentItem().isHidden():
            self.scrollToItem(self.currentItem())

    def startDrag(self, actions):
        item = self.currentItem()
        choice = item.data(0, Qt.UserRole) if item else None
        if not choice:
            return
        mime = QMimeData()
        mime.setData(STYLE_MIME, json.dumps({"widget": choice[0], "style": choice[1]}).encode())
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.CopyAction)


class DesktopLibrary(QWidget):
    chosen = Signal(str, str)
    copyRequested = Signal(str, str)

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.choice = None
        self.target = None
        self._preview_started=time.monotonic()
        self._last_preview_choice=None
        self.preview_timer=QTimer(self)
        self.preview_timer.setInterval(50)
        self.preview_timer.timeout.connect(self.update_preview)
        self.renderer = DesktopCanvas(project)
        self.renderer.setParent(self)
        self.renderer.hide()
        self.folders = {}
        self.styles = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.tree = StyleTree()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.setDragEnabled(True)
        self.tree.setExpandsOnDoubleClick(False)
        self.tree.setRootIsDecorated(False)
        self.tree.setStyleSheet("")
        self.shadow_folder = QTreeWidgetItem([f"DarkShadow’s Shell  ·  {len(SHADOW)}"])
        self.shadow_folder.setToolTip(0, "Original desktop widgets from shadowww-dev/DarkShadowShell 7.23")
        self.shadow_folder.setIcon(0, icon("folder"))
        self.shadow_folder.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        self.tree.addTopLevelItem(self.shadow_folder)
        for key, spec in SHADOW.items():
            item = QTreeWidgetItem([spec["label"]])
            item.setData(0, Qt.UserRole, (key, "global"))
            item.setIcon(0, icon(spec["icon"]))
            item.setToolTip(0, "DarkShadow’s Shell · " + spec["component"] + ".qml")
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)
            self.shadow_folder.addChild(item)
            self.styles[key, "global"] = item
        for key in DESKTOP:
            folder = QTreeWidgetItem([f"{WIDGETS[key]['label']}  ·  {len(DESKTOP_APPEARANCES)}"])
            folder.setIcon(0, icon("folder"))
            folder.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.tree.addTopLevelItem(folder)
            self.folders[key] = folder
            for style_id in sorted(DESKTOP_APPEARANCES, key=lambda k:k!="nocturne"):
                face=WIDGET_FACES[key][style_id]
                item = QTreeWidgetItem([face["name"]])
                item.setIcon(0, icon(key))
                item.setData(0, Qt.UserRole, (key, style_id))
                item.setToolTip(0, face["name"]+" · Material 3 Expressive\n"+("Unboxed, real-audio geometry." if key=="visualizer" else "Tonal containment, expressive shapes and emphasized type."))
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)
                folder.addChild(item)
                self.styles[key, style_id] = item
        self.tree.currentItemChanged.connect(self.selected)
        self.tree.itemClicked.connect(self.open_folder)
        self.tree.itemActivated.connect(lambda item, _: self.activate() if item.data(0, Qt.UserRole) else None)
        layout.addWidget(self.tree, 1)
        compare=QPushButton("Compare styles")
        self.compare_button = compare
        compare.setObjectName("compare-styles")
        compare.clicked.connect(self.compare)
        layout.addWidget(compare)
        self.preview = QLabel("Open a folder to choose a style")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedHeight(128)
        self.preview.setWordWrap(True)
        layout.addWidget(self.preview)
        self.description = QLabel()
        self.description.setWordWrap(True)
        self.description.setObjectName("muted")
        self.description.setMaximumHeight(68)
        layout.addWidget(self.description)
        self.add = QPushButton("Add / use style")
        self.add.setEnabled(False)
        self.add.clicked.connect(self.activate)
        layout.addWidget(self.add)
        self.copy_button = QPushButton("Add as another copy")
        self.copy_button.setObjectName("add-style-copy")
        self.copy_button.clicked.connect(lambda: self.copyRequested.emit(*self.choice) if self.choice else None)
        self.copy_button.hide()
        layout.addWidget(self.copy_button)

    def open_folder(self, item, _):
        if not item.data(0, Qt.UserRole):
            item.setExpanded(not item.isExpanded())

    def selected(self, item, previous=None):
        self.choice = item.data(0, Qt.UserRole) if item else None
        self.add.setEnabled(bool(self.choice))
        self.update_actions()
        self.update_preview()

    def update_actions(self):
        copies=[w for w in self.project.desktopWidgets if self.choice and w.id==self.choice[0]]
        current=next((w for w in copies if w.key==self.target),copies[0] if copies else None)
        native = self.choice and self.choice[0] in SHADOW
        self.compare_button.setVisible(not native and self.tree.currentItem() is not self.shadow_folder)
        if native:
            action = "Select" if current and current.enabled else "Enable"
            self.add.setText(f"{action} copy {current.instance}" if current else "Add widget")
        else:
            self.add.setText(f"Use style on copy {current.instance}" if current else "Add / use style")
        self.copy_button.setVisible(bool(copies))
        self.copy_button.setEnabled(len(copies)<len(INSTANCE_SLOTS))
        self.copy_button.setText("Add as another copy" if self.copy_button.isEnabled() else "3 copies added")

    def activate(self):
        if self.choice:
            self.chosen.emit(*self.choice)

    def compare(self):
        current=self.tree.currentItem()
        folder=next((key for key,item in self.folders.items() if item is current),"clock")
        key,appearance=self.choice or (folder,None)
        if key in SHADOW:
            return
        dialog=StyleGallery(self.project,key,appearance,self,selected=self.target)
        if dialog.exec():
            self.chosen.emit(dialog.key,dialog.appearance)
        dialog.deleteLater()

    def update_preview(self):
        if not self.choice:
            self.preview_timer.stop()
            self.preview.clear()
            self.preview.setText("Open a widget folder,\nthen choose a style")
            self.description.clear()
            return
        key, style_id = self.choice
        if key in SHADOW:
            self.preview_timer.stop()
            spec = SHADOW[key]
            card = next((w for w in self.project.desktopWidgets if w.key == self.target and w.id == key), None)
            variant = card.props.get("variant", "") if card else spec["props"].get("variant", {}).get("default", "")
            image = QPixmap(str(thumbnail(key, variant)))
            self.preview.setPixmap(image.scaled(230, 128, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.description.setText(f"{spec['label']} · DarkShadow’s Shell\nLive preview runs the original QML.")
            self.description.setToolTip(spec["component"] + ".qml · Sample capture from Quickshell")
            return
        if self.choice!=self._last_preview_choice:
            self._last_preview_choice=self.choice
            self._preview_started=time.monotonic()
        animated=self.isVisible() and desktop_motion(self.project,key)
        if animated and not self.preview_timer.isActive():
            self.preview_timer.start()
        elif not animated:
            self.preview_timer.stop()
        self.renderer.project = self.project
        self.renderer.motion_phase=time.monotonic()-self._preview_started if animated else 0
        card=illustration(self.project,key,style_id,self.target)
        hover_key=card.key if self.preview.underMouse() else None
        if self.renderer.hover_key!=hover_key:
            self.renderer.hover_key=hover_key
            self.renderer.hover_motion.to(1 if hover_key else 0,animated)
        self.renderer.scale = 1
        image = QImage(460,320,QImage.Format_ARGB32)
        image.fill(QColor("#121518"))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        if key!="visualizer":
            painter.fillRect(image.rect(),QColor(material_tokens(self.project)["surface"]))
        else:
            wallpaper(painter, QRectF(0, 0, image.width(), image.height()), self.project.colors, 0)
        if animated:
            age=self.renderer.motion_phase
            progress=1-math.exp(-7*age)*math.cos(10*age)
            center=QRectF(image.rect()).center()
            painter.translate(center)
            painter.scale(.85+.15*progress,.85+.15*progress)
            painter.translate(-center)
        render(self.renderer,card,painter,QRectF(image.rect()))
        painter.end()
        self.preview.setPixmap(QPixmap.fromImage(image).scaled(max(40,min(230,self.preview.width()-4)),self.preview.height(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
        face = WIDGET_FACES[key][style_id]
        description = face["name"]+" · Roboto Flex · Material 3 Expressive\n"+(face["description"] if "description" in face else "Unboxed audio geometry; live input uses cava." if key=="visualizer" else "Shape, emphasized type and tonal containment.")
        if key=="clock" and style_id in DIALS:
            description=face["name"]+" · Round dial\nUse Clock Studio in Properties to change the theme, hands, date and petal motion."
        elif key=="lyrics":
            if any(n.get("kind")=="lyricArt" for n in face["layers"]) and not card.props["showArtwork"]:
                description+="\nEnable Show album cover in Widget settings to see player artwork."
            description+="\nNative widget: right-click for Follow / Retry; Menu key works too."
        elif key=="media":
            description+="\nChoose a lyrics source in Properties. Click the artwork or use the right-click menu."
        elif key in ("calendar","focus","weather","todos"):
            description+="\nNative widget: right-click or Menu key for all navigation actions."
        self.description.setToolTip(description)
        self.description.setText(face["name"] + "\nIllustration · sample data.")

    def hideEvent(self,event):
        self.preview_timer.stop()
        super().hideEvent(event)

    def showEvent(self,event):
        self.update_preview()
        super().showEvent(event)

    def sync(self, project, selected=None):
        self.project = project
        self.target = selected
        for (key, style), item in self.styles.items():
            active = any(w.id==key and w.enabled and w.appearance==style for w in project.desktopWidgets)
            label = SHADOW[key]["label"] if key in SHADOW else WIDGET_FACES[key][style]["name"]
            item.setText(0, label + ("  ✓" if active else ""))
        card = next((w for w in project.desktopWidgets if w.key == selected), None)
        if card:
            self.tree.setCurrentItem(self.styles.get((card.id, card.appearance)))
        self.update_actions()
        self.update_preview()

    def filter(self, query, category):
        found = False
        for key, spec in SHADOW.items():
            group = WIDGETS.get(spec["icon"], {}).get("category", "Media" if spec["icon"] == "play" else "Information")
            options = " ".join(spec["props"].get("variant", {}).get("choices", []))
            text = f"darkshadows shell darkshadowshell dark shadows shell darkshadow's shell darkshadow’s shell {spec['label']} {spec['component']} {group} {options}"
            matches = query in text.casefold() and category in ("All categories", group)
            self.styles[key, "global"].setHidden(not matches)
            found |= matches
        self.shadow_folder.setHidden(not found)
        if query and found:
            self.shadow_folder.setExpanded(True)
        for key, folder in self.folders.items():
            visible = False
            for style_id, style in DESKTOP_APPEARANCES.items():
                face = WIDGET_FACES[key][style_id]
                design="Material 3 Expressive M3 Android tonal"
                if key=="clock" and style_id in DIALS:
                    design+=" round petal spiky ball analog dial clock studio"
                text = f"{WIDGETS[key]['label']} {WIDGETS[key]['category']} {face['name']} {face.get('description','')} {face['world']} {style['label']} {style['description']} {design}".casefold()
                matches = (not query or query in text) and (category == "All categories" or category == WIDGETS[key]["category"])
                self.styles[key, style_id].setHidden(not matches)
                visible |= matches
            folder.setHidden(not visible)
            if query and visible:
                folder.setExpanded(True)
        if self.choice:
            item = self.styles[self.choice]
            if item.isHidden() or item.parent().isHidden():
                self.tree.setCurrentItem(None)
