import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QSpinBox, QWidget

from qsgen.desktop import place_widget
from qsgen.desktop_styles import DESKTOP_APPEARANCES
from qsgen.model import Project
from qsgen.ui.desktop import DesktopCanvas
from qsgen.ui.window import MainWindow


@pytest.mark.parametrize("layout", ["classic", "mirror", "dots"])
def test_editor_wave_illustration_has_no_surface_in_any_preset(qt_application_lifetime, layout):
    project = Project(widgets=[])
    card = place_widget(project, "visualizer")
    card.style = layout
    card.backgroundColor, card.borderColor = "#ff0000", "#00ff00"
    card.cardBorderWidth, card.cardOpacity = 8, 100
    canvas = DesktopCanvas(project)
    try:
        for appearance in ["global", *DESKTOP_APPEARANCES]:
            card.appearance = appearance
            image = QImage(420, 240, QImage.Format_ARGB32)
            image.fill(0)
            painter = QPainter(image)
            painter.setRenderHint(QPainter.Antialiasing)
            try:
                canvas.paint_card(painter, card, QRectF(0, 0, 420, 240))
            finally:
                painter.end()
            assert all(image.pixelColor(x, 0).alpha() == image.pixelColor(x, 239).alpha() == 0 for x in range(420))
            assert all(image.pixelColor(0, y).alpha() == image.pixelColor(419, y).alpha() == 0 for y in range(240)), appearance
            assert image.pixelColor(210, 0).alpha() == 0
    finally:
        canvas.close()


def test_wave_inspector_exposes_wave_controls_not_text_or_surface(qt_application_lifetime):
    window = MainWindow()
    try:
        window.workspace.setCurrentIndex(1)
        window.place_desktop("visualizer", 160, 160)
        card = window.project.desktopWidgets[0]
        card.backgroundColor = "#ff0000"
        card.props["fontFamily"] = "Monospace"
        window.select("visualizer")
        qt_application_lifetime.processEvents()
        assert window.findChild(QSpinBox, "prop-visualizer-lineWidth") is not None
        assert window.findChild(QSpinBox, "prop-visualizer-sensitivity") is not None
        assert window.findChild(QWidget, "prop-visualizer-fontFamily") is None
        assert window.findChild(QWidget, "card-cardBorderWidth") is None
        assert window.findChild(QWidget, "card-cardOpacity") is None
        assert card.backgroundColor == "#ff0000" and card.props["fontFamily"] == "Monospace"
    finally:
        window.saved_snapshot = window.project.to_json()
        window.close()
