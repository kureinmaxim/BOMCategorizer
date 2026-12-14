"""Run Qt help tests without opening desktop windows."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QListWidget, QMainWindow, QPushButton, QTextBrowser

from bom_categorizer.gui import help_dialogs
from bom_categorizer.gui.main_window import BOMCategorizerMainWindow


@pytest.fixture(scope="module")
def qt_app():
    return QApplication.instance() or QApplication([])


class HelpWindow(help_dialogs.HelpDialogsMixin, QMainWindow):
    cfg = {"app_info": {"version": "5.7.5", "edition": "Modern Edition"}}
    current_theme = "light"
    scale_factor = 1.0


def test_main_window_uses_the_same_help_implementation():
    for name in ("show_context_help", "show_knowledge_base", "show_dragdrop_help", "show_about", "show_system_info"):
        assert getattr(BOMCategorizerMainWindow, name) is getattr(help_dialogs.HelpDialogsMixin, name)


def test_context_help_identifies_actual_bom_and_tru_widgets(qt_app):
    window = HelpWindow()
    window.files_list = QListWidget(window)
    window.tru_rkm_files_list = QListWidget(window)
    add_bom = QPushButton("➕ Добавить BOM файлы", window)
    assert "Входные BOM" in window._get_context_help(window.files_list.viewport())
    assert "ТРУ и РКМ" in window._get_context_help(window.tru_rkm_files_list.viewport())
    assert "Ctrl+O" in window._get_context_help(add_bom)
    assert not window._get_context_help(QPushButton("Без подсказки", window))


def test_search_matches_text_and_keywords_without_interpreting_markup():
    assert "ТРУ и РКМ" in help_dialogs.knowledge_html("  ТРУ xLsX ")
    assert "Классификация и база данных" in help_dialogs.knowledge_html("импорт бд")
    assert "Ничего не найдено" in help_dialogs.knowledge_html("<script>test</script>")
    assert "<script>" not in help_dialogs.knowledge_html("<script>test</script>")
    assert "&lt;demo&gt;" in help_dialogs.about_html({"edition": "<demo>"})


@pytest.mark.parametrize("method, expected", [
    ("show_about", "5.7.5"),
    ("show_knowledge_base", "Обработка BOM"),
    ("show_dragdrop_help", "Как добавить файлы перетаскиванием"),
    ("show_system_info", "Тема: light"),
])
def test_help_dialogs_render(qt_app, monkeypatch, method, expected):
    seen = []

    def capture(dialog):
        text = dialog.findChild(QTextBrowser)
        seen.append(text.toPlainText())
        if method == "show_knowledge_base":
            dialog.findChild(QLineEdit).setText("масштаб")
            assert "Режимы и масштаб" in text.toPlainText()
            assert "Обработка BOM" not in text.toPlainText()
        return 0

    monkeypatch.setattr(QDialog, "exec", capture)
    monkeypatch.setattr(help_dialogs, "get_database_stats", lambda: {"metadata": {"version": "1.0"}, "total": 2})
    getattr(HelpWindow(), method)()
    assert len(seen) == 1 and expected in seen[0]
