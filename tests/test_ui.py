import pytest
from PySide6.QtWidgets import QApplication

from qsgen.model import WIDGETS, ZONES
from qsgen.themes import THEMES, use_layout
from qsgen.ui.window import MainWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(app):
    window = MainWindow()
    yield window
    window.saved_snapshot = window.project.to_json()
    window.close()
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)


def test_editor_all_widgets_and_reorder(window):
    for widget_id, schema in WIDGETS.items():
        window.move_widget(widget_id, schema["zone"], 999)
        window.select(widget_id)
        assert window.inspector_form.rowCount() >= 7
    window.move_widget("clock", "left", 0)
    assert [w.id for w in window.project.widgets if w.zone == "left"][0] == "clock"
    window.move_widget("clock", "left", 2)
    assert [w.id for w in window.project.widgets if w.zone == "left"][1] == "clock"
    for zone in ZONES:
        window.move_widget("clock", zone, 0)
        assert next(w for w in window.project.widgets if w.id == "clock").zone == zone


def test_apply_reapply_state_never_previews(window, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr(window.preview, "start", lambda _: pytest.fail("Apply started preview"))
    assert window.apply_button.text() == "Apply"
    window.apply_project()
    assert window.status.text() == "Applied. Changes will appear after reboot."
    assert window.apply_button.text() == "Applied"
    assert not window.apply_button.isEnabled()
    window.set_project("height", 45)
    assert window.apply_button.text() == "Re-apply"
    window.apply_project()
    assert window.apply_button.text() == "Applied"
    assert len(list((tmp_path / "quickshell").glob("qsgen.backup-*"))) == 1


def test_apply_does_not_restart_active_preview(window, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    window.preview_wanted = True
    window.apply_project()
    assert not window.debounce.isActive()


def test_invalid_editor_value_does_not_change_project(window):
    window.set_project("name", "../../bad")
    assert window.project.name == "qsgen"


def test_toggle_both_directions(window):
    item = window.palette.item(0)
    from PySide6.QtCore import Qt
    item.setCheckState(Qt.Unchecked)
    assert not next(w for w in window.project.widgets if w.id == "clock").enabled
    item.setCheckState(Qt.Checked)
    assert next(w for w in window.project.widgets if w.id == "clock").enabled


def test_search_category_and_filter_survive_refresh(window):
    window.search.setText("lyrics")
    visible = [window.palette.item(i).data(256) for i in range(window.palette.count()) if not window.palette.item(i).isHidden()]
    assert visible == ["lyrics"]
    window.move_widget("lyrics", "center", 0)
    assert window.search.text() == "lyrics"
    assert sum(not window.palette.item(i).isHidden() for i in range(window.palette.count())) == 1
    window.search.clear()
    window.category.setCurrentText("Productivity")
    visible = [window.palette.item(i).data(256) for i in range(window.palette.count()) if not window.palette.item(i).isHidden()]
    assert set(visible) == {"notes", "todos", "calendar", "focus"}


def test_themes_style_real_model_without_replacing_widgets(window):
    original = [w.id for w in window.project.widgets]
    for theme_id, theme in THEMES.items():
        window.choose_theme(theme_id)
        assert window.project.barStyle == theme["barStyle"]
        assert window.project.colors == theme["colors"]
        assert [w.id for w in window.project.widgets] == original
        assert window.theme_buttons[theme_id].selected
    window.set_project("radius", 7)
    assert window.project.theme == "custom"


def test_starter_layout_preserves_widget_properties(window):
    window.select("clock")
    window.set_prop("format", "HH:mm:ss")
    use_layout(window.project, "Deep work")
    assert next(w for w in window.project.widgets if w.id == "clock").props["format"] == "HH:mm:ss"
    assert {"notes", "todos", "focus"} <= {w.id for w in window.project.widgets if w.enabled}


@pytest.mark.parametrize("size", [(1080, 720), (1440, 900), (1920, 1080)])
def test_window_fits_and_default_canvas_does_not_clip(window, app, size):
    window.resize(*size)
    window.show()
    app.processEvents()
    assert (window.width(), window.height()) == size
    assert not window.canvas.grab().isNull()
    assert not window.canvas.overflow
    assert len(window.canvas.regions) == sum(w.enabled for w in window.project.widgets)
    assert all(rect.width() > 0 and rect.height() > 0 for rect, _ in window.canvas.regions)
    window.workspace.setCurrentIndex(2)
    app.processEvents()
    area = window.workspace.widget(2)
    assert window.theme_gallery.width() <= area.viewport().width()


def test_vector_toggle_handles_mouse_and_keyboard(window, app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    window.show()
    app.processEvents()
    item = window.palette.item(0)
    rect = window.palette.visualItemRect(item)
    QTest.mouseClick(window.palette.viewport(), Qt.LeftButton, pos=QPoint(rect.right() - 13, rect.center().y()))
    assert not next(w for w in window.project.widgets if w.id == "clock").enabled
    window.palette.setCurrentItem(item)
    window.palette.setFocus()
    QTest.keyClick(window.palette, Qt.Key_Space)
    assert next(w for w in window.project.widgets if w.id == "clock").enabled


def test_gallery_mouse_click_and_format_editor(window, app):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLineEdit
    window.show()
    window.workspace.setCurrentIndex(2)
    app.processEvents()
    QTest.mouseClick(window.theme_buttons["paper"], Qt.LeftButton)
    assert window.project.theme == "paper"
    assert window.theme_buttons["paper"].isChecked()
    window.select("clock")
    field = window.inspector.findChild(QLineEdit, "prop-clock-format")
    field.setFocus()
    field.selectAll()
    QTest.keyClicks(field, "HH:mm:ss")
    QTest.keyClick(field, Qt.Key_Return)
    assert next(w for w in window.project.widgets if w.id == "clock").props["format"] == "HH:mm:ss"


def test_old_palette_is_preserved_without_mislabeling_it_as_new_theme(window):
    window.project.colors["background"] = "#1e1e2e"
    window.refresh()
    assert window.project.colors["background"] == "#1e1e2e"
    assert not any(button.selected for button in window.theme_buttons.values())
    assert window.current_theme_button.text().startswith("Custom palette")


def test_theme_filters_compose_and_survive_refresh(window):
    def visible():
        return {key for key, button in window.theme_buttons.items() if not button.isHidden()}
    assert len(visible()) == len(THEMES)
    window.theme_search.setText("LATTE")
    assert visible() == {"latte"}
    window.choose_theme("latte")
    assert visible() == {"latte"}
    window.theme_search.clear()
    window.theme_tone.setCurrentText("Light")
    assert {"latte", "sakura", "paper", "nord"} <= visible()
    window.theme_shape.setCurrentText("islands")
    from PySide6.QtGui import QColor
    assert visible() == {key for key, theme in THEMES.items()
                         if QColor(theme["colors"]["background"]).lightnessF() > .6 and theme["barStyle"] == "islands"}
    window.theme_search.setText("not a real theme")
    assert not visible()
    assert "No matching" in window.theme_result.text()
    assert window.theme_grid.count() == 0


def test_unchanged_fields_do_not_dirty_preset_or_history(window):
    original = window.project.to_json()
    window.set_project("font", window.project.font)
    window.set_theme_color("accent", window.project.colors["accent"])
    assert window.project.to_json() == original
    assert not window.history.can_undo


def test_expanded_gallery_last_theme_is_reachable_searchable_and_undoable(window, app):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    window.resize(1080, 720)
    window.workspace.setCurrentIndex(2)
    app.processEvents()
    area = window.workspace.widget(2)
    button = window.theme_buttons["chalk"]
    area.ensureWidgetVisible(button)
    app.processEvents()
    center = button.mapTo(area.viewport(), QPoint(button.width()//2, button.height()//2))
    assert area.viewport().rect().contains(center)
    window.theme_search.setText("CHALK")
    app.processEvents()
    assert window.theme_result.text() == f"1 of {len(THEMES)} themes"
    QTest.mouseClick(button, Qt.LeftButton)
    assert window.project.theme == "chalk"
    window.undo_project()
    assert window.project.theme == "midnight"
    assert window.theme_search.text() == "CHALK"
    window.redo_project()
    assert window.project.theme == "chalk"


def test_refresh_reuses_gallery_buttons_and_defers_deleting_active_editors(window, app):
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QLineEdit
    from shiboken6 import isValid
    window.select("clock")
    field = window.inspector.findChild(QLineEdit, "prop-clock-format")
    buttons = dict(window.theme_buttons)
    window.refresh()
    assert isValid(field) and field.isHidden() and field.signalsBlocked()
    assert window.inspector.findChild(QLineEdit, "prop-clock-format") is not field
    assert all(window.theme_buttons[key] is button for key, button in buttons.items())
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not isValid(field)
    for theme_id in ("synthwave", "sandstone", "chalk"):
        window.choose_theme(theme_id)
        assert all(window.theme_buttons[key] is button for key, button in buttons.items())
        app.processEvents()


def test_project_undo_redo_restores_model_canvas_and_applied_state(window, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    window.apply_project()
    before = window.project.to_json()
    window.choose_theme("sakura")
    after = window.project.to_json()
    assert window.undo_action.isEnabled()
    assert window.windowTitle().startswith("* ")
    window.undo_project()
    assert window.project.to_json() == before
    assert window.canvas.project is window.project
    assert window.desktop_canvas.project is window.project
    assert window.apply_button.text() == "Applied"
    assert not window.windowTitle().startswith("* ")
    window.redo_project()
    assert window.project.to_json() == after
    window.undo_project()
    window.set_project("height", 45)
    assert not window.redo_action.isEnabled()


def test_undo_desktop_add_and_geometry(window):
    window.workspace.setCurrentIndex(1)
    window.place_desktop("notes", 64, 96)
    window.set_desktop_geometry("notes", 128, 160, 400, 400)
    window.undo_project()
    card = window.project.desktopWidgets[0]
    assert (card.x, card.y) == (64, 96)
    window.undo_project()
    assert window.project.desktopWidgets == []
    window.redo_project()
    assert window.project.desktopWidgets[0].id == "notes"


def test_zone_toggle_does_not_toggle_desktop_card(window):
    from PySide6.QtCore import Qt
    window.workspace.setCurrentIndex(1)
    window.place_desktop("clock")
    listing = window.zone_lists["center"]
    item = next(listing.item(i) for i in range(listing.count()) if listing.item(i).data(Qt.UserRole) == "clock")
    item.setCheckState(Qt.Unchecked)
    assert not next(w for w in window.project.widgets if w.id == "clock").enabled
    assert window.project.desktopWidgets[0].enabled


def test_save_reuses_path_and_save_as_changes_it(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    from qsgen.model import Project
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(first), ""))
    assert window.save_project()
    window.set_project("height", 48)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: pytest.fail("Save opened a dialog"))
    assert window.save_project()
    assert Project.from_json(first.read_text()).height == 48
    assert not window.windowTitle().startswith("* ")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(second), ""))
    assert window.save_project_as()
    assert window.project_path == second


@pytest.mark.parametrize("answer,save_result,expected", [
    ("Save", True, True), ("Save", False, False),
    ("Discard", False, True), ("Cancel", False, False),
])
def test_unsaved_prompt_honors_save_cancel_and_discard(window, monkeypatch, answer, save_result, expected):
    from PySide6.QtWidgets import QMessageBox
    window.set_project("height", 48)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: getattr(QMessageBox, answer))
    monkeypatch.setattr(window, "save_project", lambda: save_result)
    assert window.can_discard() is expected


def test_open_project_clears_undo_history(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    from qsgen.model import Project
    path = tmp_path / "other.json"
    path.write_text(Project(name="another").to_json())
    window.set_project("height", 48)
    monkeypatch.setattr(window, "can_discard", lambda: True)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    window.open_project()
    assert window.project.name == "another"
    assert not window.undo_action.isEnabled()
    assert not window.redo_action.isEnabled()


def test_undo_does_not_recommit_stale_focused_editor(window, app):
    from PySide6.QtWidgets import QLineEdit
    window.show()
    window.select("clock")
    window.set_prop("format", "HH:mm:ss")
    field = window.inspector.findChild(QLineEdit, "prop-clock-format")
    field.setFocus()
    field.setText("stale")
    app.processEvents()
    window.undo_project()
    app.processEvents()
    assert next(w for w in window.project.widgets if w.id == "clock").props["format"] != "stale"
    assert not window.history.can_undo


def test_ctrl_s_commits_focused_text_before_saving(window, app, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLineEdit

    from qsgen.model import Project
    window.show()
    app.processEvents()
    window.project_path = tmp_path / "keyboard-save.json"
    window.select("clock")
    field = window.inspector.findChild(QLineEdit, "prop-clock-format")
    field.setFocus()
    field.selectAll()
    QTest.keyClicks(field, "HH:mm:ss")
    app.processEvents()
    assert app.focusWidget() is field
    QTest.keyClick(field, Qt.Key_S, Qt.ControlModifier)
    app.processEvents()
    restored = Project.from_json(window.project_path.read_text())
    assert next(w for w in restored.widgets if w.id == "clock").props["format"] == "HH:mm:ss"


def test_keyboard_undo_redo_outside_text_editor(window, app):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    window.show()
    window.choose_theme("mocha")
    window.canvas.setFocus()
    app.processEvents()
    QTest.keyClick(window.canvas, Qt.Key_Z, Qt.ControlModifier)
    assert window.project.theme == "midnight"
    QTest.keyClick(window.canvas, Qt.Key_Z, Qt.ControlModifier | Qt.ShiftModifier)
    assert window.project.theme == "mocha"


def test_font_picker_and_text_size_controls_update_export(window, app):
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QCheckBox, QFontComboBox, QSpinBox, QWidget
    window.select("clock")
    pane = window.inspector.findChild(QWidget, "prop-clock-fontFamily")
    # A per-widget font picker starts inherited and can be overridden.
    inherit = pane.findChild(QCheckBox)
    picker = pane.findChild(QFontComboBox)
    assert inherit.isChecked() and not picker.isEnabled()
    inherit.setChecked(False)
    picker.setCurrentFont(QFont("Monospace"))
    size = window.inspector.findChild(QSpinBox, "prop-clock-fontSize")
    size.setValue(28)
    window.inspector.findChild(QCheckBox, "prop-clock-italic").setChecked(True)
    clock = next(w for w in window.project.widgets if w.id == "clock")
    assert clock.props["fontFamily"] == picker.currentFont().family()
    assert clock.props["fontSize"] == 28 and clock.props["italic"]
    inherit.setChecked(True)
    assert clock.props["fontFamily"] == ""
    global_size = window.findChild(QSpinBox, "global-font-size")
    global_size.setValue(20)
    window.use_global_bar_size()
    assert all(w.props["fontSize"] == 0 for w in window.project.widgets)
    from qsgen.generator import generate
    output = generate(window.project)
    assert "fontSize: 20" in output["Theme.qml"]
    assert "fontSize: Theme.fontSize" in output["Bar.qml"]


def test_card_appearance_is_independent_undoable_and_reset_keeps_content(window):
    window.workspace.setCurrentIndex(1)
    window.place_desktop("notes", 64, 96)
    card = window.project.desktopWidgets[0]
    window.set_prop("initialText", "Keep this note", "desktop:notes")
    window.set_prop("fontFamily", "Monospace", "desktop:notes")
    window.set_card_appearance("notes", "backgroundColor", "#283044")
    window.set_card_appearance("notes", "cornerRadius", 0)
    window.set_card_appearance("notes", "cardOpacity", 65)
    assert window.project.desktopRadius == 24
    window.undo_project()
    assert window.project.desktopWidgets[0].cardOpacity == -1
    window.redo_project()
    assert window.project.desktopWidgets[0].cardOpacity == 65
    window.reset_widget_appearance("desktop:notes")
    card = window.project.desktopWidgets[0]
    assert (card.x, card.y) == (64, 96)
    assert card.props["initialText"] == "Keep this note"
    assert card.props["fontFamily"] == "" and card.backgroundColor == ""
    assert card.cornerRadius == card.cardOpacity == -1


def test_long_desktop_inspector_scrolls_instead_of_crushing_controls(window, app):
    from PySide6.QtWidgets import QScrollArea, QSpinBox
    window.show()
    window.workspace.setCurrentIndex(1)
    window.place_desktop("todos")
    app.processEvents()
    area = window.tabs.widget(0)
    assert isinstance(area, QScrollArea)
    assert area.verticalScrollBar().maximum() > 0
    for editor in window.inspector.findChildren(QSpinBox):
        assert editor.height() >= 24
    assert not window.undo_action.icon().isNull()


def test_closed_editors_release_native_widget_trees(app):
    from PySide6.QtCore import QCoreApplication, QEvent
    from shiboken6 import isValid

    for appearance in ("square", "glass", "pill"):
        editor = MainWindow()
        editor.show()
        editor.workspace.setCurrentIndex(1)
        editor.choose_desktop_appearance("clock", appearance)
        app.processEvents()
        editor.saved_snapshot = editor.project.to_json()
        editor.close()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        assert not isValid(editor)
