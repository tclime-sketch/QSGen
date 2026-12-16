"""Material 3 Expressive component roles for the entire Widgets editor."""
from importlib.resources import files


def stylesheet(r):
    down=str(files("qsgen").joinpath("assets/chevron.svg"))
    up=str(files("qsgen").joinpath("assets/up.svg"))
    check=str(files("qsgen").joinpath("assets/check-dark.svg" if r["dark"] else "assets/check.svg"))
    return f"""
QMainWindow, QDialog {{ background:{r['surface']}; color:{r['onSurface']}; }}
QWidget {{ color:{r['onSurface']}; font-family:"Roboto Flex","Sans Serif"; font-size:13px; }}
QWidget#panel, QWidget#inspector {{ background:{r['surfaceContainerLow']}; border-radius:24px; }}
QWidget#navigation-rail {{ background:{r['surfaceContainerLow']}; border-radius:24px; }}
QWidget#header {{ background:{r['surfaceContainerLow']}; border:0; border-radius:24px; }}
QLabel {{ background:transparent; }}
QLabel#title {{ font-size:27px; font-weight:650; }}
QLabel#workspace-title {{ font-size:28px; font-weight:600; padding-top:2px; }}
QLabel#muted, QLabel#chip {{ color:{r['onSurfaceVariant']}; font-size:12px; }}
QLabel#section, QLabel#eyebrow {{ color:{r['primary']}; font-size:13px; font-weight:650; padding-top:12px; padding-bottom:4px; }}
QLineEdit, QSpinBox, QComboBox, QPlainTextEdit, QTextEdit {{
 background:{r['surfaceContainer']}; color:{r['onSurface']}; border:2px solid transparent;
 border-radius:12px; padding:9px 12px; selection-background-color:{r['primaryContainer']};
 selection-color:{r['onPrimaryContainer']}; min-height:20px;
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color:{r['primary']}; }}
QComboBox {{ padding-right:28px; }}
QComboBox::drop-down {{ border:0; width:28px; }}
QComboBox::down-arrow {{ image:url("{down}"); width:12px; height:12px; }}
QSpinBox {{ padding-right:25px; }}
QSpinBox::up-button, QSpinBox::down-button {{ width:24px; border:0; background:transparent; }}
QSpinBox::up-arrow {{ image:url("{up}"); width:10px; height:10px; }}
QSpinBox::down-arrow {{ image:url("{down}"); width:10px; height:10px; }}
QComboBox QAbstractItemView {{ background:{r['surfaceContainerHigh']}; color:{r['onSurface']};
 selection-background-color:{r['secondaryContainer']}; selection-color:{r['onSecondaryContainer']}; padding:8px; border:0; outline:0; }}
QPushButton, QToolButton {{
 background:{r['secondaryContainer']}; color:{r['onSecondaryContainer']}; border:0;
 border-radius:20px; padding:10px 16px; min-height:20px; font-weight:550;
}}
QPushButton:hover, QToolButton:hover {{ background:{r['primaryContainer']}; }}
QPushButton:pressed, QToolButton:pressed {{ border-radius:12px; }}
QPushButton:disabled, QToolButton:disabled {{ color:{r['onSurfaceVariant']}; background:{r['surfaceContainerHighest']}; }}
QPushButton#primary, QPushButton#preview {{ background:{r['primary']}; color:{r['onPrimary']}; padding:11px 22px; font-weight:650; }}
QPushButton#ghost, QToolButton#ghost {{ background:transparent; color:{r['primary']}; }}
QPushButton#segment:checked {{ background:{r['secondaryContainer']}; color:{r['onSecondaryContainer']}; }}
QPushButton#pulse-preset:checked {{ background:{r['primary']}; color:{r['onPrimary']}; }}
QSlider:horizontal {{ min-height:28px; }}
QSlider::groove:horizontal {{ height:10px; border-radius:5px; background:{r['surfaceContainerHighest']}; }}
QSlider::sub-page:horizontal {{ background:{r['primary']}; border-radius:5px; }}
QSlider::handle:horizontal {{ background:{r['primary']}; border:2px solid {r['surface']}; margin:-8px 0; width:6px; border-radius:5px; }}
QSlider::handle:horizontal:focus {{ background:{r['tertiary']}; }}
QPushButton#navigation {{ padding:0; min-height:78px; max-height:78px; }}
QListWidget, QTreeWidget {{ background:transparent; border:0; outline:0; }}
QListWidget#style-thumbnails::item {{ border:2px solid transparent; border-radius:16px; padding:4px; }}
QListWidget#style-thumbnails::item:hover {{ background:{r['surfaceContainerHigh']}; }}
QListWidget#style-thumbnails::item:selected {{ border-color:{r['primary']}; background:{r['primaryContainer']}; color:{r['onPrimaryContainer']}; }}
QTreeWidget::item {{ min-height:29px; padding:5px 8px; border-radius:14px; }}
QTreeWidget::item:selected {{ background:{r['secondaryContainer']}; color:{r['onSecondaryContainer']}; }}
QTreeWidget::item:hover {{ background:{r['surfaceContainerHigh']}; }}
QTabWidget::pane {{ border:0; background:{r['surface']}; border-radius:24px; }}
QTabBar {{ background:{r['surfaceContainerLow']}; border-radius:18px; }}
QTabBar::tab {{ background:transparent; color:{r['onSurfaceVariant']}; padding:12px 14px; margin:4px 2px; border-radius:14px; font-weight:550; }}
QTabBar::tab:selected {{ background:{r['secondaryContainer']}; color:{r['onSecondaryContainer']}; font-weight:650; }}
QTabBar::tab:hover {{ background:{r['surfaceContainerHigh']}; }}
QScrollArea {{ background:transparent; border:0; }}
QScrollArea > QWidget > QWidget {{ background:transparent; }}
QScrollBar:vertical {{ width:8px; background:transparent; margin:3px; }}
QScrollBar::handle:vertical {{ background:{r['outline']}; border-radius:3px; min-height:36px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
QScrollBar:horizontal {{ height:8px; background:transparent; margin:3px; }}
QScrollBar::handle:horizontal {{ background:{r['outline']}; border-radius:3px; min-width:36px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width:0; }}
QSplitter::handle {{ background:{r['surface']}; width:12px; }}
QMenu {{ background:{r['surfaceContainerHigh']}; color:{r['onSurface']}; border:0; border-radius:20px; padding:10px; }}
QMenu::item {{ padding:11px 28px 11px 14px; border-radius:14px; }}
QMenu::item:selected {{ background:{r['secondaryContainer']}; color:{r['onSecondaryContainer']}; }}
QToolTip {{ background:{r['inverseSurface']}; color:{r['inverseOnSurface']}; border:0; padding:9px; border-radius:10px; }}
QCheckBox {{ spacing:10px; padding:4px 0; }}
QCheckBox::indicator {{ width:19px; height:19px; border:2px solid {r['outline']}; border-radius:6px; background:transparent; }}
QCheckBox::indicator:checked {{ background:{r['primary']}; border-color:{r['primary']}; image:url("{check}"); }}
QCheckBox::indicator:focus {{ border:2px solid {r['primary']}; }}
QWidget#segments {{ background:{r['surfaceContainerHigh']}; border-radius:22px; }}
QListWidget#zone {{ background:{r['surfaceContainerLow']}; border:0; border-radius:24px; padding:8px; }}
"""
