from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton

from .icons import draw_icon
from .material_components import DEFAULT_ROLES, roles
from .material_style import stylesheet
from .preview import draw_bar, theme_project, wallpaper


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
        colors=roles(self)
        p.setBrush(QColor(colors["secondaryContainer"] if self.selected else colors["surfaceContainerLow"]))
        p.setPen(QPen(QColor(colors["primary"] if self.selected or self.hasFocus() else colors["outlineVariant"]),2 if self.selected else 0))
        p.drawRoundedRect(bounds, 28, 28)
        image = bounds.adjusted(6, 6, -6, -59)
        wallpaper(p, image, self.theme["colors"], 5)
        project = theme_project(self.theme)
        project.materialTone="Dark" if colors["dark"] else "Light"
        scale = max(0.40, min(0.65, image.width() / 450))
        inset = project.margin * scale + 7
        bar = QRectF(image.left() + inset, image.top() + inset, image.width() - inset * 2, project.height * scale)
        draw_bar(p, bar, project, scale=scale)
        p.setPen(QColor(colors["onSurface"]))
        font = QFont("Roboto Flex")
        font.setPixelSize(13)
        font.setWeight(QFont.DemiBold)
        p.setFont(font)
        p.drawText(14, self.height() - 35, self.theme["label"])
        font.setPixelSize(10)
        font.setWeight(QFont.Normal)
        p.setFont(font)
        p.setPen(QColor(colors["onSurfaceVariant"]))
        p.drawText(14, self.height() - 17, f"{project.barStyle.capitalize()}  ·  {project.height} px")
        if self.selected:
            draw_icon(p, "check", QRectF(self.width() - 31, self.height() - 44, 17, 17), colors["primary"], 2)
        else:
            for index, key in enumerate(("accent", "foreground", "muted")):
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(self.theme["colors"][key]))
                p.drawEllipse(QRectF(self.width() - 44 + index * 10, self.height() - 38, 6, 6))
        p.end()


# Kept as a public import for integrations; no legacy stylesheet is applied.
STYLESHEET=stylesheet(DEFAULT_ROLES)
