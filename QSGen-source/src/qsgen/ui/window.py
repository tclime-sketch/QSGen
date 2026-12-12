from __future__ import annotations

import json
import os
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFontComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..desktop import clamp_geometry, place_widget, resize_desktop
from ..generator import generate
from ..history import ProjectHistory
from ..model import (
    COMPOSITORS,
    DESKTOP,
    SCHEMA,
    WIDGETS,
    ZONES,
    Project,
    Widget,
    import_palette,
    properties,
    validate_value,
)
from ..preview import Preview
from ..services import apply, install, lint
from ..themes import BAR_STYLES, LAYOUTS, THEMES, theme_matches, use_layout, use_theme
from .appearance import STYLESHEET, ThemeButton
from .desktop import DesktopCanvas
from .icons import icon
from .layout import BarCanvas, WidgetList


class LintSignals(QObject):
    done = Signal(str)


class LintJob(QRunnable):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.signals = LintSignals()

    def run(self):
        try:
            self.signals.done.emit(lint(self.path))
        except Exception as error:
            self.signals.done.emit(f"Validation failed: {error}")


def scroll(content):
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(content)
    area.setFrameShape(QFrame.NoFrame)
    return area


def spin(value, minimum, maximum):
    editor = QSpinBox()
    editor.setRange(minimum, maximum)
    editor.setValue(value)
    editor.setMaximumWidth(100)
    return editor


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project = Project()
        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            self.project.compositor = "Hyprland"
        elif os.environ.get("NIRI_SOCKET"):
            self.project.compositor = "Niri"
        self.editing_desktop = False
        self.selected = "clock"
        self.project_path = None
        self.saved_snapshot = self.project.to_json()
        self.history = ProjectHistory(self.saved_snapshot)
        self.applied_snapshot = None
        self.preview = Preview()
        self.preview_wanted = False
        self.jobs = []
        self.setWindowTitle("QSGen · Quickshell Config Generator")
        self.resize(1440, 900)
        self.setMinimumSize(1080, 720)
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.setInterval(600)
        self.debounce.timeout.connect(self.restart_preview)
        self.monitor = QTimer(self)
        self.monitor.setInterval(500)
        self.monitor.timeout.connect(self.check_preview)
        self.monitor.start()
        self.build()
        self.refresh()
        self.update_document_title()

    def build(self):
        file_menu = self.menuBar().addMenu("File")
        for label, slot, shortcut in [
            ("Open project…", self.open_project, "Ctrl+O"),
            ("Save project…", self.save_project, "Ctrl+S"),
            ("Save project as…", self.save_project_as, "Ctrl+Shift+S"),
        ]:
            action = QAction(label, self)
            action.setShortcut(shortcut)
            action.triggered.connect(slot)
            file_menu.addAction(action)
        file_menu.addSeparator()
        self.undo_action = QAction("Undo project edit", self)
        self.undo_action.setShortcut("Ctrl+Z")
        self.undo_action.triggered.connect(self.undo_project)
        self.undo_action.setEnabled(False)
        self.redo_action = QAction("Redo project edit", self)
        self.redo_action.setShortcuts(["Ctrl+Shift+Z", "Ctrl+Y"])
        self.redo_action.triggered.connect(self.redo_project)
        self.redo_action.setEnabled(False)
        file_menu.addAction(self.undo_action)
        file_menu.addAction(self.redo_action)
        self.menuBar().hide()
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(14, 0, 14, 10)
        outer.setSpacing(12)
        self.setCentralWidget(root)
        header_surface = QWidget()
        header_surface.setObjectName("header")
        header = QHBoxLayout(header_surface)
        header.setContentsMargins(12, 14, 12, 14)
        mark = QLabel()
        mark.setPixmap(icon("launcher", "#a4dbbe", 22).pixmap(22, 22))
        header.addWidget(mark)
        title = QLabel("QSGen")
        title.setObjectName("title")
        header.addWidget(title)
        separator = QLabel("  /  ")
        separator.setObjectName("muted")
        header.addWidget(separator)
        self.project_menu = QToolButton()
        self.project_menu.setObjectName("ghost")
        self.project_menu.setText(self.project.name)
        self.project_menu.setMenu(file_menu)
        self.project_menu.setPopupMode(QToolButton.InstantPopup)
        header.addWidget(self.project_menu)
        save = QPushButton("Save")
        save.setIcon(icon("save"))
        save.setObjectName("ghost")
        save.clicked.connect(self.save_project)
        header.addWidget(save)
        for action, glyph, hint in ((self.undo_action, "undo", "Undo project edit · Ctrl+Z"),
                                    (self.redo_action, "redo", "Redo project edit · Ctrl+Shift+Z")):
            button = QToolButton()
            button.setDefaultAction(action)
            button.setIcon(icon(glyph))
            button.setToolTip(hint)
            button.setObjectName("ghost")
            header.addWidget(button)
        self.summary = QLabel()
        self.summary.setObjectName("chip")
        header.addStretch()
        self.preview_button = QPushButton("Live preview")
        self.preview_button.setIcon(icon("play"))
        self.preview_button.setObjectName("preview")
        self.preview_button.setToolTip("Start real Quickshell from a private temporary folder.")
        self.preview_button.clicked.connect(self.start_preview)
        self.stop_button = QPushButton("Stop preview")
        self.stop_button.clicked.connect(self.stop_preview)
        self.stop_button.setEnabled(False)
        self.stop_button.hide()
        export_button = QPushButton("Export…")
        export_button.setIcon(icon("export"))
        export_button.setObjectName("ghost")
        export_button.clicked.connect(self.export_project)
        self.apply_button = QPushButton("Apply")
        self.apply_button.setObjectName("primary")
        self.apply_button.setMinimumWidth(100)
        self.apply_button.clicked.connect(self.apply_project)
        self.apply_button.setToolTip("Back up and write the config. Never starts or restarts your shell.")
        for button in (self.preview_button, self.stop_button, export_button, self.apply_button):
            header.addWidget(button)
        outer.addWidget(header_surface)
        splitter = QSplitter()
        self.splitter = splitter
        splitter.setChildrenCollapsible(False)
        outer.addWidget(splitter, 1)

        library = QWidget()
        library.setObjectName("panel")
        library.setMinimumWidth(214)
        library.setMaximumWidth(270)
        layout = QVBoxLayout(library)
        layout.setContentsMargins(10, 14, 10, 12)
        library_heading = QHBoxLayout()
        heading = QLabel("Widgets")
        heading.setStyleSheet("font-weight: 600; padding-left: 4px;")
        library_heading.addWidget(heading)
        library_heading.addStretch()
        total = QLabel(str(len(WIDGETS)))
        self.library_count = total
        total.setObjectName("muted")
        library_heading.addWidget(total)
        layout.addLayout(library_heading)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search widgets…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_library)
        layout.addWidget(self.search)
        self.category = QComboBox()
        self.category.addItems(["All categories", *sorted({s["category"] for s in WIDGETS.values()})])
        self.category.currentTextChanged.connect(self.filter_library)
        layout.addWidget(self.category)
        self.palette = WidgetList()
        self.palette.itemChanged.connect(self.toggle_widget)
        self.palette.itemClicked.connect(lambda item: self.inspect_widget(item.data(Qt.UserRole)))
        self.palette.itemDoubleClicked.connect(self.add_library_widget)
        layout.addWidget(self.palette)
        note = QLabel("Drag a widget into a zone.\nSpace toggles the selected item.")
        self.library_note = note
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        splitter.addWidget(library)

        self.workspace = QTabWidget()
        self.workspace.setDocumentMode(True)
        self.workspace.tabBar().setDrawBase(False)
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(4, 12, 4, 0)
        center_layout.setSpacing(12)
        presets = QHBoxLayout()
        presets.addWidget(QLabel("Composition"))
        presets.addStretch()
        self.layout_choice = QComboBox()
        self.layout_choice.addItems(LAYOUTS)
        self.layout_choice.setMaximumWidth(145)
        presets.addWidget(self.layout_choice)
        layout_button = QPushButton("Load")
        layout_button.setToolTip("Load a starter layout while preserving widget properties.")
        layout_button.setObjectName("ghost")
        layout_button.clicked.connect(self.choose_layout)
        presets.addWidget(layout_button)
        position_group = QButtonGroup(self)
        self.position_buttons = {}
        position_surface = QWidget()
        position_surface.setStyleSheet("background: #23272c; border-radius: 6px;")
        positions = QHBoxLayout(position_surface)
        positions.setContentsMargins(2, 2, 2, 2)
        positions.setSpacing(0)
        for value in ("top", "bottom"):
            button = QPushButton(value.capitalize())
            button.setObjectName("segment")
            button.setCheckable(True)
            button.setChecked(self.project.position == value)
            button.clicked.connect(lambda _, v=value: self.set_position(v))
            position_group.addButton(button)
            self.position_buttons[value] = button
            positions.addWidget(button)
        presets.addWidget(position_surface)
        center_layout.addLayout(presets)
        self.canvas = BarCanvas(self.project)
        self.canvas.selected.connect(self.inspect_widget)
        self.canvas.moved.connect(self.move_widget)
        center_layout.addWidget(self.canvas, 1)
        zone_row = QHBoxLayout()
        self.zone_lists = {}
        for zone in ZONES:
            column = QVBoxLayout()
            zone_header = QLabel(zone.capitalize())
            zone_header.setObjectName("section")
            column.addWidget(zone_header)
            zone_list = WidgetList(zone)
            zone_list.setMinimumHeight(150)
            zone_list.setMaximumHeight(195)
            zone_list.setStyleSheet("QListWidget { background: #191d21; border: 1px solid #2c3238; border-radius: 7px; padding: 3px; }")
            zone_list.moved.connect(self.move_widget)
            zone_list.itemClicked.connect(lambda item: self.inspect_widget(item.data(Qt.UserRole)))
            zone_list.itemChanged.connect(self.toggle_zone_widget)
            self.zone_lists[zone] = zone_list
            column.addWidget(zone_list)
            zone_row.addLayout(column)
        center_layout.addLayout(zone_row)
        tip = QLabel("Drag to reorder. Preview is isolated from your installed shell.")
        tip.setWordWrap(True)
        tip.setObjectName("muted")
        center_layout.addWidget(tip)
        notice_row = QHBoxLayout()
        self.bar_notice = QLabel()
        self.bar_notice.setWordWrap(True)
        self.bar_notice.setObjectName("muted")
        notice_row.addWidget(self.bar_notice, 1)
        configure = QPushButton("Configure bar")
        configure.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        notice_row.addWidget(configure)
        center_layout.addLayout(notice_row)
        self.workspace.addTab(center, "Bar")
        desktop_page = QWidget()
        desktop_layout = QVBoxLayout(desktop_page)
        desktop_layout.setContentsMargins(4, 12, 4, 0)
        desktop_tools = QHBoxLayout()
        self.desktop_resolution = QComboBox()
        for width, height in ((1920, 1080), (1366, 768), (2560, 1440), (3840, 2160)):
            self.desktop_resolution.addItem(f"{width} × {height}", (width, height))
        self.desktop_resolution.currentIndexChanged.connect(self.desktop_resolution_changed)
        desktop_tools.addWidget(self.desktop_resolution)
        self.desktop_style = QComboBox()
        self.desktop_style.addItems(["Soft", "Glass", "Outline"])
        self.desktop_style.setToolTip("Desktop card appearance (Glass is translucent, not compositor blur).")
        self.desktop_style.currentTextChanged.connect(lambda value: self.set_project("desktopStyle", value))
        desktop_tools.addWidget(self.desktop_style)
        self.desktop_snap = QCheckBox("Snap to grid")
        self.desktop_snap.setChecked(True)
        self.desktop_snap.toggled.connect(self.set_desktop_snap)
        desktop_tools.addWidget(self.desktop_snap)
        desktop_tools.addStretch()
        starter = QPushButton("Add starter desktop")
        starter.clicked.connect(self.add_starter_desktop)
        desktop_tools.addWidget(starter)
        desktop_layout.addLayout(desktop_tools)
        self.desktop_canvas = DesktopCanvas(self.project)
        self.desktop_canvas.selected.connect(self.inspect_widget)
        self.desktop_canvas.placed.connect(self.place_desktop)
        self.desktop_canvas.geometryChanged.connect(self.set_desktop_geometry)
        self.desktop_canvas.removed.connect(lambda key: self.set_enabled(key, False))
        desktop_layout.addWidget(self.desktop_canvas, 1)
        desktop_note = QLabel("Real cards are exported behind normal windows. Drag their headers to move, use the corner to resize, then Lock.")
        desktop_note.setObjectName("muted")
        desktop_note.setWordWrap(True)
        desktop_layout.addWidget(desktop_note)
        self.workspace.addTab(desktop_page, "Desktop")
        themes_page = QWidget()
        themes_layout = QVBoxLayout(themes_page)
        themes_layout.setContentsMargins(10, 18, 10, 10)
        themes_heading = QLabel("Choose a starting point")
        themes_heading.setStyleSheet("font-size: 19px; font-weight: 600;")
        themes_layout.addWidget(themes_heading)
        themes_caption = QLabel(f"{len(THEMES)} palettes. Four silhouettes. Every detail stays editable.")
        themes_caption.setWordWrap(True)
        themes_caption.setObjectName("muted")
        themes_layout.addWidget(themes_caption)
        themes_layout.addSpacing(8)
        theme_filters = QHBoxLayout()
        self.theme_search = QLineEdit()
        self.theme_search.setPlaceholderText("Search themes…")
        self.theme_search.setClearButtonEnabled(True)
        self.theme_search.textChanged.connect(self.filter_themes)
        theme_filters.addWidget(self.theme_search, 1)
        self.theme_tone = QComboBox()
        self.theme_tone.addItems(["All palettes", "Dark", "Light"])
        self.theme_tone.currentTextChanged.connect(self.filter_themes)
        theme_filters.addWidget(self.theme_tone)
        self.theme_shape = QComboBox()
        self.theme_shape.addItems(["All shapes", *BAR_STYLES])
        self.theme_shape.currentTextChanged.connect(self.filter_themes)
        theme_filters.addWidget(self.theme_shape)
        themes_layout.addLayout(theme_filters)
        self.theme_result = QLabel()
        self.theme_result.setObjectName("muted")
        themes_layout.addWidget(self.theme_result)
        self.theme_gallery = QWidget()
        self.theme_grid = QGridLayout(self.theme_gallery)
        self.theme_grid.setContentsMargins(0, 0, 0, 0)
        self.theme_grid.setSpacing(14)
        themes_layout.addWidget(self.theme_gallery)
        themes_layout.addStretch()
        self.workspace.addTab(scroll(themes_page), "Themes")
        splitter.addWidget(self.workspace)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.setMinimumWidth(282)
        self.tabs.setMaximumWidth(350)
        self.inspector = QWidget()
        self.inspector_form = QFormLayout(self.inspector)
        self.inspector_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.inspector_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.inspector_form.setVerticalSpacing(12)
        self.inspector_form.setContentsMargins(14, 16, 12, 12)
        self.tabs.addTab(scroll(self.inspector), "Properties")
        self.settings = QWidget()
        self.settings_form = QFormLayout(self.settings)
        self.settings_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.settings_form.setContentsMargins(14, 16, 12, 12)
        self.settings_form.setVerticalSpacing(12)
        self.tabs.addTab(scroll(self.settings), "Bar")
        self.theme = QWidget()
        self.theme_form = QFormLayout(self.theme)
        self.theme_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.theme_form.setContentsMargins(14, 16, 12, 12)
        self.theme_form.setVerticalSpacing(12)
        self.tabs.addTab(scroll(self.theme), "Palette")
        splitter.addWidget(self.tabs)
        splitter.setSizes([234, 850, 310])
        self.status = QLabel("Ready. Preview is temporary; Apply writes files only.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setObjectName("muted")
        status_row = QHBoxLayout()
        status_row.addWidget(self.status, 1)
        status_row.addWidget(self.summary)
        self.diagnostics = QToolButton()
        self.diagnostics.setText("Diagnostics")
        self.diagnostics.setObjectName("ghost")
        self.diagnostics.setCheckable(True)
        status_row.addWidget(self.diagnostics)
        outer.addLayout(status_row)
        self.advanced = QLabel()
        self.advanced.setTextFormat(Qt.PlainText)
        self.advanced.setWordWrap(True)
        self.advanced.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.advanced.hide()
        outer.addWidget(self.advanced)
        self.logs = QTextEdit()
        self.logs.setReadOnly(True)
        self.logs.setPlaceholderText("Validation warnings and preview diagnostics appear here.")
        self.logs.setMaximumHeight(130)
        self.logs.hide()
        self.diagnostics.toggled.connect(self.logs.setVisible)
        outer.addWidget(self.logs)
        self.setStyleSheet(STYLESHEET)
        self.workspace.currentChanged.connect(self.workspace_changed)

    def refresh(self):
        self.palette.blockSignals(True)
        self.palette.clear()
        for widget_id, schema in WIDGETS.items():
            if self.editing_desktop and widget_id not in DESKTOP:
                continue
            source = self.project.desktopWidgets if self.editing_desktop else self.project.widgets
            widget = next((w for w in source if w.id == widget_id), None)
            item = QListWidgetItem(f"{schema['label']}\n{schema['category']}")
            item.setData(Qt.UserRole, widget_id)
            item.setToolTip(schema.get("description", schema["label"]) + "\n" + schema.get("requires", ""))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled)
            item.setCheckState(Qt.Checked if widget and widget.enabled else Qt.Unchecked)
            self.palette.addItem(item)
        self.palette.blockSignals(False)
        self.library_count.setText(str(len(DESKTOP) if self.editing_desktop else len(WIDGETS)))
        self.library_note.setText("Drag a card onto the desktop.\nDouble-click to add automatically." if self.editing_desktop else "Drag into a zone or along the bar.\nDouble-click to add automatically.")
        self.desktop_canvas.project = self.project
        self.desktop_canvas.selection = self.selected if self.editing_desktop else None
        self.desktop_canvas.update()
        self.desktop_style.blockSignals(True)
        self.desktop_style.setCurrentText(self.project.desktopStyle)
        self.desktop_style.blockSignals(False)
        self.sync_desktop_resolution()
        self.filter_library()
        self.refresh_zones()
        self.build_settings()
        self.build_theme()
        self.select(self.selected)
        self.update_summary()

    def filter_library(self, *_):
        query = self.search.text().strip().casefold()
        category = self.category.currentText()
        for index in range(self.palette.count()):
            item = self.palette.item(index)
            schema = WIDGETS[item.data(Qt.UserRole)]
            searchable = " ".join((schema["label"], schema["category"], schema.get("description", ""))).casefold()
            item.setHidden(bool(query and query not in searchable) or (category != "All categories" and category != schema["category"]))

    def update_summary(self):
        count = sum(w.enabled for w in self.project.widgets)
        cards = sum(w.enabled for w in self.project.desktopWidgets)
        self.summary.setText(f"{count} bar · {cards} desktop  ·  {self.project.compositor}")
        self.project_menu.setText(self.project.name)
        if hasattr(self, "current_theme_button"):
            preset = THEMES.get(self.project.theme, {}) if theme_matches(self.project, self.project.theme) else {}
            self.current_theme_button.setText(preset.get("label", "Custom palette") + "  ·  " + self.project.barStyle.capitalize())
        self.bar_notice.setText("Choose Hyprland/Niri in Bar settings for working workspaces." if self.project.compositor == "generic Wayland" else f"{self.project.compositor} workspaces · Apps opens the built-in launcher · clock opens calendar")
        for value, button in self.position_buttons.items():
            button.setChecked(self.project.position == value)

    def filter_themes(self, *_):
        if not hasattr(self, "theme_buttons"):
            return
        while self.theme_grid.count():
            self.theme_grid.takeAt(0)
        query = self.theme_search.text().strip().casefold()
        tone, shape = self.theme_tone.currentText(), self.theme_shape.currentText()
        visible = 0
        for key, button in self.theme_buttons.items():
            theme = THEMES[key]
            light = QColor(theme["colors"]["background"]).lightnessF() > 0.6
            matches = (
                (not query or query in f"{theme['label']} {theme['description']} {key}".casefold())
                and (tone == "All palettes" or (tone == "Light") == light)
                and (shape == "All shapes" or shape == theme["barStyle"])
            )
            button.setVisible(matches)
            if matches:
                self.theme_grid.addWidget(button, visible // 2, visible % 2)
                visible += 1
        self.theme_result.setText(f"{visible} of {len(THEMES)} themes" if visible else "No matching themes. Try another search or filter.")

    def undo_project(self):
        if self.history.can_undo:
            self.restore_snapshot(self.history.undo())

    def redo_project(self):
        if self.history.can_redo:
            self.restore_snapshot(self.history.redo())

    def restore_snapshot(self, snapshot):
        self.project = Project.from_json(snapshot)
        self.refresh()
        self.changed(record_history=False)

    def set_position(self, value):
        self.set_project("position", value)
        self.build_settings()

    def workspace_changed(self, index):
        if index == 2:
            return
        desktop = index == 1
        if desktop == self.editing_desktop:
            return
        self.editing_desktop = desktop
        source = self.project.desktopWidgets if desktop else self.project.widgets
        if not any(w.id == self.selected for w in source):
            self.selected = next((w.id for w in source if w.enabled), None)
        self.refresh()

    def add_library_widget(self, item):
        key = item.data(Qt.UserRole)
        if self.editing_desktop:
            self.place_desktop(key)
        else:
            self.move_widget(key, WIDGETS[key]["zone"], 999)

    def inspect_widget(self, key):
        self.select(key)
        self.tabs.setCurrentIndex(0)

    def place_desktop(self, key, x=None, y=None):
        if key not in DESKTOP:
            return
        existing = next((w for w in self.project.desktopWidgets if w.id == key), None)
        widget = place_widget(self.project, key, x, y)
        if existing and x is not None and y is not None and not widget.locked:
            widget.x, widget.y, widget.width, widget.height = clamp_geometry(self.project, widget, x, y, widget.width, widget.height, 16 if self.desktop_snap.isChecked() else 0)
        self.selected = key
        self.refresh()
        self.tabs.setCurrentIndex(0)
        self.changed()

    def set_desktop_geometry(self, key, x, y, width, height):
        widget = next((w for w in self.project.desktopWidgets if w.id == key), None)
        if widget is None or widget.locked:
            return
        widget.x, widget.y, widget.width, widget.height = clamp_geometry(self.project, widget, x, y, width, height)
        if self.editing_desktop and self.selected == key:
            for name in ("x", "y", "width", "height"):
                editor = getattr(self, "geometry_editors", {}).get(name)
                if editor:
                    editor.blockSignals(True)
                    editor.setValue(getattr(widget, name))
                    editor.blockSignals(False)
        self.changed()

    def set_desktop_snap(self, enabled):
        self.desktop_canvas.snap = enabled
        self.desktop_canvas.update()

    def sync_desktop_resolution(self):
        self.desktop_resolution.blockSignals(True)
        value = (self.project.desktopWidth, self.project.desktopHeight)
        index = next((i for i in range(self.desktop_resolution.count()) if tuple(self.desktop_resolution.itemData(i)) == value), -1)
        if index == -1:
            self.desktop_resolution.addItem(f"{value[0]} × {value[1]}", value)
            index = self.desktop_resolution.count() - 1
        self.desktop_resolution.setCurrentIndex(index)
        self.desktop_resolution.blockSignals(False)

    def desktop_resolution_changed(self, index):
        value = self.desktop_resolution.itemData(index)
        if value:
            resize_desktop(self.project, *value)
            self.select(self.selected)
            self.changed()

    def add_starter_desktop(self):
        for key, x, y in (("clock", 64, 96), ("notes", 64, 320), ("todos", 464, 96), ("resources", 464, 560)):
            if not any(w.id == key for w in self.project.desktopWidgets):
                place_widget(self.project, key, x, y)
        self.selected = "clock"
        self.refresh()
        self.changed()

    def choose_layout(self):
        answer = QMessageBox.question(
            self, "Use starter layout?", "Rearrange the bar using this layout? Your widget properties are kept; unused widgets are disabled.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            use_layout(self.project, self.layout_choice.currentText())
            self.refresh()
            self.changed()

    def refresh_zones(self):
        for zone, listing in self.zone_lists.items():
            listing.blockSignals(True)
            listing.clear()
            for widget in self.project.widgets:
                if widget.zone != zone:
                    continue
                item = QListWidgetItem(WIDGETS[widget.id]["label"])
                item.setData(Qt.UserRole, widget.id)
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked if widget.enabled else Qt.Unchecked)
                listing.addItem(item)
                if widget.id == self.selected:
                    item.setSelected(True)
            listing.blockSignals(False)
        self.canvas.project = self.project
        self.canvas.update()

    def toggle_widget(self, item):
        widget_id = item.data(Qt.UserRole)
        if self.editing_desktop:
            widget = next((w for w in self.project.desktopWidgets if w.id == widget_id), None)
            if widget:
                widget.enabled = item.checkState() == Qt.Checked
            else:
                place_widget(self.project, widget_id)
            self.selected = widget_id
            self.desktop_canvas.selection = widget_id
            self.select(widget_id)
            self.changed()
            return
        widget = next((w for w in self.project.widgets if w.id == widget_id), None)
        if widget:
            widget.enabled = item.checkState() == Qt.Checked
        else:
            self.project.widgets.append(Widget(widget_id, WIDGETS[widget_id]["zone"]))
        self.selected = widget_id
        self.refresh_zones()
        self.select(widget_id)
        self.changed()

    def toggle_zone_widget(self, item):
        widget_id = item.data(Qt.UserRole)
        widget = next((w for w in self.project.widgets if w.id == widget_id), None)
        if widget:
            widget.enabled = item.checkState() == Qt.Checked
            self.refresh()
            self.changed()

    def move_widget(self, widget_id, zone, index):
        widget = next((w for w in self.project.widgets if w.id == widget_id), None)
        if widget is None:
            widget = Widget(widget_id, zone)
        else:
            old_zone = [w for w in self.project.widgets if w.zone == zone]
            if widget in old_zone and old_zone.index(widget) < index:
                index -= 1
            self.project.widgets.remove(widget)
        widget.zone = zone
        widget.enabled = True
        remaining = [w for w in self.project.widgets if w.zone == zone]
        if index < len(remaining):
            destination = self.project.widgets.index(remaining[max(0, index)])
        elif remaining:
            destination = self.project.widgets.index(remaining[-1]) + 1
        else:
            destination = len(self.project.widgets)
        self.project.widgets.insert(destination, widget)
        self.selected = widget_id
        self.refresh()
        self.changed()

    @staticmethod
    def clear_form(form):
        while form.rowCount():
            # Deleting a focused editor can emit editingFinished. Its stale
            # value must not overwrite a project just restored by Undo/Open.
            for role in (QFormLayout.LabelRole, QFormLayout.FieldRole, QFormLayout.SpanningRole):
                item = form.itemAt(0, role)
                widget = item.widget() if item else None
                if widget:
                    widget.blockSignals(True)
                    for child in widget.findChildren(QWidget):
                        child.blockSignals(True)
            form.removeRow(0)

    def select(self, widget_id):
        self.selected = widget_id
        self.canvas.selection = widget_id
        self.canvas.update()
        self.desktop_canvas.selection = widget_id if self.editing_desktop else None
        self.desktop_canvas.update()
        self.clear_form(self.inspector_form)
        source = self.project.desktopWidgets if self.editing_desktop else self.project.widgets
        widget = next((w for w in source if w.id == widget_id), None)
        if not widget:
            label = QLabel("Add a desktop card from the library, then drag or resize it." if self.editing_desktop else "Enable or drag a widget to edit its properties.")
            label.setWordWrap(True)
            self.inspector_form.addRow(label)
            return
        self.inspector_form.addRow(QLabel(f"<b>{WIDGETS[widget_id]['label']}</b>"))
        heading = QLabel("Placement")
        heading.setObjectName("section")
        self.inspector_form.addRow(heading)
        property_id = f"desktop:{widget_id}" if self.editing_desktop else widget_id
        if self.editing_desktop:
            self.geometry_editors = {}
            for name in ("x", "y", "width", "height"):
                low = DESKTOP[widget.id]["min" + name.capitalize()] if name in ("width", "height") else 0
                high = self.project.desktopWidth if name in ("x", "width") else self.project.desktopHeight
                editor = spin(getattr(widget, name), low, high)
                editor.setObjectName("desktop-" + name)
                editor.setEnabled(not widget.locked)
                editor.valueChanged.connect(lambda value, n=name, key=widget_id: self.edit_desktop_geometry(key, n, value))
                self.geometry_editors[name] = editor
                self.inspector_form.addRow({"x": "Left", "y": "Top", "width": "Width", "height": "Height"}[name], editor)
            lock = QCheckBox("Lock placement")
            lock.setChecked(widget.locked)
            lock.toggled.connect(lambda value, key=widget_id: self.lock_desktop(key, value))
            self.inspector_form.addRow(lock)
        else:
            zone = QComboBox()
            zone.addItems(ZONES)
            zone.setCurrentText(widget.zone)
            zone.currentTextChanged.connect(lambda value: self.move_widget(widget_id, value, 999))
            self.inspector_form.addRow("Zone", zone)
            order = QWidget()
            row = QHBoxLayout(order)
            row.setContentsMargins(0, 0, 0, 0)
            for label, direction in (("Move earlier", -1), ("Move later", 1)):
                button = QPushButton(label)
                button.clicked.connect(lambda _, key=widget_id, delta=direction: self.reorder_bar(key, delta))
                row.addWidget(button)
            self.inspector_form.addRow(order)
        appearance = QLabel("Appearance")
        appearance.setObjectName("section")
        self.inspector_form.addRow(appearance)
        specific = False
        for key, spec in properties(widget_id).items():
            if self.editing_desktop and (key in ("width", "icon", "maxWidth", "symbolSize") or
                key == "alignment" and widget.id not in ("clock", "weather", "battery", "storage", "lyrics")):
                continue
            if key not in SCHEMA["common"] and not specific:
                heading = QLabel("Widget settings")
                heading.setObjectName("section")
                self.inspector_form.addRow(heading)
                specific = True
            value = widget.props[key]
            if spec["type"] == "integer":
                editor = spin(value, spec["min"], spec["max"])
                if key == "width":
                    editor.setSpecialValueText("Auto")
                elif key == "fontSize":
                    editor.setSpecialValueText("Global")
                    editor.setSuffix(" px")
                elif key in ("iconSize", "maxWidth", "symbolSize", "letterSpacing"):
                    editor.setSuffix(" px")
                editor.valueChanged.connect(lambda v, k=key, wid=property_id: self.set_prop(k, v, wid))
            elif spec["type"] == "font":
                editor = self.font_editor(value, lambda v, wid=property_id: self.set_prop("fontFamily", v, wid), inherit=True)
            elif spec["type"] == "boolean":
                editor = QCheckBox()
                editor.setChecked(value)
                editor.toggled.connect(lambda v, k=key, wid=property_id: self.set_prop(k, v, wid))
            elif spec["type"] == "enum":
                editor = QComboBox()
                editor.addItems(spec["choices"])
                editor.setCurrentText(value)
                editor.currentTextChanged.connect(lambda v, k=key, wid=property_id: self.set_prop(k, v, wid))
            elif spec["type"] == "multiline":
                editor = QPlainTextEdit(value)
                editor.setMaximumHeight(120)
                editor.setPlaceholderText("Your text here…")
                editor.textChanged.connect(lambda k=key, e=editor, wid=property_id: self.set_prop(k, e.toPlainText(), wid))
            elif spec["type"] in ("file", "directory"):
                editor = QWidget()
                row = QHBoxLayout(editor)
                row.setContentsMargins(0, 0, 0, 0)
                text = QLineEdit(value)
                text.editingFinished.connect(lambda k=key, e=text, wid=property_id: self.set_text_prop(k, e, wid))
                browse = QToolButton()
                browse.setText("…")
                browse.setToolTip("Choose " + spec["type"])
                browse.clicked.connect(lambda _, k=key, e=text, kind=spec["type"], wid=property_id: self.browse_property(k, e, kind, wid))
                row.addWidget(text, 1)
                row.addWidget(browse)
            elif spec["type"] == "color":
                editor = self.color_editor(value, lambda text, k=key, wid=property_id: self.set_prop(k, text, wid), allow_empty=True)
            else:
                editor = QLineEdit(json.dumps(value) if spec["type"] == "stringList" else value)
                editor.setMinimumWidth(0)
                editor.editingFinished.connect(lambda k=key, e=editor, wid=property_id: self.set_text_prop(k, e, wid))
            editor.setObjectName(f"prop-{widget_id}-{key}")
            editor.setToolTip(spec.get("label", key))
            if widget.id == "launcher" and key in ("command", "arguments") and widget.props["mode"] == "Built-in":
                editor.setEnabled(False)
                editor.setToolTip("Only used when the launcher is in External mode.")
            label = {
                "fontFamily": "Font family",
                "fontSize": "Text size", "color": "Text color", "icon": "Prefix", "width": "Width",
                "alignment": "Alignment", "format": "Format", "iconSize": "Icon size",
                "maxWidth": "Max. width", "step": "Step", "interval": "Interval",
                "workMinutes": "Work", "breakMinutes": "Break", "arguments": "Arguments",
                "command": "Program", "settingsProgram": "Settings app", "initialText": "Starter note",
                "initialTasks": "Starter tasks", "filePath": "LRC file", "location": "Location",
            }.get(key, spec.get("label", key))
            if spec["type"] in ("multiline", "stringList") or key == "format":
                self.inspector_form.addRow(QLabel(label))
                self.inspector_form.addRow(editor)
            else:
                self.inspector_form.addRow(label, editor)
        note = QLabel(WIDGETS[widget_id].get("requires", "Text fields commit on Enter or focus loss.\nWidth 0 uses natural size."))
        note.setWordWrap(True)
        note.setObjectName("muted")
        self.inspector_form.addRow(note)
        if self.editing_desktop:
            self.build_card_appearance(widget)
        reset = QPushButton("Reset widget appearance")
        reset.setToolTip("Reset fonts, colors and icon styling only. Keep content, placement and widget settings.")
        reset.clicked.connect(lambda: self.reset_widget_appearance(property_id))
        self.inspector_form.addRow(reset)
        remove = QPushButton("Disable widget" if widget.enabled else "Enable widget")
        remove.setObjectName("ghost")
        remove.clicked.connect(lambda: self.set_enabled(widget_id, not widget.enabled))
        self.inspector_form.addRow(remove)

    def build_card_appearance(self, widget):
        heading = QLabel("This card's surface")
        heading.setObjectName("section")
        self.inspector_form.addRow(heading)
        for key, label in (("backgroundColor", "Background"), ("borderColor", "Border color")):
            editor = self.color_editor(getattr(widget, key),
                                       lambda v, k=key, wid=widget.id: self.set_card_appearance(wid, k, v), allow_empty=True)
            editor.setObjectName("card-" + key)
            self.inspector_form.addRow(label, editor)
        for key, label, high, suffix in (
            ("cornerRadius", "Corners", 80, " px"), ("cardOpacity", "Opacity", 100, "%"),
            ("cardBorderWidth", "Border width", 8, " px"),
        ):
            editor = spin(getattr(widget, key), -1, high)
            editor.setSpecialValueText("Global")
            editor.setSuffix(suffix)
            editor.setObjectName("card-" + key)
            editor.valueChanged.connect(lambda v, k=key, wid=widget.id: self.set_card_appearance(wid, k, v))
            self.inspector_form.addRow(label, editor)

    def set_card_appearance(self, widget_id, key, value):
        widget = self.property_widget("desktop:" + widget_id)
        if widget is None:
            return
        old = getattr(widget, key)
        setattr(widget, key, value)
        try:
            widget.__post_init__()
        except ValueError:
            setattr(widget, key, old)
            raise
        self.changed()

    def reset_widget_appearance(self, property_id):
        widget = self.property_widget(property_id)
        if widget is None:
            return
        for key, spec in SCHEMA["common"].items():
            widget.props[key] = spec["default"]
        if property_id.startswith("desktop:"):
            widget.props["fontSize"] = DESKTOP[widget.id]["fontSize"]
            widget.backgroundColor = widget.borderColor = ""
            widget.cornerRadius = widget.cardOpacity = widget.cardBorderWidth = -1
        self.select(widget.id)
        self.changed()

    def font_editor(self, value, setter, inherit=False):
        pane = QWidget()
        row = QHBoxLayout(pane)
        row.setContentsMargins(0, 0, 0, 0)
        picker = QFontComboBox()
        picker.setObjectName("font-picker")
        picker.setMinimumWidth(0)
        picker.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        picker.setMinimumContentsLength(8)
        picker.setCurrentFont(QFont(value or self.project.font))
        picker.currentFontChanged.connect(lambda font: setter(font.family()))
        row.addWidget(picker, 1)
        if inherit:
            global_font = QCheckBox("Global")
            global_font.setChecked(not value)
            picker.setEnabled(bool(value))
            def toggle(checked):
                picker.setEnabled(not checked)
                setter("" if checked else picker.currentFont().family())
            global_font.toggled.connect(toggle)
            row.addWidget(global_font)
        return pane

    def edit_desktop_geometry(self, key, name, value):
        widget = next(w for w in self.project.desktopWidgets if w.id == key)
        values = {n: getattr(widget, n) for n in ("x", "y", "width", "height")}
        values[name] = value
        self.set_desktop_geometry(key, **values)

    def lock_desktop(self, key, value):
        widget = next(w for w in self.project.desktopWidgets if w.id == key)
        widget.locked = value
        for editor in self.geometry_editors.values():
            editor.setEnabled(not value)
        self.changed()

    def reorder_bar(self, key, delta):
        widget = next(w for w in self.project.widgets if w.id == key)
        peers = [w for w in self.project.widgets if w.zone == widget.zone]
        index = peers.index(widget)
        destination = max(0, min(len(peers) - 1, index + delta))
        if destination != index:
            self.move_widget(key, widget.zone, destination + (1 if delta > 0 else 0))

    def set_enabled(self, widget_id, enabled):
        for i in range(self.palette.count()):
            item = self.palette.item(i)
            if item.data(Qt.UserRole) == widget_id:
                item.setCheckState(Qt.Checked if enabled else Qt.Unchecked)
                break

    def browse_property(self, key, editor, kind, widget_id):
        if kind == "directory":
            path = QFileDialog.getExistingDirectory(self, "Choose directory", editor.text() or str(Path.home()))
        else:
            path, _ = QFileDialog.getOpenFileName(self, "Choose file", editor.text() or str(Path.home()), "LRC lyrics (*.lrc);;All files (*)")
        if path:
            editor.setText(path)
            self.set_text_prop(key, editor, widget_id)

    def color_editor(self, value, setter, allow_empty=False):
        pane = QWidget()
        row = QHBoxLayout(pane)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        text = QLineEdit(value)
        text.setMinimumWidth(0)
        text.setPlaceholderText("Theme default" if allow_empty else "#RRGGBB")
        def commit():
            try:
                from ..model import COLOR
                if not (allow_empty and not text.text()) and not COLOR.fullmatch(text.text()):
                    raise ValueError("Color must be #RRGGBB or #AARRGGBB")
                setter(text.text())
                text.setStyleSheet("")
                button.setStyleSheet(f"background: {QColor(text.text() or self.project.colors['foreground']).name()}; padding: 0; border: 1px solid #535b65; border-radius: 4px;")
            except ValueError as error:
                text.setStyleSheet("border: 1px solid #f38ba8")
                self.status.setText(str(error))
        text.editingFinished.connect(commit)
        button = QToolButton()
        button.setFixedSize(28, 28)
        button.setToolTip("Pick a color")
        button.setStyleSheet(f"background: {QColor(value or self.project.colors['foreground']).name()}; padding: 0; border: 1px solid #535b65; border-radius: 4px;")
        def pick():
            color = QColorDialog.getColor(QColor(text.text() or self.project.colors["foreground"]), self, "Choose color", QColorDialog.ShowAlphaChannel)
            if color.isValid():
                text.setText(color.name(QColor.HexArgb if color.alpha() < 255 else QColor.HexRgb))
                commit()
        button.clicked.connect(pick)
        row.addWidget(text, 1)
        row.addWidget(button)
        return pane

    def set_text_prop(self, key, editor, widget_id=None):
        widget = self.property_widget(widget_id)
        if widget is None:
            return
        try:
            value = editor.text()
            if properties(widget.id)[key]["type"] == "stringList":
                value = json.loads(value)
            self.set_prop(key, value, widget_id)
            editor.setStyleSheet("")
        except (ValueError, TypeError) as error:
            editor.setStyleSheet("border: 1px solid #f38ba8")
            self.status.setText(str(error))

    def set_prop(self, key, value, widget_id=None):
        widget = self.property_widget(widget_id)
        if widget is None:
            return
        validate_value(value, properties(widget.id)[key], key)
        widget.props[key] = value
        self.changed()
        if widget.id == "launcher" and key == "mode":
            QTimer.singleShot(0, lambda: self.select(self.selected))

    def property_widget(self, key=None):
        key = key or (f"desktop:{self.selected}" if self.editing_desktop else self.selected)
        if not key:
            return None
        desktop = key.startswith("desktop:")
        widget_id = key.removeprefix("desktop:")
        return next((w for w in (self.project.desktopWidgets if desktop else self.project.widgets) if w.id == widget_id), None)

    def build_settings(self):
        self.clear_form(self.settings_form)
        name = QLineEdit(self.project.name)
        name.editingFinished.connect(lambda: self.set_project("name", name.text()))
        self.settings_form.addRow("Config name", name)
        for key, label, values in [
            ("compositor", "Compositor", COMPOSITORS),
            ("position", "Position", ("top", "bottom")),
            ("barStyle", "Bar shape", BAR_STYLES),
        ]:
            editor = QComboBox()
            editor.addItems(values)
            editor.setCurrentText(getattr(self.project, key))
            editor.currentTextChanged.connect(lambda v, k=key: self.set_project(k, v))
            self.settings_form.addRow(label, editor)
        for key, label, low, high in [
            ("height", "Height", 24, 120), ("padding", "Padding", 0, 100),
            ("spacing", "Spacing", 0, 100), ("radius", "Corner radius", 0, 60),
            ("margin", "Edge inset", 0, 80), ("borderWidth", "Border", 0, 4),
            ("widgetPadding", "Group padding", 0, 30),
        ]:
            editor = spin(getattr(self.project, key), low, high)
            editor.valueChanged.connect(lambda v, k=key: self.set_project(k, v))
            self.settings_form.addRow(label, editor)
        note = QLabel("Generic Wayland: workspace label only.\nNiri: niri CLI polling.\nHyprland: native IPC.")
        note.setWordWrap(True)
        self.settings_form.addRow(note)
        section = QLabel("Desktop cards")
        section.setObjectName("section")
        self.settings_form.addRow(section)
        for key, label, low, high in [
            ("desktopRadius", "Card corners", 12, 40), ("desktopOpacity", "Card opacity", 25, 100),
        ]:
            editor = spin(getattr(self.project, key), low, high)
            editor.setSuffix("%" if key == "desktopOpacity" else " px")
            editor.valueChanged.connect(lambda value, k=key: self.set_project(k, value))
            self.settings_form.addRow(label, editor)

    def build_theme(self):
        self.clear_form(self.theme_form)
        while self.theme_grid.count():
            self.theme_grid.takeAt(0)
        for button in getattr(self, "theme_buttons", {}).values():
            button.deleteLater()
        self.theme_buttons = {}
        for index, (theme_id, theme) in enumerate(THEMES.items()):
            button = ThemeButton(theme, self.project.theme == theme_id and theme_matches(self.project, theme_id))
            button.clicked.connect(lambda _, key=theme_id: self.choose_theme(key))
            self.theme_buttons[theme_id] = button
            self.theme_grid.addWidget(button, index // 2, index % 2)
        self.filter_themes()
        theme = THEMES.get(self.project.theme, {}) if theme_matches(self.project, self.project.theme) else {}
        current = QPushButton(theme.get("label", "Custom palette") + "  ·  " + self.project.barStyle.capitalize())
        current.setIcon(icon("launcher", "#9cdbc0"))
        current.clicked.connect(lambda: self.workspace.setCurrentIndex(2))
        self.current_theme_button = current
        self.theme_form.addRow(current)
        section = QLabel("Color roles")
        section.setObjectName("section")
        self.theme_form.addRow(section)
        for key, value in self.project.colors.items():
            editor = self.color_editor(value, lambda color, k=key: self.set_theme_color(k, color))
            self.theme_form.addRow(key.title(), editor)
        opacity = spin(self.project.opacity, 0, 100)
        opacity.setSuffix("%")
        opacity.valueChanged.connect(lambda value: self.set_project("opacity", value))
        self.theme_form.addRow("Opacity", opacity)
        heading = QLabel("Global typography")
        heading.setObjectName("section")
        self.theme_form.addRow(heading)
        font = self.font_editor(self.project.font, lambda value: self.set_project("font", value))
        font.setObjectName("global-font")
        self.theme_form.addRow("Font family", font)
        size = spin(self.project.fontSize, 8, 48)
        size.setSuffix(" px")
        size.setObjectName("global-font-size")
        size.valueChanged.connect(lambda value: self.set_project("fontSize", value))
        self.theme_form.addRow("Default text size", size)
        self.typography_sample = QLabel("Aa Bb  ·  012345")
        self.typography_sample.setMinimumHeight(52)
        sample_font = QFont(self.project.font)
        sample_font.setPixelSize(self.project.fontSize)
        self.typography_sample.setFont(sample_font)
        self.theme_form.addRow(self.typography_sample)
        use_global = QPushButton("Use global size for all bar widgets")
        use_global.clicked.connect(self.use_global_bar_size)
        self.theme_form.addRow(use_global)
        hint = QLabel("Select a widget → Properties for its own font, size, weight and colors. Global size applies where Text size is Global; desktop cards keep their larger defaults. Increase bar height for large text.")
        hint.setWordWrap(True)
        self.theme_form.addRow(hint)
        button = QPushButton("Import palette JSON…")
        button.clicked.connect(self.load_palette)
        self.theme_form.addRow(button)
        note = QLabel("pywal / matugen / flat JSON\nColors: #RRGGBB or #AARRGGBB")
        note.setWordWrap(True)
        self.theme_form.addRow(note)

    def set_project(self, key, value):
        old = getattr(self.project, key)
        if old == value:
            return
        setattr(self.project, key, value)
        try:
            self.project.validate()
        except ValueError as error:
            setattr(self.project, key, old)
            self.status.setText(str(error))
            return
        if key in ("barStyle", "height", "radius", "margin", "opacity", "borderWidth", "font", "padding", "spacing", "widgetPadding"):
            self.project.theme = "custom"
        self.changed()

    def use_global_bar_size(self):
        for widget in self.project.widgets:
            widget.props["fontSize"] = 0
        self.select(self.selected)
        self.changed()

    def choose_theme(self, theme_id):
        use_theme(self.project, theme_id)
        self.build_settings()
        self.build_theme()
        self.changed()

    def set_theme_color(self, key, value):
        if self.project.colors[key] == value:
            return
        self.project.colors[key] = value
        self.project.theme = "custom"
        self.changed()

    def set_color(self, key, editor):
        old = self.project.colors[key]
        self.project.colors[key] = editor.text()
        try:
            self.project.validate()
            editor.setStyleSheet("")
            self.changed()
        except ValueError as error:
            self.project.colors[key] = old
            editor.setStyleSheet("border: 1px solid #f38ba8")
            self.status.setText(str(error))

    def reset_theme(self):
        self.choose_theme("midnight")

    def load_palette(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import palette", "", "JSON (*.json)")
        if path:
            try:
                self.project.colors = import_palette(Path(path))
                self.project.theme = "custom"
                self.build_theme()
                self.changed()
            except (OSError, ValueError, TypeError, AttributeError) as error:
                self.error(error)

    def changed(self, schedule_preview=True, record_history=True):
        self.canvas.update()
        self.desktop_canvas.update()
        self.update_summary()
        sample_font = QFont(self.project.font)
        sample_font.setPixelSize(self.project.fontSize)
        self.typography_sample.setFont(sample_font)
        for theme_id, button in self.theme_buttons.items():
            button.selected = self.project.theme == theme_id and theme_matches(self.project, theme_id)
            button.setChecked(button.selected)
            button.update()
        current = self.project.to_json()
        if record_history:
            self.history.record(current)
        self.undo_action.setEnabled(self.history.can_undo)
        self.redo_action.setEnabled(self.history.can_redo)
        self.update_document_title()
        same = current == self.applied_snapshot
        self.apply_button.setText("Applied" if same else "Re-apply" if self.applied_snapshot else "Apply")
        self.apply_button.setEnabled(not same)
        self.status.setText("Applied. Changes will appear after reboot." if same else "Unapplied changes. Preview is temporary; Apply writes files only.")
        self.advanced.setVisible(same)
        if self.preview_wanted and schedule_preview:
            self.debounce.start()

    def start_preview(self):
        self.commit_pending_edits()
        if any(w.id == "tray" and w.enabled for w in self.project.widgets):
            answer = QMessageBox.warning(
                self, "Preview system tray", "The preview tray can compete with your current shell's tray provider. Continue?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        self.preview_wanted = True
        self.restart_preview()

    def restart_preview(self):
        if not self.preview_wanted:
            return
        try:
            self.preview.start(self.project)
            self.stop_button.setEnabled(True)
            self.stop_button.show()
            self.preview_button.setEnabled(False)
            self.status.setText("Real Quickshell preview running in a private temporary folder.")
        except (OSError, RuntimeError, ValueError) as error:
            self.stop_preview()
            self.error(error)

    def stop_preview(self):
        self.debounce.stop()
        self.preview_wanted = False
        self.preview.stop()
        self.stop_button.setEnabled(False)
        self.stop_button.hide()
        self.preview_button.setEnabled(True)

    def check_preview(self):
        process = self.preview.process
        if process and process.poll() is not None:
            output = self.preview.log()
            code = process.returncode
            self.stop_preview()
            self.logs.setPlainText(output or f"Quickshell exited with code {code}.")
            self.diagnostics.setChecked(True)
            self.status.setText("Preview stopped. See diagnostics below.")

    def apply_project(self):
        self.commit_pending_edits()
        try:
            target, backup = apply(self.project)
            self.applied_snapshot = self.project.to_json()
            self.changed(schedule_preview=False)
            self.advanced.setText(
                f"Written to {target}. "
                + (f"Backup: {backup}. " if backup else "")
                + f"Requires this config in your compositor's autostart. Advanced: after stopping your current shell manually, run `quickshell -c {self.project.name}`. QSGen never executes this command."
            )
            self.advanced.show()
        except (OSError, ValueError) as error:
            self.error(error)

    def export_project(self):
        self.commit_pending_edits()
        path, _ = QFileDialog.getSaveFileName(self, "Export config folder (choose a folder name)", str(Path.home() / self.project.name), options=QFileDialog.DontConfirmOverwrite)
        if not path:
            return
        target = Path(path)
        if target.exists() and QMessageBox.question(
            self, "Replace exported folder?",
            "The existing folder will be backed up before replacement. Continue?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        try:
            backup = install(generate(self.project), target)
            self.status.setText(f"Exported to {target}." + (f" Backup: {backup}" if backup else "") + " Validating…")
            job = LintJob(target)
            job.signals.done.connect(self.show_diagnostics)
            job.signals.done.connect(lambda _: self.status.setText(f"Exported to {target}. Validation finished; see diagnostics."))
            self.jobs.append(job)
            QThreadPool.globalInstance().start(job)
        except (OSError, ValueError) as error:
            self.error(error)

    def save_project(self):
        if self.project_path is None:
            return self.save_project_as()
        return self.write_project(self.project_path)

    def save_project_as(self):
        self.commit_pending_edits()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save QSGen project", str(self.project_path or Path.home() / "bar.qsgen.json"), "JSON (*.json)",
        )
        if path:
            return self.write_project(Path(path))
        return False

    def write_project(self, path):
        self.commit_pending_edits()
        try:
            text = self.project.to_json()
            from PySide6.QtCore import QIODevice, QSaveFile
            output = QSaveFile(str(path))
            if not output.open(QIODevice.WriteOnly):
                raise OSError(output.errorString())
            data = text.encode("utf-8")
            if output.write(data) != len(data):
                output.cancelWriting()
                raise OSError(output.errorString())
            if not output.commit():
                raise OSError(output.errorString())
            self.project_path = Path(path)
            self.saved_snapshot = text
            self.status.setText(f"Project saved to {path}")
            self.update_document_title()
            return True
        except (OSError, ValueError) as error:
            self.error(error)
            return False

    def can_discard(self):
        self.commit_pending_edits()
        if self.project.to_json() == self.saved_snapshot:
            return True
        answer = QMessageBox.question(
            self, "Unsaved project", "Save project edits before continuing? Applied/exported files are unaffected.",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save,
        )
        return self.save_project() if answer == QMessageBox.Save else answer == QMessageBox.Discard

    def open_project(self):
        if not self.can_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open QSGen project", "", "JSON (*.json)")
        if path:
            try:
                project = Project.from_json(Path(path).read_text())
                self.stop_preview()
                self.project = project
                self.project_path = Path(path)
                self.saved_snapshot = project.to_json()
                self.history.reset(self.saved_snapshot)
                self.selected = None
                self.refresh()
                self.changed()
            except (OSError, ValueError, TypeError, KeyError) as error:
                self.error(error)

    def error(self, error):
        self.status.setText(str(error))
        self.logs.setPlainText(str(error))
        self.diagnostics.setChecked(True)

    def update_document_title(self):
        dirty = self.project.to_json() != self.saved_snapshot
        label = self.project_path.name if self.project_path else self.project.name
        self.setWindowTitle(f"{'* ' if dirty else ''}{label} — QSGen")

    def commit_pending_edits(self):
        # Keyboard shortcuts need not move focus, unlike a mouse click on Save.
        # QLineEdit and spin boxes commit pending values when focus leaves.
        focused = QApplication.focusWidget()
        if focused and self.isAncestorOf(focused):
            focused.clearFocus()

    def show_diagnostics(self, text):
        self.logs.setPlainText(text)
        self.diagnostics.setChecked(True)

    def closeEvent(self, event):
        if not self.can_discard():
            event.ignore()
            return
        self.stop_preview()
        QThreadPool.globalInstance().waitForDone(31000)
        event.accept()
