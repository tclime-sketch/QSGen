"""A draft-only dial editor. A confirmed design becomes one history change."""
import copy
import time

from PySide6.QtCore import QDateTime, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..clock_dials import DIALS, FORMATS, palette
from ..material import material_tokens, resolved_face
from ..model import properties
from .clock_dial import paint_dial, period

# These are starting points; every ingredient can be edited independently.
LOOKS = {
    "Iris • Bloom": ("extra-rounded","Iris ink","Hybrid","Enamel","Capsule","Signature","Clockwise"),
    "Sorbet • Scallop": ("cut-corner","Citrus cream","Analog","Enamel","Lance","Signature","Clockwise"),
    "Lagoon • Ripple": ("editorial","Sea glass","Analog","Duotone","Fine","All numerals","Counterclockwise"),
    "Petal • Clover": ("frosted","Rose quartz","Stacked","Tonal","Capsule","Bare","Unfurl"),
    "After dark • Bloom": ("extra-rounded","Night garden","Digital","Duotone","Capsule","Batons","Clockwise"),
    "Porcelain • Ripple": ("editorial","Blue porcelain","Hybrid","Enamel","Lance","Quarter numerals","Pendulum"),
    "Rouge • Scallop": ("cut-corner","Cherry soda","Stacked","Enamel","Capsule","Minute ticks","Counterclockwise"),
    "Graphite • Clover": ("frosted","Monochrome","Analog","Tonal","Fine","Batons","Still"),
    "Dusk • Bellflower": ("tide-bellflower","Iris ink","Digital","Duotone","Capsule","Bare","Clockwise"),
    "Noon • Sunburst": ("tide-sunburst","Citrus cream","Hybrid","Enamel","Lance","Signature","Clockwise"),
    "Coral • Dahlia": ("tide-dahlia","Cherry soda","Analog","Enamel","Fine","Signature","Counterclockwise"),
    "Mint • Camellia": ("tide-camellia","Sea glass","Stacked","Tonal","Capsule","Batons","Clockwise"),
}


def swatch(colors):
    pixmap = QPixmap(48,20)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    for i, index in enumerate((0,2,5)):
        p.setBrush(QColor(colors[index]))
        p.drawEllipse(14*i,1,18,18)
    p.end()
    return QIcon(pixmap)


class DialPreview(QWidget):
    def __init__(self, project, card):
        super().__init__()
        self.setMinimumSize(250,250)
        self.card = card
        self.tokens = material_tokens(project,seed=project.colors["accent"] if card.props["useThemeColors"] else None)
        self.family = card.props["fontFamily"] or ("Roboto Flex" if project.font=="Sans Serif" else project.font)
        self.started = time.monotonic()
        self.cycle = project.materialAmbientDuration/1000*(1.65 if project.motion=="Calm" else 1)
        self.enabled = project.motion!="Off" and project.materialMotion>0
        self.strength = project.materialAmbientStrength/100 if self.enabled and project.materialAmbientMotion else 0
        self.timer = QTimer(self)
        self.timer.setInterval(33 if self.enabled else 1000)
        self.timer.timeout.connect(self.update)

    def showEvent(self,event):
        super().showEvent(event)
        self.timer.start()

    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = QDateTime.currentDateTime()
        if not self.enabled:
            now = now.addMSecs(-now.time().msec())
        paint_dial(p,QRectF(self.rect()).adjusted(12,12,-12,-12),self.card,self.tokens,
                   self.family,time.monotonic()-self.started,self.cycle,self.strength,stamp=now)
        p.end()


