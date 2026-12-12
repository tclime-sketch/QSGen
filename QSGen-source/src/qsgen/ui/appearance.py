from importlib.resources import files

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton

from .icons import draw_icon
from .preview import draw_bar, theme_project, wallpaper

STYLESHEET = """
QMainWindow, QDialog { background: #111315; color: #e6e8eb; }
QWidget { color: #e6e8eb; font-family: "Inter", "Sans Serif"; font-size: 12px; }
QWidget#panel { background: #191b1e; border-radius: 10px; }
QWidget#header { background: #191b1e; border-bottom: 1px solid #2a2d31; }
QLabel { background: transparent; }
QLabel#eyebrow { color: #797e89; font-size: 10px; font-weight: 600; letter-spacing: 1px; }
QLabel#muted { color: #858b96; }
QLabel#section { color: #a9aeb7; font-size: 11px; font-weight: 600; padding-top: 8px; }
QLabel#title { font-size: 16px; font-weight: 600; letter-spacing: -0.5px; }
QLabel#chip { color: #8d939d; font-size: 11px; }
QLineEdit, QSpinBox, QComboBox, QPlainTextEdit, QTextEdit {
    background: #212428; border: 1px solid #30343a; border-radius: 6px;
    color: #e3e5e9; padding: 6px 9px; selection-background-color: #3a6357;
}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus { border-color: #79b99f; }
QComboBox { padding-right: 25px; }
QComboBox::drop-down { border: none; width: 25px; }
QComboBox::down-arrow { image: url("$DOWN"); width: 12px; height: 12px; }
QSpinBox { padding-right: 22px; }
QSpinBox::up-button, QSpinBox::down-button { width: 20px; border: none; background: transparent; }
QSpinBox::up-arrow { image: url("$UP"); width: 10px; height: 10px; }
QSpinBox::down-arrow { image: url("$DOWN"); width: 10px; height: 10px; }
QComboBox QAbstractItemView { background: #23262b; color: #e3e5e9; selection-background-color: #354c43; padding: 4px; outline: none; }
QPushButton, QToolButton {
    background: #25282d; color: #c4c9d1; border: 1px solid #363a41;
    border-radius: 6px; padding: 7px 12px; font-weight: 500;
}
QPushButton:hover, QToolButton:hover { background: #30343a; border-color: #535a63; }
QPushButton:pressed, QToolButton:pressed { background: #353b40; }
QPushButton:disabled, QToolButton:disabled { color: #5c626d; background: #202328; border-color: #292d33; }
QPushButton#primary { background: #9cdbc0; color: #182b23; border: 1px solid #9cdbc0; font-weight: 600; padding: 7px 20px; }
QPushButton#primary:hover { background: #b0e5ce; }
QPushButton#primary:disabled { background: #30453c; border-color: #30453c; color: #80988b; }
QPushButton#ghost, QToolButton#ghost { background: transparent; border: 1px solid transparent; }
QPushButton#ghost:hover, QToolButton#ghost:hover { background: #272b30; border-color: #343940; }
QPushButton#segment { background: transparent; border: none; padding: 6px 12px; color: #7d858f; }
QPushButton#segment:checked { background: #343a40; color: #eceef2; }
QListWidget { background: transparent; border: none; outline: none; }
QTabWidget::pane { border: none; background: transparent; }
QTabBar::tab { background: transparent; color: #7f8792; padding: 11px 15px; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #e3e8e5; border-bottom-color: #9cdbc0; }
QTabBar::tab:hover { color: #e2e5e9; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { width: 7px; background: transparent; margin: 0; }
QScrollBar::handle:vertical { background: #353b42; border-radius: 3px; min-height: 28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QSplitter::handle { background: #111315; width: 12px; }
QMenu { background: #24282d; border: 1px solid #3b4149; padding: 6px; }
QMenu::item { padding: 7px 28px 7px 12px; }
QMenu::item:selected { background: #34463f; border-radius: 4px; }
QToolTip { background: #2a3036; color: #edf2ef; border: 1px solid #535b63; padding: 6px; }
""".replace("$DOWN", str(files("qsgen").joinpath("assets/chevron.svg"))).replace("$UP", str(files("qsgen").joinpath("assets/up.svg")))


class ThemeButton(QAbstractButton):
    def __init__(self, theme, selected=False, parent=None):
        super().__init__(parent)
        self.theme = theme
        self.selected = selected
        self.setCheckable(True)
        self.setChecked(selected)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(180, 160)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(theme["description"])
        self.setAccessibleName(theme["label"] + " theme")

    def sizeHint(self):
        return QSize(280, 172)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        bounds = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setBrush(QColor("#1c2221" if self.selected else "#1c1f23"))
        p.setPen(QPen(QColor("#91cdb0" if self.selected or self.hasFocus() else "#3c434b" if self.underMouse() else "#2f343b"), 1))
        p.drawRoundedRect(bounds, 9, 9)
        image = bounds.adjusted(6, 6, -6, -59)
        wallpaper(p, image, self.theme["colors"], 5)
        project = theme_project(self.theme)
        scale = max(0.40, min(0.65, image.width() / 450))
        inset = project.margin * scale + 7
        bar = QRectF(image.left() + inset, image.top() + inset, image.width() - inset * 2, project.height * scale)
        draw_bar(p, bar, project, scale=scale)
        p.setPen(QColor("#e1e5e9"))
        font = QFont("Sans Serif")
        font.setPixelSize(13)
        font.setWeight(QFont.DemiBold)
        p.setFont(font)
        p.drawText(14, self.height() - 35, self.theme["label"])
        font.setPixelSize(10)
        font.setWeight(QFont.Normal)
        p.setFont(font)
        p.setPen(QColor("#858e99"))
        p.drawText(14, self.height() - 17, f"{project.barStyle.capitalize()}  ·  {project.height} px")
        if self.selected:
            draw_icon(p, "check", QRectF(self.width() - 31, self.height() - 44, 17, 17), "#9cdbc0", 2)
        else:
            for index, key in enumerate(("accent", "foreground", "muted")):
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(self.theme["colors"][key]))
                p.drawEllipse(QRectF(self.width() - 44 + index * 10, self.height() - 38, 6, 6))
        p.end()
