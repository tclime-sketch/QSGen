from __future__ import annotations

import copy
import json
import os
import shlex
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QColor, QDesktopServices, QFont, QGuiApplication, QPalette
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
    QLayout,
    QLineEdit,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..bar_design import item_role
from ..caelestia import BAR_KEYS
from ..clock_dials import FORMATS
from ..desktop import clamp_geometry, place_widget, resize_desktop, style_target, visualizer_edge
from ..desktop_styles import DESKTOP_APPEARANCES, DESKTOP_STYLES
from ..faces import WIDGET_FACES
from ..generator import generate
from ..hct import SCHEMES
from ..history import ProjectHistory
from ..intrinsic_motion import MOTION_PATTERNS, motion_pattern
from ..material import apply_material_bar, material_tokens, resolved_face
from ..model import (
    COMPOSITORS,
    DESKTOP,
    DESKTOP_SPECS,
    INSTANCE_SLOTS,
    ITEM_STYLES,
    SCHEMA,
    WIDGETS,
    ZONES,
    Project,
    Widget,
    import_palette,
    properties,
    validate_value,
)
from ..preferences import DEFAULTS, SHORTCUTS, load_preferences, preferences, save_preferences
from ..preview import Preview
from ..services import apply, install, lint
from ..settings import merge_settings
from ..shadow import SHADOW, SHADOW_MEDIA, natural_size
from ..themes import BAR_STYLES, LAYOUTS, THEMES, WALLPAPERS, theme_matches, use_layout, use_theme
from .appearance import ThemeButton
from .desktop import DesktopCanvas
from .desktop_library import DesktopLibrary
from .icons import icon
from .layout import BarCanvas, BarPresetBox, WidgetList
from .material_components import MaterialButton as QPushButton
from .material_components import PageMotion, load_typeface
from .material_style import stylesheet
from .scene_frames import SceneFrames
from .settings import SettingsWindow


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
    if isinstance(content.layout(), QFormLayout):
        # Long inspectors must scroll, not compress controls until they are unusable.
        content.layout().setSizeConstraint(QLayout.SetMinimumSize)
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
        # Release the native child/widget tree on close, rather than leaving
        # signal cycles for PySide's interpreter-shutdown cleanup to unravel.
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.project = Project()
        load_typeface()
        self._materialRoles=material_tokens(self.project)
        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            self.project.compositor = "Hyprland"
        elif os.environ.get("NIRI_SOCKET"):
            self.project.compositor = "Niri"
        if QGuiApplication.platformName() == "wayland" and self.screen():
            screen = self.screen()
            self.project.screenName = screen.name()
            self.project.desktopWidth = screen.geometry().width()
            self.project.desktopHeight = screen.geometry().height()
        self.editing_desktop = False
        self.selected = "clock"
        self.project_path = None
        self.saved_snapshot = self.project.to_json()
        self.history = ProjectHistory(self.saved_snapshot)
        self.applied_snapshot = None
        self.preferences = load_preferences()
        self.settings_draft = None
        self.settings_session = {}
        self.preview = Preview()
        self.scene_frames = SceneFrames()
        self.settings_window = SettingsWindow(self)
        self.settings_window.failed.connect(self.error)
        self.settings_window.discarded.connect(self.discard_settings)
        self.preview_wanted = False
        self.jobs = []
        self.setWindowTitle(f"QSGen {__version__} · Quickshell Config Generator")
        self.resize(1440, 900)
        self.setMinimumSize(1080, 720)
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.timeout.connect(self.restart_preview)
        self.monitor = QTimer(self)
        self.monitor.setInterval(16)
        self.monitor.timeout.connect(self.check_preview)
        self.monitor.start()
        self.build()
        self.configure_editor()
        self.refresh()
        self.update_document_title()

    def build(self):
        file_menu = self.menuBar().addMenu("File")
        self.actions_by_key = {}
        for key, slot in [
            ("open", self.open_project), ("save", self.save_project),
            ("saveAs", self.save_project_as), ("export", self.export_project),
            ("undo", self.undo_project), ("redo", self.redo_project),
            ("settings", self.open_settings), ("preview", self.toggle_preview),
            ("bar", lambda: self.workspace.setCurrentIndex(0)),
            ("desktop", lambda: self.workspace.setCurrentIndex(1)),
            ("themes", lambda: self.workspace.setCurrentIndex(2)),
            ("search", self.focus_search), ("pulse", self.open_pulse_studio),
            ("dark", lambda: self.dark_mode.click()), ("diagnostics", lambda: self.diagnostics.toggle()),
        ]:
            action = QAction(SHORTCUTS[key][0], self)
            action.triggered.connect(slot)
            self.actions_by_key[key] = action
            self.addAction(action)
            if key == "undo":
                file_menu.addSeparator()
            if key in ("open", "save", "saveAs", "export", "undo", "redo", "settings"):
                file_menu.addAction(action)
        self.undo_action = self.actions_by_key["undo"]
        self.undo_action.setEnabled(False)
        self.redo_action = self.actions_by_key["redo"]
        self.redo_action.setEnabled(False)
        self.menuBar().hide()
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(12, 12, 12, 10)
        outer.setSpacing(12)
        self.setCentralWidget(root)
        header_surface = QWidget()
        header_surface.setObjectName("header")
        header = QHBoxLayout(header_surface)
        header.setContentsMargins(20, 10, 14, 10)
        self.brand_mark = QLabel()
        self.brand_mark.setPixmap(icon("launcher", self._materialRoles["primary"], 26).pixmap(26, 26))
        header.addWidget(self.brand_mark)
        title = QLabel("QSGen")
        title.setObjectName("title")
        header.addWidget(title)
        self.version_label=QLabel(__version__)
        self.version_label.setObjectName("muted")
        self.version_label.setToolTip("Running application version")
        header.addWidget(self.version_label)
        separator = QLabel("  ·  ")
        separator.setObjectName("muted")
        header.addWidget(separator)
        self.shell_choice = QComboBox()
        self.shell_choice.setObjectName("project-shell-mode")
        self.shell_choice.addItems(["QSGen", "Caelestia"])
        self.shell_choice.setAccessibleName("Project shell")
        self.shell_choice.setToolTip("Choose the project's shell. Your desktop widgets and saved QSGen bar are preserved.")
        self.shell_choice.currentTextChanged.connect(self.choose_shell)
        shell_strip = QHBoxLayout()
        shell_strip.addWidget(QLabel("Project shell"))
        shell_strip.addWidget(self.shell_choice)
        self.shell_description = QLabel()
        self.shell_description.setObjectName("muted")
        self.shell_description.setWordWrap(True)
        shell_strip.addWidget(self.shell_description, 1)
        self.shell_controls = QPushButton("Shell settings")
        self.shell_controls.setObjectName("shell-controls")
        self.shell_controls.setToolTip("Configure the selected shell; Caelestia opens its original Nexus controls.")
        self.shell_controls.clicked.connect(self.open_settings)
        shell_strip.addWidget(self.shell_controls)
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
        for action, glyph in ((self.undo_action, "undo"), (self.redo_action, "redo")):
            button = QToolButton()
            action.setIcon(icon(glyph))
            button.setDefaultAction(action)
            button.setIcon(icon(glyph))
            button.setObjectName("ghost")
            header.addWidget(button)
        self.summary = QLabel()
        self.summary.setObjectName("chip")
        header.addStretch()
        self.pulse_button=QPushButton("Pulse Studio")
        self.pulse_button.setIcon(icon("visualizer"))
        self.pulse_button.clicked.connect(self.open_pulse_studio)
        header.addWidget(self.pulse_button)
        self.dark_mode=QPushButton("Dark mode")
        self.dark_mode.setObjectName("dark-mode")
        self.dark_mode.setCheckable(True)
        self.dark_mode.setIcon(icon("dark"))
        self.dark_mode.setAccessibleName("Dark mode")
        self.dark_mode.setToolTip("Switch the whole editor and generated Material theme between light and dark. Saved with the project.")
        self.dark_mode.clicked.connect(lambda checked:self.set_project("materialTone","Dark" if checked else "Light"))
        header.addWidget(self.dark_mode)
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
        outer.addLayout(shell_strip)
        splitter = QSplitter()
        self.splitter = splitter
        splitter.setChildrenCollapsible(False)
        body=QHBoxLayout()
        body.setSpacing(10)
        navigation=QWidget()
        navigation.setObjectName("navigation-rail")
        navigation.setFixedWidth(76)
        rail=QVBoxLayout(navigation)
        rail.setContentsMargins(2,14,2,14)
        rail.setSpacing(8)
        self.navigation_buttons=[]
        nav_group=QButtonGroup(self)
        for index,(label,glyph) in enumerate((("Bar","activeWindow"),("Desktop","workspaces"),("Themes","palette"))):
            button=QPushButton(label)
            button.setObjectName("navigation")
            button.setCheckable(True)
            button.setIcon(icon(glyph))
            button.setFixedSize(72,78)
            button.setToolTip(label+" workspace")
            button.clicked.connect(lambda _,i=index:self.workspace.setCurrentIndex(i))
            nav_group.addButton(button)
            self.navigation_buttons.append(button)
            rail.addWidget(button)
        self.navigation_buttons[0].setChecked(True)
        rail.addStretch()
        self.settings_button = QPushButton("Settings")
        self.settings_button.setObjectName("navigation")
        self.settings_button.setProperty("glyph", "controlcenter")
        self.settings_button.setFixedSize(72, 78)
        self.settings_button.setIcon(icon("controlcenter"))
        self.settings_button.clicked.connect(self.open_settings)
        rail.addWidget(self.settings_button)
        body.addWidget(navigation)
        body.addWidget(splitter,1)
        outer.addLayout(body,1)

        library = QWidget()
        library.setObjectName("panel")
        library.setMinimumWidth(218)
        library.setMaximumWidth(286)
        layout = QVBoxLayout(library)
        layout.setContentsMargins(14, 18, 14, 14)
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
        self.desktop_library = DesktopLibrary(self.project)
        self.desktop_library.chosen.connect(self.choose_desktop_style)
        self.desktop_library.copyRequested.connect(self.add_copy)
        self.desktop_library.hide()
        layout.addWidget(self.desktop_library, 1)
        note = QLabel("Drag a widget into a zone.\nSpace toggles the selected item.")
        self.library_note = note
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        splitter.addWidget(library)

        self.workspace = QTabWidget()
        self.workspace.setDocumentMode(True)
        self.workspace.tabBar().setDrawBase(False)
        self.workspace.tabBar().hide()  # Navigation rail owns the destinations.
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(12, 12, 12, 0)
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
        position_surface.setObjectName("segments")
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
        self.bar_composition = QWidget()
        self.bar_composition.setLayout(presets)
        center_layout.addWidget(self.bar_composition)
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
            zone_list.setObjectName("zone")
            zone_list.moved.connect(self.move_widget)
            zone_list.itemClicked.connect(lambda item: self.inspect_widget(item.data(Qt.UserRole)))
            zone_list.itemChanged.connect(self.toggle_zone_widget)
            self.zone_lists[zone] = zone_list
            column.addWidget(zone_list)
            zone_row.addLayout(column)
        self.bar_zones = QWidget()
        self.bar_zones.setLayout(zone_row)
        center_layout.addWidget(self.bar_zones)
        tip = QLabel("Drag to reorder. Preview is isolated from your installed shell.")
        tip.setWordWrap(True)
        tip.setObjectName("muted")
        self.shell_tip = tip
        center_layout.addWidget(tip)
        notice_row = QHBoxLayout()
        self.bar_notice = QLabel()
        self.bar_notice.setWordWrap(True)
        self.bar_notice.setObjectName("muted")
        notice_row.addWidget(self.bar_notice, 1)
        desktop_action = QPushButton("Add desktop widgets")
        desktop_action.setObjectName("shell-add-desktop-widgets")
        desktop_action.clicked.connect(lambda: self.workspace.setCurrentIndex(1))
        notice_row.addWidget(desktop_action)
        self.shell_desktop_action = desktop_action
        self.quick_bar=BarPresetBox()
        self.quick_bar.setObjectName("bar-quick-preset")
        notice_row.addWidget(self.quick_bar)
        configure = QPushButton("Configure bar")
        self.configure_bar_action = configure
        configure.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        notice_row.addWidget(configure)
        center_layout.addLayout(notice_row)
        self.workspace.addTab(center, "Bar")
        desktop_page = QWidget()
        desktop_layout = QVBoxLayout(desktop_page)
        desktop_layout.setContentsMargins(12, 12, 12, 0)
        desktop_heading=QLabel("Desktop")
        desktop_heading.setObjectName("workspace-title")
        heading_row=QHBoxLayout()
        heading_row.addWidget(desktop_heading)
        self.card_picker=QComboBox()
        self.card_picker.setObjectName("desktop-instances")
        self.card_picker.setAccessibleName("Desktop widgets and copies")
        self.card_picker.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.card_picker.setMinimumContentsLength(12)
        self.card_picker.activated.connect(lambda index:self.inspect_widget(self.card_picker.itemData(index)))
        heading_row.addWidget(self.card_picker,1)
        desktop_layout.addLayout(heading_row)
        desktop_caption=QLabel("Select a card to restyle it, or add another copy from the library.")
        desktop_caption.setObjectName("muted")
        desktop_layout.addWidget(desktop_caption)
        output_tools = QHBoxLayout()
        output_tools.addWidget(QLabel("Output"))
        self.desktop_output = QComboBox()
        self.desktop_output.setMinimumWidth(100)
        self.desktop_output.setToolTip("The bar and cards share this output. Matching its logical size makes editor positions match live preview.")
        self.desktop_output.currentIndexChanged.connect(self.desktop_output_changed)
        output_tools.addWidget(self.desktop_output, 1)
        use_screen = QPushButton("Use editor's screen")
        use_screen.setToolTip("Use the monitor containing this editor and match its logical resolution.")
        use_screen.clicked.connect(self.use_editor_screen)
        output_tools.addWidget(use_screen)
        desktop_layout.addLayout(output_tools)
        desktop_tools = QHBoxLayout()
        self.desktop_resolution = QComboBox()
        for width, height in ((1920, 1080), (1366, 768), (2560, 1440), (3840, 2160)):
            self.desktop_resolution.addItem(f"{width} × {height}", (width, height))
        self.desktop_resolution.currentIndexChanged.connect(self.desktop_resolution_changed)
        desktop_tools.addWidget(self.desktop_resolution)
        self.desktop_style = QComboBox()
        self.desktop_style.addItems(["Soft", "Glass", "Outline"])
        self.desktop_style.setToolTip("Shared appearance for Global / custom cards. Individual presets override this. Glass is translucent, not compositor blur.")
        self.desktop_style.currentTextChanged.connect(lambda value: self.set_project("desktopStyle", value))
        self.desktop_style.hide()  # Legacy JSON field, no alternate visual system.
        motion_button=QPushButton("Replay motion")
        motion_button.setToolTip("Replay the editor's illustrated widget animations. No shell is launched and no project content is changed.")
        motion_button.clicked.connect(lambda:self.desktop_canvas.replay_motion())
        desktop_tools.addWidget(motion_button)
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
        self.desktop_canvas.stylePlaced.connect(self.choose_desktop_style)
        self.desktop_canvas.geometryChanged.connect(self.set_desktop_geometry)
        self.desktop_canvas.geometryPreview.connect(self.preview_desktop_geometry)
        self.desktop_canvas.removed.connect(lambda key: self.set_enabled(key, False))
        desktop_layout.addWidget(self.desktop_canvas, 1)
        self.desktop_note = QLabel()
        self.desktop_note.setObjectName("muted")
        self.desktop_note.setWordWrap(True)
        desktop_layout.addWidget(self.desktop_note)
        self.workspace.addTab(desktop_page, "Desktop")
        themes_page = QWidget()
        themes_layout = QVBoxLayout(themes_page)
        themes_layout.setContentsMargins(10, 18, 10, 10)
        themes_heading = QLabel("Make it feel like you.")
        themes_heading.setStyleSheet("font-size: 30px; font-weight: 650;")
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
        self.tabs.setMaximumWidth(364)
        self.tabs.setObjectName("inspector")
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
        self.tabs.addTab(scroll(self.settings), "General")
        self.theme = QWidget()
        self.theme_form = QFormLayout(self.theme)
        self.theme_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.theme_form.setContentsMargins(14, 16, 12, 12)
        self.theme_form.setVerticalSpacing(12)
        self.tabs.addTab(scroll(self.theme), "Palette")
        splitter.addWidget(self.tabs)
        splitter.setSizes([242, 760, 328])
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
        self.setStyleSheet(stylesheet(self._materialRoles))
        self._materialPaletteApplied=False
        self.refresh_material_style()
        self.workspace_motion=PageMotion(self.workspace)
        self.inspector_motion=PageMotion(self.tabs)
        self.workspace.currentChanged.connect(self.workspace_changed)
        self.workspace.currentChanged.connect(lambda index:self.navigation_buttons[index].setChecked(True))

    def configure_editor(self):
        self.debounce.setInterval(self.preferences["previewDelay"])
        self.desktop_snap.setChecked(self.preferences["snap"])
        for key, action in self.actions_by_key.items():
            bindings = [self.preferences["key."+key]]
            if key == "redo":
                bindings.append(self.preferences["key.redoAlt"])
            bindings = [s for s in bindings if s]
            action.setShortcuts(bindings)
            action.setToolTip(" · ".join([action.text(), *bindings]))
        for button, key in [(self.settings_button, "settings"), (self.pulse_button, "pulse"),
                            (self.preview_button, "preview"), (self.stop_button, "preview"),
                            *zip(self.navigation_buttons, ("bar", "desktop", "themes"))]:
            button.setToolTip(self.actions_by_key[key].toolTip())

    def focus_search(self):
        field = self.theme_search if self.workspace.currentIndex() == 2 else self.search
        field.setFocus()
        field.selectAll()

    def toggle_preview(self):
        if self.preview_wanted:
            self.stop_preview()
        else:
            self.start_preview()

    def refresh(self):
        self.sync_settings_editor_changes()
        self.refresh_material_style()
        source = self.project.desktopWidgets if self.editing_desktop else self.project.widgets
        if self.selected and not any(w.key==self.selected for w in source):
            self.selected=next((w.key for w in source if w.id==self.selected.partition("_")[0]),None)
        self.card_picker.clear()
        for card in self.project.desktopWidgets:
            title="DarkShadow’s Shell" if card.id in SHADOW else WIDGET_FACES[card.id][resolved_face(card)]["name"]
            label=(SHADOW if card.id in SHADOW else WIDGETS)[card.id]["label"]
            state="" if card.enabled else " (disabled)"
            self.card_picker.addItem(f"{label} {card.instance} · {title}{state}",card.key)
        self.card_picker.setVisible(bool(self.project.desktopWidgets))
        self.palette.blockSignals(True)
        self.palette.clear()
        for widget_id, schema in WIDGETS.items():
            if self.editing_desktop and widget_id not in DESKTOP:
                continue
            widget = next((w for w in source if w.key == widget_id), None)
            item = QListWidgetItem(f"{schema['label']}\n{schema['category']}")
            item.setData(Qt.UserRole, widget_id)
            item.setToolTip(schema.get("description", schema["label"]) + "\n" + schema.get("requires", ""))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled)
            item.setCheckState(Qt.Checked if widget and widget.enabled else Qt.Unchecked)
            self.palette.addItem(item)
        self.palette.blockSignals(False)
        self.palette.setVisible(not self.editing_desktop)
        self.desktop_library.setVisible(self.editing_desktop)
        self.desktop_library.sync(self.project, self.selected if self.editing_desktop else None)
        self.library_count.setText(str(len(DESKTOP_SPECS) if self.editing_desktop else len(WIDGETS)))
        self.library_note.setText("Choose a style. Add up to three copies per widget." if self.editing_desktop else "Drag into a zone. Use Add copy in Properties for up to three of each.")
        self.desktop_canvas.project = self.project
        self.desktop_canvas.selection = self.selected if self.editing_desktop else None
        self.desktop_canvas.update()
        self.desktop_style.blockSignals(True)
        self.desktop_style.setCurrentText(self.project.desktopStyle)
        self.desktop_style.blockSignals(False)
        self.sync_desktop_resolution()
        self.sync_desktop_outputs()
        self.filter_library()
        self.refresh_zones()
        self.build_settings()
        self.build_theme()
        self.select(self.selected)
        self.update_summary()
        if self.settings_draft is not None:
            self.show_settings_draft(self.settings_draft)
        self.sync_bar_lock()
        if self.editing_desktop:
            QTimer.singleShot(0, self.ensure_desktop_scene)

    def sync_bar_lock(self):
        locked = (self.settings_draft or self.project).shellMode == "Caelestia"
        self.shell_choice.blockSignals(True)
        self.shell_choice.setCurrentText((self.settings_draft or self.project).shellMode)
        self.shell_choice.blockSignals(False)
        self.shell_controls.setText("Caelestia settings" if locked else "Shell settings")
        self.shell_description.setText(
            "Caelestia shell + QSGen desktop widgets · Hyprland"
            if locked else "QSGen bar + desktop widgets")
        self.configure_bar_action.setVisible(not locked)
        self.shell_tip.setText(
            "Real Caelestia shell · Open Caelestia settings for wallpaper, appearance and shell behavior. "
            "Add your QSGen widgets in Desktop. Preview never replaces your installed shell."
            if locked else "Drag to reorder. Preview is isolated from your installed shell.")
        self.workspace.widget(0).setEnabled(True)
        self.canvas.setEnabled(not locked and self.settings_draft is None)
        self.shell_desktop_action.setVisible(locked)
        self.palette.setEnabled(not locked)
        self.inspector.setEnabled(not locked or self.editing_desktop)
        for box in (self.quick_bar, self.material_bar):
            box.setEnabled(not locked)
        for key in BAR_KEYS | {"addBarControlcenter", "globalBarFontSize"}:
            for control in self.findChildren(QWidget, "general-"+key):
                control.setEnabled(not locked)
        for button in self.position_buttons.values():
            button.setEnabled(not locked)
        self.navigation_buttons[0].setText("Shell" if locked else "Bar")
        self.bar_zones.setVisible(not locked)
        self.bar_composition.setVisible(not locked)

    def bar_edit_blocked(self):
        if (self.settings_draft or self.project).shellMode != "Caelestia":
            return False
        self.status.setText("Caelestia owns the bar. Use the shell switcher above to edit your saved QSGen bar.")
        return True

    def refresh_material_style(self):
        tokens=material_tokens(self.project)
        if hasattr(self,"dark_mode"):
            self.dark_mode.setChecked(tokens["dark"])
            self.dark_mode.setIcon(icon("brightness" if tokens["dark"] else "dark",tokens["onSurface"]))
            self.dark_mode.setText("Dark mode")
            combo=self.findChild(QComboBox,"general-materialTone")
            if combo:
                combo.blockSignals(True)
                combo.setCurrentText(self.project.materialTone)
                combo.blockSignals(False)
        if tokens!=self._materialRoles or not getattr(self,"_materialPaletteApplied",False):
            self._materialRoles=tokens
            self.brand_mark.setPixmap(icon("launcher",tokens["primary"],26).pixmap(26,26))
            self.setStyleSheet(stylesheet(tokens))
            palette=QPalette()
            for role,key in ((QPalette.Window,"surface"),(QPalette.WindowText,"onSurface"),(QPalette.Base,"surfaceContainerLow"),
                             (QPalette.AlternateBase,"surfaceContainerHigh"),(QPalette.Text,"onSurface"),
                             (QPalette.Button,"secondaryContainer"),(QPalette.ButtonText,"onSecondaryContainer"),
                             (QPalette.Highlight,"secondaryContainer"),(QPalette.HighlightedText,"onSecondaryContainer"),
                             (QPalette.ToolTipBase,"inverseSurface"),(QPalette.ToolTipText,"inverseOnSurface")):
                palette.setColor(role,QColor(tokens[key]))
            self.setPalette(palette)
            self._materialPaletteApplied=True

    def filter_library(self, *_):
        query = self.search.text().strip().casefold()
        category = self.category.currentText()
        self.desktop_library.filter(query, category)
        for index in range(self.palette.count()):
            item = self.palette.item(index)
            schema = WIDGETS[item.data(Qt.UserRole)]
            searchable = " ".join((schema["label"], schema["category"], schema.get("description", ""))).casefold()
            item.setHidden(bool(query and query not in searchable) or (category != "All categories" and category != schema["category"]))

    def update_summary(self):
        current = self.settings_draft or self.project
        count = sum(w.enabled for w in current.widgets)
        cards = sum(w.enabled for w in current.desktopWidgets)
        self.summary.setText(f"Caelestia · {cards} desktop · {current.compositor}" if current.shellMode == "Caelestia"
                             else f"{count} bar · {cards} desktop  ·  {current.compositor}")
        self.project_menu.setText(self.project.name)
        if hasattr(self, "current_theme_button"):
            preset = THEMES.get(self.project.theme, {}) if theme_matches(self.project, self.project.theme) else {}
            self.current_theme_button.setText(preset.get("label", "Custom palette") + "  ·  " + self.project.barStyle.capitalize())
        self.bar_notice.setText("Caelestia owns the bar · QSGen bar editors are locked; desktop widgets remain editable."
                                if current.shellMode == "Caelestia" else
                                "Choose Hyprland/Niri in Bar settings for working workspaces." if self.project.compositor == "generic Wayland"
                                else f"{self.project.compositor} workspaces · Apps opens the built-in launcher · clock opens calendar")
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

    def open_settings(self):
        self.commit_pending_edits()
        if self.settings_window.temp:
            self.status.setText("QSGen Settings is already open for this project.")
            return
        self.settings_window.open(
            self.project, preferences=self.preferences | {"snap": self.desktop_snap.isChecked()},
            preview=self.preview_wanted, playback=self.preview.playback, selected=self.selected,
        )
        self.sync_bar_lock()

    def choose_shell(self, mode):
        if mode not in ("QSGen", "Caelestia"):
            return
        if self.settings_window.temp or self.settings_draft is not None:
            self.sync_bar_lock()
            self.status.setText("Keep or discard the open Settings draft before switching shells.")
            return
        self.commit_pending_edits()
        if mode == self.project.shellMode:
            return
        self.project = merge_settings(self.project, self.project, {"shellMode": mode})
        self.canvas.live_frame = self.desktop_canvas.live_frame = None
        self.refresh()
        self.changed()
        # Enter the real shell workspace, not a settings-only mode. Scene
        # startup remains explicit through Desktop/Preview, as before.
        if mode == "Caelestia":
            self.workspace.setCurrentIndex(1)
            self.ensure_desktop_scene()

    def show_settings_draft(self, draft):
        previous_mode = self.desktop_canvas.project.shellMode
        self.settings_draft = draft
        for canvas in (self.canvas, self.desktop_canvas):
            canvas.project = draft or self.project
            canvas.setEnabled(canvas is self.desktop_canvas or (
                draft is None and self.project.shellMode != "Caelestia"))
            canvas.animate()
            canvas.update()
        self.sync_bar_lock()
        self.update_summary()
        if previous_mode != (draft or self.project).shellMode:
            self.desktop_canvas.live_frame = None
            QTimer.singleShot(0, self.ensure_desktop_scene)

    def ensure_desktop_scene(self):
        current = self.settings_draft or self.project
        if (self.editing_desktop and current.shellMode == "Caelestia"
                and not self.preview_wanted and QGuiApplication.platformName() != "offscreen"):
            if self.settings_draft is not None:
                self.settings_session.setdefault("preview", False)
            self.preview_wanted = True
            self.restart_preview()

    def sync_settings_editor_changes(self):
        if self.settings_draft is None:
            return
        original = getattr(self, "_settings_original", None)
        if original is not None:
            candidate = merge_settings(self.project, original, self._settings_changes)
            self.show_settings_draft(candidate)

    def use_settings(self, original, changes, *, keep=True):
        if keep:
            self.commit_pending_edits()
        editor = {k: v for k, v in changes.items() if k in DEFAULTS}
        session = {k: v for k, v in changes.items() if k in ("preview", "playback")}
        if not all(type(v) is bool for v in session.values()):
            raise ValueError("Invalid preview switch")
        prefs = preferences(self.preferences | {"snap": self.desktop_snap.isChecked()} | editor)
        patch = {k: v for k, v in changes.items() if k not in editor and k not in session}
        candidate = merge_settings(self.project, original, patch)
        self._settings_original = original
        self._settings_changes = patch
        states = {"preview": self.preview_wanted, "playback": self.preview.playback}
        target = states | self.settings_session | session
        if (candidate.shellMode != "Caelestia" and target["preview"] and any(w.id == "tray" and w.enabled for w in candidate.widgets)
                and not (self.preview_wanted and any(w.id == "tray" and w.enabled for w in self.project.widgets))):
            raise ValueError("Stop preview, keep the tray change, then start Live preview from the editor.")
        if keep and editor:
            save_preferences(prefs)
        for key in session:
            self.settings_session.setdefault(key, states[key])
        redraw = (self.settings_draft or self.project) != candidate or target["playback"] != self.preview.playback
        self.preview.playback = target["playback"]
        if keep:
            self.settings_session.clear()
            if editor:
                self.preferences = prefs
                self.configure_editor()
            self.project = candidate
            self.show_settings_draft(None)
            self.refresh()
            self.changed(schedule_preview=False)
        else:
            self.show_settings_draft(candidate if patch else None)
            self.status.setText("Settings draft · Desktop widgets remain editable · Keep or discard shell changes in Settings.")
        if self.preview_wanted != target["preview"]:
            if target["preview"]:
                self.preview_wanted = True
                self.restart_preview()
            else:
                self.stop_preview()
        elif self.preview_wanted and redraw:
            self.debounce.start()
        # Report actual auto-placement, fitted dimensions and proportional
        # native sizes without turning them into explicit edits on the next pass.
        return {f"desktop.{card.key}.{key}": getattr(card, key)
                for card in candidate.desktopWidgets for key in ("x", "y", "width", "height")}

    def discard_settings(self):
        redraw = self.settings_draft is not None or "playback" in self.settings_session
        self.show_settings_draft(None)
        self.preview.playback = self.settings_session.get("playback", self.preview.playback)
        wanted = self.settings_session.get("preview", self.preview_wanted)
        self.settings_session.clear()
        self.sync_bar_lock()
        if not wanted and self.preview_wanted:
            self.stop_preview()
        elif wanted and not self.preview_wanted:
            self.preview_wanted = True
            self.debounce.start()
        elif wanted and redraw:
            self.debounce.start()
        self.status.setText("Settings closed · No draft changes kept.")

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
        if not any(w.key == self.selected for w in source):
            self.selected = next((w.key for w in source if w.enabled), None)
        self.refresh()
        if desktop:
            QTimer.singleShot(0, self.ensure_desktop_scene)

    def add_library_widget(self, item):
        key = item.data(Qt.UserRole)
        if self.editing_desktop:
            self.place_desktop(key)
        else:
            self.move_widget(key, WIDGETS[key]["zone"], 999)

    def inspect_widget(self, key):
        self.select(key)
        self.tabs.setCurrentIndex(0)

    def add_copy(self, role, appearance=None):
        if not self.editing_desktop and self.bar_edit_blocked():
            return
        source=self.project.desktopWidgets if self.editing_desktop else self.project.widgets
        siblings=[w for w in source if w.id==role]
        slot=next((i for i in INSTANCE_SLOTS if all(w.instance!=i for w in siblings)),None)
        if not siblings or slot is None:
            return
        original=next((w for w in siblings if w.key==self.selected),siblings[0])
        if self.editing_desktop:
            widget=place_widget(self.project,role,instance=slot)
            if role in SHADOW:
                widget.x,widget.y,widget.width,widget.height=clamp_geometry(
                    self.project,original,widget.x,widget.y,original.width,original.height)
            else:
                used={resolved_face(w) for w in siblings}
                widget.appearance=appearance or next(k for k in WIDGET_FACES[role] if k not in used)
        else:
            def treatment(style):
                return "outline" if style=="Outline" else item_role(self.project,role,style)
            used={treatment(w.itemStyle) for w in siblings}
            style=next(k for k in ("Filled","Outline","Tonal") if treatment(k) not in used)
            widget=Widget(role,original.zone,instance=slot,itemStyle=style)
            source.insert(source.index(original)+1,widget)
        widget.props=copy.deepcopy(original.props)
        if role=="visualizer":
            widget.props["waveShape"]="Preset"
        self.selected=widget.key
        self.refresh()
        self.tabs.setCurrentIndex(0)
        self.changed()

    def desktop_target(self, key, x=None, y=None):
        widget=style_target(self.project,key,self.selected)
        if not widget:
            widget=place_widget(self.project,key,x,y)
            if key not in SHADOW and self.project.desktopDesignLanguage=="Material 3 Expressive":
                widget.appearance="square"
        elif x is not None and y is not None and not widget.locked:
            widget.x,widget.y,widget.width,widget.height=clamp_geometry(
                self.project,widget,x,y,widget.width,widget.height,self.project.desktopGridSize if self.desktop_snap.isChecked() else 0)
        widget.enabled=True
        return widget

    def place_desktop(self, key, x=None, y=None):
        if key not in DESKTOP_SPECS:
            return
        self.selected = self.desktop_target(key,x,y).key
        self.refresh()
        self.tabs.setCurrentIndex(0)
        self.changed()

    def choose_desktop_style(self, key, style, x=None, y=None):
        if key in SHADOW and style == "global":
            return self.place_desktop(key, x, y)
        if style in DESKTOP_APPEARANCES:
            return self.choose_desktop_appearance(key, style, x, y)
        if key not in DESKTOP_STYLES or style not in DESKTOP_STYLES[key]:
            return
        # A style is a different rendering of the same card, not a new data store.
        widget = self.desktop_target(key, x, y)
        widget.style = style
        self.selected = widget.key
        self.refresh()
        self.tabs.setCurrentIndex(0)
        self.changed()
        self.desktop_canvas.replay_motion()

    def choose_desktop_appearance(self, key, appearance, x=None, y=None):
        if key not in DESKTOP_STYLES or appearance not in ("global", *DESKTOP_APPEARANCES):
            return
        widget = self.desktop_target(key, x, y)
        widget.appearance = appearance
        if key=="visualizer" and appearance!="global":
            widget.props["waveShape"]="Preset"
        # Choosing a preset must be visible even on cards with old custom overrides.
        # Content, typography, layout, dimensions, position and locks are untouched.
        widget.backgroundColor = widget.borderColor = ""
        widget.cornerRadius = widget.cardOpacity = widget.cardBorderWidth = -1
        self.selected = widget.key
        self.refresh()
        self.tabs.setCurrentIndex(0)
        self.changed()
        self.desktop_canvas.replay_motion()

    def preview_desktop_geometry(self, key, x, y, width, height):
        if self.preview_wanted:
            try:
                self.preview.update_geometry(self.settings_draft or self.project,
                                             (key,x,y,width,height))
            except OSError as error:
                self.error(error)

    def set_desktop_geometry(self, key, x, y, width, height):
        widget = next((w for w in self.project.desktopWidgets if w.key == key), None)
        if widget is None or widget.locked:
            return
        widget.x, widget.y, widget.width, widget.height = clamp_geometry(self.project, widget, x, y, width, height)
        self.preview_desktop_geometry(key,widget.x,widget.y,widget.width,widget.height)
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

    def recover_desktop_widget(self, key):
        widget = next((w for w in self.project.desktopWidgets if w.key == key), None)
        if widget is None or widget.locked:
            return
        # Explicit recovery, not an automatic rewrite of off-screen placement.
        width = min(widget.width, self.project.desktopWidth)
        height = min(widget.height, self.project.desktopHeight)
        self.set_desktop_geometry(key, max(0,(self.project.desktopWidth-width)//2),
                                  max(0,(self.project.desktopHeight-height)//2), width, height)

    def set_desktop_overflow(self, enabled):
        self.project.desktopAllowOverflow = enabled
        if not enabled:
            for widget in self.project.desktopWidgets:
                widget.x, widget.y, widget.width, widget.height = clamp_geometry(
                    self.project, widget, widget.x, widget.y, widget.width, widget.height)
        self.refresh()
        self.changed()

    def sync_desktop_resolution(self):
        self.desktop_resolution.blockSignals(True)
        value = (self.project.desktopWidth, self.project.desktopHeight)
        index = next((i for i in range(self.desktop_resolution.count()) if tuple(self.desktop_resolution.itemData(i)) == value), -1)
        if index == -1:
            self.desktop_resolution.addItem(f"{value[0]} × {value[1]}", value)
            index = self.desktop_resolution.count() - 1
        self.desktop_resolution.setCurrentIndex(index)
        self.desktop_resolution.blockSignals(False)

    def sync_desktop_outputs(self):
        self.desktop_output.blockSignals(True)
        self.desktop_output.clear()
        self.desktop_output.addItem("Automatic (first Quickshell output)", "")
        for screen in QGuiApplication.screens():
            geometry = screen.geometry()
            self.desktop_output.addItem(f"{screen.name() or 'Default'} · {geometry.width()} × {geometry.height()} logical px", screen.name())
        index = self.desktop_output.findData(self.project.screenName)
        if index < 0:
            self.desktop_output.addItem(f"{self.project.screenName} (disconnected; fallback to first output)", self.project.screenName)
            index = self.desktop_output.count() - 1
        self.desktop_output.setCurrentIndex(index)
        self.desktop_output.blockSignals(False)
        self.update_desktop_notice()

    def update_desktop_notice(self):
        screen = next((s for s in QGuiApplication.screens() if s.name() == self.project.screenName), None) if self.project.screenName else None
        mismatch = screen and (screen.geometry().width(), screen.geometry().height()) != (self.project.desktopWidth, self.project.desktopHeight)
        self.desktop_note.setText(
            "Reference size differs from the selected output: overflow is clipped; other cards are clamped. Reselect the output to match its logical size."
            if mismatch else "Choose the output you want to use. Cards use screen-local logical pixels, behind normal windows. Click the task field to type; Add or Enter creates a task."
        )

    def desktop_output_changed(self, index):
        name = self.desktop_output.itemData(index)
        if name is None:
            return
        screen = next((s for s in QGuiApplication.screens() if s.name() == name), None) if name else None
        try:
            if screen:
                resize_desktop(self.project, screen.geometry().width(), screen.geometry().height())
            self.project.screenName = name
            self.sync_desktop_resolution()
            self.select(self.selected)
            self.changed()
        except ValueError as error:
            self.error(error)
        self.sync_desktop_outputs()

    def use_editor_screen(self):
        screen = self.screen()
        if screen is None:
            return
        self.sync_desktop_outputs()
        index = self.desktop_output.findData(screen.name())
        if index >= 0:
            self.desktop_output.setCurrentIndex(index)
            # Reselecting the current output still matches a manually changed reference size.
            self.desktop_output_changed(index)

    def desktop_resolution_changed(self, index):
        value = self.desktop_resolution.itemData(index)
        if value:
            resize_desktop(self.project, *value)
            self.select(self.selected)
            self.changed()

    def add_starter_desktop(self):
        # Center the new composition, never recenter existing user placement.
        gap=24
        top=self.project.height+self.project.margin*2+32
        available=max(1,self.project.desktopHeight-top-32)
        factor=min(1,available/(420+260+gap))
        sizes={key:(DESKTOP[key]["width"],max(DESKTOP[key]["minHeight"],round(DESKTOP[key]["height"]*factor)))
               for key in ("clock","notes","todos","resources")}
        left=max(0,(self.project.desktopWidth-360*2-gap)//2)
        for column,keys in enumerate((("clock","notes"),("todos","resources"))):
            height=sum(sizes[key][1] for key in keys)+gap
            y=top+max(0,(available-height)//2)
            for key in keys:
                if not any(w.id==key for w in self.project.desktopWidgets):
                    widget=place_widget(self.project,key,left+column*(360+gap),y)
                    widget.appearance="nocturne"
                    widget.width,widget.height=sizes[key]
                y+=sizes[key][1]+gap
        self.selected = "clock"
        self.refresh()
        self.changed()

    def choose_layout(self):
        if self.bar_edit_blocked():
            return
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
            listing.project=self.project
            listing.blockSignals(True)
            listing.clear()
            for widget in self.project.widgets:
                if widget.zone != zone:
                    continue
                item = QListWidgetItem(WIDGETS[widget.id]["label"] + (f" · {widget.instance}" if widget.instance>1 else ""))
                item.setData(Qt.UserRole, widget.key)
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked if widget.enabled else Qt.Unchecked)
                listing.addItem(item)
                if widget.key == self.selected:
                    item.setSelected(True)
            listing.blockSignals(False)
        self.canvas.project = self.project
        self.quick_bar.match(self.project)
        self.canvas.update()

    def toggle_widget(self, item):
        if not self.editing_desktop and self.bar_edit_blocked():
            return
        widget_id = item.data(Qt.UserRole)
        if self.editing_desktop:
            widget = next((w for w in self.project.desktopWidgets if w.key == widget_id), None)
            if widget:
                widget.enabled = item.checkState() == Qt.Checked
            else:
                place_widget(self.project, widget_id)
            self.selected = widget_id
            self.refresh()
            self.changed()
            return
        widget = next((w for w in self.project.widgets if w.key == widget_id), None)
        if widget:
            widget.enabled = item.checkState() == Qt.Checked
        else:
            self.project.widgets.append(Widget(widget_id, WIDGETS[widget_id]["zone"]))
        self.selected = widget_id
        self.refresh_zones()
        self.select(widget_id)
        self.changed()

    def toggle_zone_widget(self, item):
        if self.bar_edit_blocked():
            return
        widget_id = item.data(Qt.UserRole)
        widget = next((w for w in self.project.widgets if w.key == widget_id), None)
        if widget:
            widget.enabled = item.checkState() == Qt.Checked
            self.refresh()
            self.changed()

    def move_widget(self, widget_id, zone, index):
        if self.bar_edit_blocked():
            return
        widget = next((w for w in self.project.widgets if w.key == widget_id), None)
        if widget is None:
            if widget_id not in WIDGETS:
                return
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

    def clear_form(self, form):
        if not hasattr(self, "_retired_editors"):
            self._retired_editors = QWidget(self)
            self._retired_editors.hide()

        def retire(item):
            if item is None:
                return
            widget = item.widget()
            if widget is not None:
                # A refresh can run inside this editor's own signal handler.
                # Detach the row now, but don't delete an active Qt sender.
                widget.blockSignals(True)
                widget.setObjectName("")
                for child in widget.findChildren(QWidget):
                    child.blockSignals(True)
                    child.setObjectName("")
                widget.hide()
                widget.setParent(self._retired_editors)
                widget.deleteLater()
            elif item.layout() is not None:
                layout = item.layout()
                while layout.count():
                    retire(layout.takeAt(0))
                layout.deleteLater()

        while form.rowCount():
            # Block stale editingFinished updates before moving focus. takeRow
            # transfers ownership without synchronously destroying its widgets.
            row = form.takeRow(0)
            retire(row.labelItem)
            retire(row.fieldItem)

    def select(self, widget_id):
        self.selected = widget_id
        if self.editing_desktop:
            self.desktop_library.sync(self.project, widget_id)
            self.card_picker.setCurrentIndex(self.card_picker.findData(widget_id))
        else:
            for listing in self.zone_lists.values():
                for i in range(listing.count()):
                    item=listing.item(i)
                    item.setSelected(item.data(Qt.UserRole)==widget_id)
        self.canvas.selection = widget_id
        self.canvas.update()
        self.desktop_canvas.selection = widget_id if self.editing_desktop else None
        self.desktop_canvas.update()
        self.clear_form(self.inspector_form)
        source = self.project.desktopWidgets if self.editing_desktop else self.project.widgets
        widget = next((w for w in source if w.key == widget_id), None)
        if not widget:
            label = QLabel("Add a desktop card from the library, then drag or resize it." if self.editing_desktop else "Enable or drag a widget to edit its properties.")
            label.setWordWrap(True)
            self.inspector_form.addRow(label)
            return
        count=sum(w.id==widget.id for w in source)
        native = widget.id in SHADOW
        schema = (SHADOW if native else WIDGETS)[widget.id]
        self.inspector_form.addRow(QLabel(f"<b>{schema['label']} · Copy {widget.instance}</b>"))
        duplicate=QPushButton(f"Add copy  ·  {count} / 3")
        duplicate.setObjectName("add-widget-copy")
        duplicate.setEnabled(count<len(INSTANCE_SLOTS))
        duplicate.setToolTip("Add an independent widget with these settings.")
        duplicate.clicked.connect(lambda:self.add_copy(widget.id))
        self.inspector_form.addRow(duplicate)
        if widget.id in ("media","lyrics","controlcenter") or widget.id in SHADOW_MEDIA:
            playback=QCheckBox("Control music in Live preview")
            playback.setObjectName("preview-playback")
            playback.setToolTip("Allow playback and seeking on your real player for this editor session.")
            playback.setChecked(self.preview.playback)
            playback.toggled.connect(self.set_preview_playback)
            self.inspector_form.addRow(playback)
        if self.editing_desktop and widget.id=="clock":
            studio = QPushButton("Open Clock Studio")
            studio.setObjectName("clock-studio")
            studio.setIcon(icon("clock"))
            studio.setToolTip("Choose one of eight circular dials and adjust the hands, markers and petal motion with a live local-time preview.")
            studio.clicked.connect(self.open_clock_studio)
            self.inspector_form.addRow(studio)
        heading = QLabel("Placement")
        heading.setObjectName("section")
        self.inspector_form.addRow(heading)
        property_id = f"desktop:{widget_id}" if self.editing_desktop else widget_id
        if self.editing_desktop and not native:
            style = QComboBox()
            style.setObjectName("desktop-card-style")
            for style_id, spec in DESKTOP_STYLES[widget.id].items():
                style.addItem(spec["label"], style_id)
            style.setCurrentIndex(style.findData(widget.style))
            style.currentIndexChanged.connect(lambda index, k=widget.id, combo=style: self.choose_desktop_style(k, combo.itemData(index)))
            self.inspector_form.addRow("Layout variant", style)
            appearance = QComboBox()
            appearance.setObjectName("desktop-card-appearance")
            appearance.addItem("Global / custom", "global")
            for appearance_id, spec in DESKTOP_APPEARANCES.items():
                appearance.addItem(WIDGET_FACES[widget.id][appearance_id]["name"], appearance_id)
            appearance.setCurrentIndex(appearance.findData(widget.appearance))
            appearance.setToolTip("Each choice is a complete widget composition, not a card skin. It resets surface overrides, not content, explicit fonts, layout or placement.")
            appearance.currentIndexChanged.connect(lambda index, k=widget.id, combo=appearance: self.choose_desktop_appearance(k, combo.itemData(index)))
            self.inspector_form.addRow("Appearance style", appearance)
            if widget.id == "visualizer":
                appearance.setToolTip("Wave-only in every preset. Presets affect line weight/tint, never add a card.")
                wave_note = QLabel("Transparent, click-through wave. Resize here in the editor; preview/applied widgets have no resize controls.")
                wave_note.setWordWrap(True)
                self.inspector_form.addRow(wave_note)
        if self.editing_desktop:
            self.geometry_editors = {}
            for name in ("x", "y", "width", "height"):
                low = DESKTOP_SPECS[widget.id]["min" + name.capitalize()] if name in ("width", "height") else -8192 if self.project.desktopAllowOverflow else 0
                high = widget.max_dimension if name in ("width", "height") else 8192
                if not self.project.desktopAllowOverflow:
                    high = min(high, self.project.desktopWidth if name in ("x", "width") else self.project.desktopHeight)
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
            recover = QPushButton("Bring widget onto monitor")
            recover.setEnabled(not widget.locked)
            recover.clicked.connect(lambda _, k=widget.key: self.recover_desktop_widget(k))
            self.inspector_form.addRow(recover)
        else:
            treatment=QComboBox()
            treatment.setObjectName("bar-item-style")
            treatment.addItems(ITEM_STYLES)
            treatment.setCurrentText(widget.itemStyle)
            treatment.currentTextChanged.connect(lambda value:self.set_item_style(widget_id,value))
            self.inspector_form.addRow("Item style",treatment)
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
        appearance = QLabel("DarkShadow’s Shell" if native else "Appearance")
        appearance.setObjectName("section")
        self.inspector_form.addRow(appearance)
        if widget.id in ("dssMusic", "dssLyrics"):
            lyrics = QComboBox()
            lyrics.setObjectName("darkshadow-lyrics")
            lyrics.addItems(["Shell setting", "LRCLIB", "Off"])
            lyrics.setToolTip("Shared by DarkShadow’s Shell widgets. LRCLIB sends track metadata online. Shell setting defaults to off.")
            lyrics.setCurrentText(self.project.darkShadowLyrics)
            lyrics.currentTextChanged.connect(lambda value: self.set_project("darkShadowLyrics", value))
            self.inspector_form.addRow("Shared lyrics", lyrics)
        specific = native
        for key, spec in properties(widget.id).items():
            if widget.id=="clock" and key.startswith("dial"):
                continue  # These options are specific to the four Clock Studio dials.
            if not self.editing_desktop and key=="useThemeColors":
                continue
            if widget.id=="lyrics" and key=="pulseBand":
                continue
            if widget.id == "visualizer" and key in SCHEMA["common"] and key not in ("color","useThemeColors"):
                continue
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
            editor.setToolTip(spec.get("tooltip", spec.get("label", key)))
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
            if widget.id == "visualizer" and key == "color":
                label = "Wave color"
            if spec["type"] in ("multiline", "stringList") or key == "format":
                self.inspector_form.addRow(QLabel(label))
                if widget.id=="clock" and key=="format":
                    presets = QComboBox()
                    presets.setObjectName("clock-format-presets")
                    presets.addItem("Custom Qt format")
                    for name,pattern in FORMATS.items():
                        presets.addItem(name,pattern)
                    presets.setCurrentIndex(max(0,presets.findData(value)))
                    def choose_format(index,box=presets,field=editor,wid=property_id):
                        if index:
                            field.setText(box.itemData(index))
                            self.set_text_prop("format",field,wid)
                        else:
                            field.setFocus()
                    presets.activated.connect(choose_format)
                    editor.textChanged.connect(lambda text,box=presets:box.setCurrentIndex(max(0,box.findData(text))))
                    self.inspector_form.addRow(presets)
                self.inspector_form.addRow(editor)
            else:
                self.inspector_form.addRow(label, editor)
        note = QLabel("Original Quickshell widget by shadowww-dev. Live preview uses its own styling and motion."
                      if native else schema.get("requires", "Text fields commit on Enter or focus loss.\nWidth 0 uses natural size."))
        note.setWordWrap(True)
        note.setObjectName("muted")
        self.inspector_form.addRow(note)
        if self.editing_desktop and widget.id != "visualizer" and not native:
            self.build_card_appearance(widget)
        if not native:
            reset = QPushButton("Reset widget appearance")
            reset.setToolTip("Reset fonts, colors and icon styling only. Keep content, placement and widget settings.")
            reset.clicked.connect(lambda: self.reset_widget_appearance(property_id))
            self.inspector_form.addRow(reset)
        remove = QPushButton("Disable widget" if widget.enabled else "Enable widget")
        remove.setObjectName("ghost")
        remove.clicked.connect(lambda: self.set_enabled(widget_id, not widget.enabled))
        self.inspector_form.addRow(remove)

    def set_preview_playback(self, enabled):
        self.preview.playback=enabled
        if self.preview_wanted:
            self.restart_preview()

    def set_item_style(self,key,value):
        widget=self.property_widget(key)
        if widget and value in ITEM_STYLES:
            widget.itemStyle=value
            self.changed()

    def open_pulse_studio(self):
        from .pulse_studio import PulseStudio
        dialog=PulseStudio(self.project,self)
        saved = self.project.pulseBar
        if dialog.exec():
            dialog.commit(self.project)
            if self.project.shellMode == "Caelestia":
                self.project.pulseBar = saved
            self.refresh()
            self.changed()
        dialog.deleteLater()

    def open_clock_studio(self):
        from .clock_studio import ClockStudio

        card = self.property_widget("desktop:"+self.selected) if self.selected else None
        if not card or card.id!="clock":
            return
        dialog = ClockStudio(self.project,card,self)
        if dialog.exec():
            card.appearance = dialog.draft.appearance
            card.props = dialog.draft.props.copy()
            card.cornerRadius = dialog.draft.cornerRadius
            card.backgroundColor = dialog.draft.backgroundColor
            self.refresh()
            self.changed()
            self.desktop_canvas.replay_motion()
        dialog.deleteLater()

    def build_card_appearance(self, widget):
        heading = QLabel("This card's surface")
        heading.setObjectName("section")
        self.inspector_form.addRow(heading)
        for key, label in (("backgroundColor", "Background"), ("borderColor", "Border color")):
            editor = self.color_editor(getattr(widget, key),
                                       lambda v, k=key, wid=widget.key: self.set_card_appearance(wid, k, v), allow_empty=True)
            editor.setObjectName("card-" + key)
            self.inspector_form.addRow(label, editor)
        for key, label, high, suffix in (
            ("cornerRadius", "Corners", 80, " px"), ("cardOpacity", "Opacity", 100, "%"),
            ("cardBorderWidth", "Border width", 8, " px"),
        ):
            editor = spin(getattr(widget, key), -1, high)
            editor.setSpecialValueText("Inherit")
            editor.setSuffix(suffix)
            editor.setObjectName("card-" + key)
            editor.valueChanged.connect(lambda v, k=key, wid=widget.key: self.set_card_appearance(wid, k, v))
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
            widget.appearance = "global"
            widget.props["fontSize"] = DESKTOP[widget.id]["fontSize"]
            widget.backgroundColor = widget.borderColor = ""
            widget.cornerRadius = widget.cardOpacity = widget.cardBorderWidth = -1
            self.refresh()
        else:
            widget.itemStyle="Inherit"
            self.select(widget.key)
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
        family=value or self.project.font
        picker.setCurrentFont(QFont(load_typeface() if family=="Sans Serif" else family))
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
        widget = next(w for w in self.project.desktopWidgets if w.key == key)
        values = {n: getattr(widget, n) for n in ("x", "y", "width", "height")}
        values[name] = value
        if widget.id in SHADOW and widget.id != "dssVisualizer":
            width, height = natural_size(widget)
            if name == "width":
                values["height"] = round(value * height / width)
            if name == "height":
                values["width"] = round(value * width / height)
        self.set_desktop_geometry(key, **values)

    def lock_desktop(self, key, value):
        widget = next(w for w in self.project.desktopWidgets if w.key == key)
        widget.locked = value
        for editor in self.geometry_editors.values():
            editor.setEnabled(not value)
        self.changed()

    def reorder_bar(self, key, delta):
        widget = next(w for w in self.project.widgets if w.key == key)
        peers = [w for w in self.project.widgets if w.zone == widget.zone]
        index = peers.index(widget)
        destination = max(0, min(len(peers) - 1, index + delta))
        if destination != index:
            self.move_widget(key, widget.zone, destination + (1 if delta > 0 else 0))

    def set_enabled(self, widget_id, enabled):
        widget=self.property_widget(("desktop:" if self.editing_desktop else "")+widget_id)
        if widget:
            widget.enabled=enabled
            self.refresh()
            self.changed()

    def browse_property(self, key, editor, kind, widget_id):
        if kind == "directory":
            path = QFileDialog.getExistingDirectory(self, "Choose directory", editor.text() or str(Path.home()),options=QFileDialog.DontUseNativeDialog)
        else:
            filters = "Images (*.jpg *.png *.jpeg *.webp *.svg)" if key=="portrait" else "LRC lyrics (*.lrc)"
            path, _ = QFileDialog.getOpenFileName(self, "Choose file", editor.text() or str(Path.home()), filters+";;All files (*)",options=QFileDialog.DontUseNativeDialog)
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
                button.setStyleSheet(f"background: {QColor(text.text() or self.project.colors['foreground']).name()}; padding: 0; border: 1px solid {self._materialRoles['outline']}; border-radius: 14px;")
            except ValueError as error:
                text.setStyleSheet(f"border: 2px solid {self._materialRoles['error']}")
                self.status.setText(str(error))
        text.editingFinished.connect(commit)
        button = QToolButton()
        button.setFixedSize(28, 28)
        button.setToolTip("Pick a color")
        button.setStyleSheet(f"background: {QColor(value or self.project.colors['foreground']).name()}; padding: 0; border: 1px solid {self._materialRoles['outline']}; border-radius: 14px;")
        def pick():
            color = QColorDialog.getColor(QColor(text.text() or self.project.colors["foreground"]), self, "Choose color", QColorDialog.ShowAlphaChannel | QColorDialog.DontUseNativeDialog)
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
            editor.setStyleSheet(f"border: 2px solid {self._materialRoles['error']}")
            self.status.setText(str(error))

    def set_prop(self, key, value, widget_id=None):
        widget = self.property_widget(widget_id)
        if widget is None:
            return
        validate_value(value, properties(widget.id)[key], key)
        if widget.id == "dssClock" and key == "variant" and not widget.locked:
            scale = widget.width / natural_size(widget)[0]
            widget.props[key] = value
            width, height = natural_size(widget)
            self.set_desktop_geometry(widget.key, widget.x, widget.y, width*scale, height*scale)
            self.desktop_library.update_preview()
            return
        widget.props[key] = value
        if widget.id == "dssVisualizer" and key == "edge" and not widget.locked:
            self.set_desktop_geometry(widget.key, *visualizer_edge(self.project, widget))
            return
        if widget.id in SHADOW and key == "variant":
            self.desktop_library.update_preview()
        self.changed()
        if widget.id == "launcher" and key == "mode":
            QTimer.singleShot(0, lambda: self.select(self.selected))

    def property_widget(self, key=None):
        key = key or (f"desktop:{self.selected}" if self.editing_desktop else self.selected)
        if not key:
            return None
        desktop = key.startswith("desktop:")
        if not desktop and self.project.shellMode == "Caelestia":
            return None
        widget_id = key.removeprefix("desktop:")
        return next((w for w in (self.project.desktopWidgets if desktop else self.project.widgets) if w.key == widget_id), None)

    def build_settings(self):
        self.clear_form(self.settings_form)
        self.material_bar=BarPresetBox()
        self.material_bar.setObjectName("general-materialBarPreset")
        from ..bar_design import BAR_COMPOSITIONS, BAR_SHAPES, PRESET_ALIASES
        self.material_bar.match(self.project)
        self.settings_form.addRow("Material 3 Expressive bar",self.material_bar)
        name = QLineEdit(self.project.name)
        name.editingFinished.connect(lambda: self.set_project("name", name.text()))
        self.settings_form.addRow("Config name", name)
        for key, label, values in [
            ("compositor", "Compositor", COMPOSITORS),
            ("position", "Position", ("top", "bottom")),
            ("barStyle", "Bar shape", BAR_STYLES),
            ("barAlignment", "Bar alignment", ("left", "center", "right")),
            ("barAccentEdge", "Accent edge", ("Off", "Top", "Bottom")),
            ("barMaterialSurface","Material bar color",("Tonal","Surface","Primary","Secondary","Tertiary")),
            ("barMaterialShape","Material bar corners",BAR_SHAPES),
            ("barItemTreatment","Material item containers",("None","Tonal","Filled","Connected")),
            ("barEmphasis","Material emphasis",("None","Clock","Launcher","Clock and launcher")),
            ("barComposition","Bar architecture",tuple(BAR_COMPOSITIONS)),
            ("barClockPresentation","Clock presentation",("Inline","Stacked","Orbit")),
        ]:
            editor = QComboBox()
            editor.setObjectName("general-"+key)
            for value in values:
                editor.addItem(PRESET_ALIASES.get(value,value) if key=="barComposition" else value,value)
            editor.setCurrentIndex(editor.findData(getattr(self.project,key)))
            editor.currentIndexChanged.connect(lambda i,k=key,box=editor:self.set_project(k,box.itemData(i)))
            self.settings_form.addRow(label, editor)
        for key, label, low, high in [
            ("height", "Height", 24, 120), ("padding", "Padding", 0, 100),
            ("spacing", "Spacing", 0, 100), ("radius", "Corner radius", 0, 60),
            ("margin", "Edge inset", 0, 80), ("borderWidth", "Border", 0, 4),
            ("widgetPadding", "Group padding", 0, 30),
            ("barWidthPercent", "Bar width (%)", 20, 100),
            ("barVerticalPadding", "Vertical content inset", 0, 30),
            ("barPillRadius", "Pill / hover corners", 0, 60),
            ("barAccentThickness", "Accent line thickness", 1, 6),
            ("barLeftSpacing", "Left zone spacing (-1 = global)", -1, 100),
            ("barCenterSpacing", "Center zone spacing (-1 = global)", -1, 100),
            ("barRightSpacing", "Right zone spacing (-1 = global)", -1, 100),
        ]:
            editor = spin(getattr(self.project, key), low, high)
            editor.setObjectName("general-"+key)
            editor.valueChanged.connect(lambda v, k=key: self.set_project(k, v))
            self.settings_form.addRow(label, editor)
        for key,label in (("barBackgroundColor","Bar background override"),("barBorderColor","Bar border override")):
            editor = self.color_editor(getattr(self.project,key),lambda value,k=key:self.set_project(k,value),allow_empty=True)
            editor.setObjectName("general-"+key)
            self.settings_form.addRow(label,editor)
        for key,label in (("barReserveSpace","Reserve space for the taskbar"),("barHoverHighlights","Highlight taskbar items on hover"),("barMotion","Animate Material bar and popovers"),("barAmbientMotion","Animate bar fills and petals")):
            editor = QCheckBox(label)
            editor.setObjectName("general-"+key)
            editor.setChecked(getattr(self.project,key))
            editor.toggled.connect(lambda value,k=key:self.set_project(k,value))
            self.settings_form.addRow(editor)
        center = QPushButton("Add all-in-one control center to taskbar")
        center.setObjectName("general-addBarControlcenter")
        center.clicked.connect(lambda: self.move_widget("controlcenter","right",999))
        self.settings_form.addRow(center)
        note = QLabel("Generic Wayland: workspace label only.\nNiri: niri CLI polling.\nHyprland: native IPC.")
        note.setWordWrap(True)
        self.settings_form.addRow(note)
        section = QLabel("Material design · all widgets, bar and popovers")
        section.setObjectName("section")
        self.settings_form.addRow(section)
        for key,label,choices in (
            ("desktopDesignLanguage","Design system",("Material 3 Expressive",)),
            ("materialTone","Expressive tone",("Auto","Light","Dark")),
            ("materialScheme","Dynamic color",SCHEMES),
        ):
            editor=QComboBox()
            editor.setObjectName("general-"+key)
            editor.addItems(choices)
            editor.setCurrentText(getattr(self.project,key))
            editor.currentTextChanged.connect(lambda value,k=key:self.set_project(k,value))
            self.settings_form.addRow(label,editor)
        seed=self.color_editor(self.project.materialSeed,lambda value:self.set_project("materialSeed",value))
        seed.setObjectName("general-materialSeed")
        self.settings_form.addRow("Expressive seed color",seed)
        palette=QCheckBox("Build Expressive colors from the selected palette")
        palette.setObjectName("general-materialUsePalette")
        palette.setChecked(self.project.materialUsePalette)
        palette.toggled.connect(lambda value:self.set_project("materialUsePalette",value))
        self.settings_form.addRow(palette)
        ambient=QCheckBox("Animate desktop widget shapes")
        ambient.setObjectName("general-materialAmbientMotion")
        ambient.setChecked(self.project.materialAmbientMotion)
        ambient.setToolTip("Petals rotate, paper panels glide and organic shapes morph. Text and corner sizes stay fixed. Bar motion has its own switch.")
        ambient.toggled.connect(lambda value:self.set_project("materialAmbientMotion",value))
        self.settings_form.addRow(ambient)
        rhythm=QComboBox()
        rhythm.setObjectName("general-materialAmbientPattern")
        rhythm.addItems(MOTION_PATTERNS)
        rhythm.setCurrentText(motion_pattern(self.project.materialAmbientPattern))
        rhythm.currentTextChanged.connect(lambda value:self.set_project("materialAmbientPattern",value))
        rhythm.setToolTip("Change the timing of panel glides and organic shapes. Rotating petals keep their own speed.")
        self.settings_form.addRow("Shape rhythm",rhythm)
        for key,label,low,high in (
            ("materialRoundness","Expressive corner size",16,48),
            ("materialMotion","Expressive spring strength (%)",0,100),
            ("materialAmbientStrength","Shape motion amount (%)",20,100),
            ("materialAmbientDuration","Continuous cycle duration (ms)",2000,16000),
        ):
            editor=spin(getattr(self.project,key),low,high)
            editor.setObjectName("general-"+key)
            editor.valueChanged.connect(lambda value,k=key:self.set_project(k,value))
            self.settings_form.addRow(label,editor)
        overflow = QCheckBox("Allow widgets beyond monitor edges")
        overflow.setObjectName("general-desktopAllowOverflow")
        overflow.setChecked(self.project.desktopAllowOverflow)
        overflow.setToolTip("Allows negative/off-screen coordinates and oversized cards. The editor shows a gutter; runtime clips at monitor edges. Turning off brings cards back onto the monitor.")
        overflow.toggled.connect(self.set_desktop_overflow)
        self.settings_form.addRow(overflow)
        for key, label, low, high in [
            ("desktopRadius", "Card corners", 12, 40), ("desktopOpacity", "Card opacity", 25, 100),
        ]:
            editor = spin(getattr(self.project, key), low, high)
            editor.setSuffix("%" if key == "desktopOpacity" else " px")
            editor.valueChanged.connect(lambda value, k=key: self.set_project(k, value))
            self.settings_form.addRow(label, editor)
        section = QLabel("Motion and interaction")
        section.setObjectName("section")
        self.settings_form.addRow(section)
        for key, label, values in [
            ("motion", "Widget motion", ("Off", "Calm", "Lively")),
            ("desktopDensity", "Card header density", ("Comfortable", "Compact")),
        ]:
            editor = QComboBox()
            editor.setObjectName("general-" + key)
            editor.addItems(values)
            editor.setCurrentText(getattr(self.project, key))
            editor.currentTextChanged.connect(lambda value, k=key: self.set_project(k, value))
            self.settings_form.addRow(label, editor)
        for key, label, low, high in [
            ("motionDuration", "Animation duration (ms)", 80, 1000),
            ("desktopPadding", "Card padding (px)", 12, 40),
            ("resizeHandleSize", "Editor resize hit area (px)", 6, 20),
            ("desktopGridSize", "Editor snap grid (px)", 1, 128),
        ]:
            editor = spin(getattr(self.project, key), low, high)
            editor.setObjectName("general-" + key)
            editor.valueChanged.connect(lambda value, k=key: self.set_project(k, value))
            self.settings_form.addRow(label, editor)
        hover = QCheckBox("Highlight a card under the pointer")
        hover.setChecked(self.project.desktopHoverAccent)
        hover.toggled.connect(lambda value: self.set_project("desktopHoverAccent", value))
        self.settings_form.addRow(hover)

    def choose_material_bar(self,preset):
        if self.bar_edit_blocked():
            return
        apply_material_bar(self.project,preset)
        self.refresh()
        self.changed()

    def build_theme(self):
        self.clear_form(self.theme_form)
        if not hasattr(self, "theme_buttons"):
            self.theme_buttons = {}
            for theme_id, theme in THEMES.items():
                button = ThemeButton(theme, parent=self.theme_gallery)
                button.clicked.connect(lambda _, key=theme_id: self.choose_theme(key))
                self.theme_buttons[theme_id] = button
        matching = theme_matches(self.project, self.project.theme)
        for theme_id, button in self.theme_buttons.items():
            button.selected = self.project.theme == theme_id and matching
            button.setChecked(button.selected)
            button.update()
        self.filter_themes()
        theme = THEMES.get(self.project.theme, {}) if theme_matches(self.project, self.project.theme) else {}
        current = QPushButton(theme.get("label", "Custom palette") + "  ·  " + self.project.barStyle.capitalize())
        current.setIcon(icon("launcher", "#9cdbc0"))
        current.clicked.connect(lambda: self.workspace.setCurrentIndex(2))
        self.current_theme_button = current
        self.theme_form.addRow(current)
        inspiration = next((entry for entry in WALLPAPERS.values() if self.project.theme in entry["themes"]), None)
        if inspiration:
            button = QPushButton("Open wallpaper on Wallhaven…")
            button.setToolTip("Opens your browser. Does not download or change your wallpaper.")
            button.clicked.connect(lambda _, url=inspiration["page"]: QDesktopServices.openUrl(QUrl(url)))
            self.theme_form.addRow(button)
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
        sample_font = QFont(load_typeface() if self.project.font=="Sans Serif" else self.project.font)
        sample_font.setPixelSize(self.project.fontSize)
        self.typography_sample.setFont(sample_font)
        self.theme_form.addRow(self.typography_sample)
        use_global = QPushButton("Use global size for all bar widgets")
        use_global.setObjectName("general-globalBarFontSize")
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
        if key in BAR_KEYS and self.bar_edit_blocked():
            return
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
        if key=="materialSeed":
            self.project.materialUsePalette=False
        self.changed()

    def use_global_bar_size(self):
        if self.bar_edit_blocked():
            return
        for widget in self.project.widgets:
            widget.props["fontSize"] = 0
        self.select(self.selected)
        self.changed()

    def choose_theme(self, theme_id):
        saved = {k: getattr(self.project, k) for k in BAR_KEYS} if self.project.shellMode == "Caelestia" else {}
        use_theme(self.project, theme_id)
        for key, value in saved.items():
            setattr(self.project, key, value)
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
            editor.setStyleSheet(f"border: 2px solid {self._materialRoles['error']}")
            self.status.setText(str(error))

    def reset_theme(self):
        self.choose_theme("midnight")

    def load_palette(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import palette", "", "JSON (*.json)",options=QFileDialog.DontUseNativeDialog)
        if path:
            try:
                self.project.colors = import_palette(Path(path))
                self.project.theme = "custom"
                self.build_theme()
                self.changed()
            except (OSError, ValueError, TypeError, AttributeError) as error:
                self.error(error)

    def changed(self, schedule_preview=True, record_history=True):
        self.sync_settings_editor_changes()
        self.refresh_material_style()
        self.quick_bar.match(self.project)
        self.material_bar.match(self.project)
        self.desktop_canvas.animate()
        self.canvas.update()
        self.desktop_canvas.update()
        self.desktop_library.update_preview()
        self.update_summary()
        self.update_desktop_notice()
        sample_font = QFont(load_typeface() if self.project.font=="Sans Serif" else self.project.font)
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
        current = self.settings_draft or self.project
        if current.shellMode != "Caelestia" and any(w.id == "tray" and w.enabled for w in current.widgets):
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
            self._preview_error = ""
            if self.preview.process is None:
                self._preview_frame_stamp = None
                self.canvas.live_frame = None
                self.desktop_canvas.live_frame = None
            self.preview.start(self.settings_draft or self.project)
            self.stop_button.setEnabled(True)
            self.stop_button.show()
            self.preview_button.setEnabled(False)
            mode = (self.settings_draft or self.project).shellMode
            self.status.setText("Live Caelestia scene in the editor · isolated Hyprland · your installed shell is untouched."
                                if mode == "Caelestia" else
                                "Live preview · real music controls enabled." if self.preview.playback else
                                 "Live preview · music is read-only. Enable playback in the widget’s Properties.")
            self.settings_window.respond()
        except (OSError, RuntimeError, ValueError) as error:
            self.stop_preview()
            self._preview_error = str(error)
            self.error(error)

    def stop_preview(self):
        self.debounce.stop()
        self.preview_wanted = False
        self.preview.stop()
        self.scene_frames.close()
        self.stop_button.setEnabled(False)
        self.stop_button.hide()
        self.preview_button.setEnabled(True)
        self._preview_error = ""
        self.canvas.live_frame = None
        self.canvas.update()
        self.desktop_canvas.live_frame = None
        self.desktop_canvas.update()

    def check_preview(self):
        process = self.preview.process
        if process and process.poll() is not None:
            output = self.preview.log()
            code = process.returncode
            self.stop_preview()
            self._preview_error = "Preview stopped. "+(output[-1800:] if output else f"Exit code {code}.")
            self.settings_window.respond()
            self.logs.setPlainText(output or f"Quickshell exited with code {code}.")
            self.diagnostics.setChecked(True)
            self.status.setText("Preview stopped. See diagnostics below.")
        elif process and self.preview.directory:
            native = self.scene_frames.read(self.preview.directory/"preview-frame.shm")
            if native is not None:
                self.canvas.live_frame = self.desktop_canvas.live_frame = native
                self.canvas.update()
                self.desktop_canvas.update()
            frame = self.preview.directory/"preview-frame.ppm"
            if not frame.is_file():
                frame = self.preview.directory/"preview-frame.png"
            if frame.is_file():
                stamp = frame.stat().st_mtime_ns
                if stamp != getattr(self, "_preview_frame_stamp", None):
                    from PySide6.QtGui import QImage
                    image = QImage(str(frame))
                    if not image.isNull():
                        self.canvas.live_frame = image
                        self.desktop_canvas.live_frame = image
                        self._preview_frame_stamp = stamp
                        self.canvas.update()
                        self.desktop_canvas.update()
            request = self.preview.directory / "open-settings.json"
            if request.is_file():
                request.unlink(missing_ok=True)
                self.open_settings()

    def apply_project(self):
        self.commit_pending_edits()
        try:
            target, backup = apply(self.project)
            self.applied_snapshot = self.project.to_json()
            self.changed(schedule_preview=False)
            command = ("sh "+shlex.quote(str(target/"qsgen-start.sh")) if self.project.shellMode == "Caelestia"
                       else f"quickshell -c {self.project.name}")
            self.advanced.setText(
                f"Written to {target}. "
                + (f"Backup: {backup}. " if backup else "")
                + f"Requires this config in your compositor's autostart. Advanced: after stopping your current shell manually, run `{command}`. QSGen never executes this command."
            )
            self.advanced.show()
        except (OSError, ValueError) as error:
            self.error(error)

    def export_project(self):
        self.commit_pending_edits()
        path, _ = QFileDialog.getSaveFileName(self, "Export config folder (choose a folder name)", str(Path.home() / self.project.name), options=QFileDialog.DontConfirmOverwrite | QFileDialog.DontUseNativeDialog)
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
            options=QFileDialog.DontUseNativeDialog,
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
        path, _ = QFileDialog.getOpenFileName(self, "Open QSGen project", "", "JSON (*.json)",options=QFileDialog.DontUseNativeDialog)
        if path:
            self.load_project(Path(path))

    def load_project(self, path, *, detached=False):
        try:
            project = Project.from_json(path.read_text())
            self.settings_window.stop()
            self.stop_preview()
            self.project = project
            self.project_path = None if detached else path
            self.saved_snapshot = project.to_json()
            self.history.reset(self.saved_snapshot)
            self.selected = None
            self.refresh()
            self.changed()
            return True
        except (OSError, ValueError, TypeError, KeyError) as error:
            self.error(error)
            return False

    def error(self, error):
        self.status.setText(str(error))
        self.logs.setPlainText(str(error))
        self.diagnostics.setChecked(True)

    def update_document_title(self):
        dirty = self.project.to_json() != self.saved_snapshot
        label = self.project_path.name if self.project_path else self.project.name
        self.setWindowTitle(f"{'* ' if dirty else ''}{label} — QSGen {__version__}")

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
        self.settings_window.stop()
        self.stop_preview()
        self.monitor.stop()
        QThreadPool.globalInstance().waitForDone(31000)
        event.accept()