class ClockStudio(QDialog):
    def __init__(self,project,card,parent=None):
        super().__init__(parent)
        self.setWindowTitle("Clock Studio")
        self.resize(902,660)
        self.draft = copy.deepcopy(card)
        self.draft.appearance = resolved_face(card) if resolved_face(card) in DIALS else "extra-rounded"
        self.preview = DialPreview(project,self.draft)
        self.controls = {}
        self.shapes = {}
        self.group = QButtonGroup(self)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24,18,24,18)
        outer.setSpacing(14)
        header = QHBoxLayout()
        title = QLabel("Clock Studio")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch()
        looks = QComboBox()
        looks.setObjectName("clock-looks")
        looks.addItem("Try a curated look…")
        looks.setIconSize(QSize(48,20))
        for name,look in LOOKS.items():
            title=name.split(" • ")[0]+" • "+DIALS[look[0]]["name"]
            looks.addItem(swatch(palette(look[1],self.preview.tokens)),title,name)
        looks.activated.connect(lambda i: self.choose_look(looks.itemData(i)) if i else None)
        looks.activated.connect(lambda _: looks.setCurrentIndex(0))
        header.addWidget(looks)
        outer.addLayout(header)
        content = QHBoxLayout()
        content.setSpacing(20)
        outer.addLayout(content,1)
        panel = QWidget()
        panel.setObjectName("panel")
        left = QVBoxLayout(panel)
        left.setContentsMargins(16,12,16,16)
        self.description = QLabel()
        self.description.setAlignment(Qt.AlignCenter)
        self.description.setObjectName("section")
        left.addWidget(self.description)
        left.addWidget(self.preview,1)
        choices = QGridLayout()
        choices.setSpacing(6)
        for i,(key,profile) in enumerate(DIALS.items()):
            button = QToolButton()
            button.setObjectName("shape-"+key)
            button.setText(profile["name"])
            button.setAccessibleName(profile["name"]+" clock")
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(54,54))
            button.setCheckable(True)
            button.setStyleSheet("QToolButton {padding:6px; border-radius:16px; background:transparent;}"
                                 f"QToolButton:checked, QToolButton:hover {{background:{self.preview.tokens['primaryContainer']};"
                                 f"color:{self.preview.tokens['onPrimaryContainer']};}}")
            button.clicked.connect(lambda _,k=key:self.choose_shape(k))
            self.group.addButton(button)
            choices.addWidget(button,i//4,i%4)
            self.shapes[key] = button
        left.addLayout(choices)
        content.addWidget(panel,6)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setMinimumWidth(310)
        settings = QWidget()
        form = QFormLayout(settings)
        form.setContentsMargins(2,0,10,8)
        form.setVerticalSpacing(9)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        area.setWidget(settings)
        content.addWidget(area,5)

        def heading(name):
            label = QLabel(name)
            label.setObjectName("section")
            form.addRow(label)

        specs = properties("clock")
        for key in ("dialTheme","dialFinish","dialDisplay","dialMarkers","dialHands","dialSeconds","dialMotion","dialPace","dialDate"):
            if key=="dialTheme":
                heading("Color & finish")
            elif key=="dialDisplay":
                heading("Face & movement")
            elif key=="dialDate":
                heading("Date & time")
            box = QComboBox()
            box.setObjectName("studio-"+key)
            box.setAccessibleName(specs[key]["label"])
            for value in specs[key]["choices"]:
                if key=="dialTheme":
                    box.setIconSize(QSize(48,20))
                    box.addItem(swatch(palette(value,self.preview.tokens)),value)
                else:
                    box.addItem(value)
            box.setCurrentText(self.draft.props[key])
            box.currentTextChanged.connect(lambda value,k=key:self.change(k,value))
            self.controls[key] = box
            form.addRow(specs[key]["label"],box)
        formats = QComboBox()
        formats.setObjectName("studio-formats")
        formats.addItem("Custom")
        for name,value in FORMATS.items():
            formats.addItem(name,value)
        self.format = QLineEdit(self.draft.props["format"])
        self.format.setObjectName("studio-format")
        self.format.setPlaceholderText("Qt format, e.g. h:mm AP")
        self.format.textChanged.connect(lambda text: self.change("format",text))
        self.format.textChanged.connect(lambda text: formats.setCurrentIndex(max(0,formats.findData(text))))
        formats.setCurrentIndex(max(0,formats.findData(self.format.text())))
        formats.activated.connect(lambda i:self.format.setText(formats.itemData(i)) if i else self.format.setFocus())
        form.addRow("Time format",formats)
        form.addRow("Custom",self.format)
        self.formats = formats
        if card.cornerRadius>=0 or card.backgroundColor or card.props["color"]:
            clear = QPushButton("Use the dial’s own colors and shape")
            clear.clicked.connect(self.clear_overrides)
            form.addRow(clear)
        footer = QHBoxLayout()
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setObjectName("muted")
        footer.addWidget(self.hint,1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Use dial")
        save.setObjectName("primary")
        save.setDefault(True)
        save.clicked.connect(self.accept)
        footer.addWidget(cancel)
        footer.addWidget(save)
        outer.addLayout(footer)
        self.refresh()

    def clear_overrides(self):
        self.draft.cornerRadius = -1
        self.draft.backgroundColor = self.draft.props["color"] = ""
        self.refresh()

    def choose_shape(self,key):
        self.draft.appearance = key
        self.refresh()

    def choose_look(self,name):
        key,*values = LOOKS[name]
        self.draft.appearance = key
        for option,value in zip(("dialTheme","dialDisplay","dialFinish","dialHands","dialMarkers","dialMotion"),values):
            box = self.controls[option]
            box.blockSignals(True)
            box.setCurrentText(value)
            box.blockSignals(False)
            self.draft.props[option] = value
        self.refresh()

    def change(self,key,value):
        self.draft.props[key] = value
        self.refresh()

    def refresh(self):
        props = self.draft.props
        display = props["dialDisplay"]
        if display=="Automatic":
            display = "Stacked" if self.draft.style=="split" else "Analog"
        analog = display in ("Analog","Hybrid")
        for key in ("dialSeconds","dialHands"):
            self.controls[key].setEnabled(analog)
        self.controls["dialPace"].setEnabled(props["dialMotion"]!="Still")
        for i in (1,2):
            self.controls["dialMarkers"].model().item(i).setEnabled(analog)
        cycle = period(props,self.preview.cycle)
        self.formats.setEnabled(display!="Analog")
        self.format.setEnabled(display!="Analog")
        self.description.setText(f"{DIALS[self.draft.appearance]['name']}   ·   {props['dialTheme']}   ·   {display}")
        if self.draft.cornerRadius>=0:
            hint = "Custom corners override the petals. Clear the override to see the round shape."
        elif not self.preview.strength:
            hint = "Petal motion is off in General. The hands still show local time."
        elif props["dialMotion"] in ("Clockwise","Counterclockwise"):
            hint = f"One turn in {4*cycle:g} seconds. The dial and text stay centered."
        elif props["dialMotion"]=="Unfurl":
            hint = f"Petals open and close every {cycle:g} seconds."
        elif props["dialMotion"]=="Pendulum":
            hint = f"Petals rock gently through a {cycle:g}-second cycle."
        else:
            hint = "Fixed petals. The clock still follows local time."
        self.hint.setText(hint)
        for key,button in self.shapes.items():
            button.setChecked(self.draft.appearance==key)
            pixmap = QPixmap(108,108)
            pixmap.fill(Qt.transparent)
            p = QPainter(pixmap)
            p.setRenderHint(QPainter.Antialiasing)
            sample = copy.copy(self.draft)
            sample.appearance = key
            paint_dial(p,QRectF(0,0,108,108),sample,self.preview.tokens,self.preview.family,0,6,0)
            p.end()
            button.setIcon(QIcon(pixmap))
        self.preview.update()
