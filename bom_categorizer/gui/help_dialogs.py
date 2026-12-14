"""In-app help for BOM Categorizer Modern Edition."""

from html import escape
from pathlib import Path
import platform
import sys

from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QApplication, QAbstractButton, QDialog, QDialogButtonBox, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QTextBrowser, QVBoxLayout,
)

from ..component_database import get_database_stats

DRAG_DROP_GUIDE = Path(__file__).resolve().parents[1] / "DRAG_DROP_README.md"
GENERAL_HELP = (
    "<p>Наведите курсор на список файлов, поле результата или кнопку "
    "обработки и нажмите <b>F1</b>. Если подсказки для элемента под курсором нет, "
    "справка ищет её для выбранного элемента.</p>"
    "<p>Пошаговые инструкции: <b>Помощь → База знаний</b>.</p>"
)

# Each topic is short enough to scan without opening a separate article.
TOPICS = (
    ("Обработка BOM", "excel word xlsx xls docx doc txt множитель экземпляры",
     "<ol><li>Нажмите <b>Добавить BOM файлы</b> (Ctrl+O) или перетащите файлы "
     "в левый список.</li><li>Проверьте количество экземпляров и путь "
     "выходного XLSX.</li><li>Нажмите <b>Запустить обработку</b> (Ctrl+R). "
     "Проверьте категории и позиции, которые не удалось распределить.</li></ol>"
     "<p>Принимаются XLSX, XLS, DOCX, DOC и TXT. Если старый DOC не "
     "конвертируется, сохраните его в DOCX и добавьте заново.</p>"),
    ("ТРУ и РКМ", "перечень сопоставление",
     "<p>Нажмите <b>Добавить ТРУ/РКМ</b> или перетащите XLS/XLSX "
     "в правый список. Держите эти файлы отдельно от входных BOM. "
     "После обработки проверьте строки без совпадений.</p>"),
    ("Классификация и база данных", "не распределено категория импорт экспорт бд",
     "<p>Автоматические категории стоит проверить перед использованием "
     "отчёта. Нераспределённые позиции можно разобрать в диалоге "
     "интерактивной классификации.</p>"
     "<p>В меню <b>База данных</b> доступны просмотр, импорт, экспорт "
     "и резервное копирование. Сделайте копию перед заменой базы.</p>"),
    ("Сравнение BOM", "отличия старый новый",
     "<p>В разделе сравнения укажите старый и новый отчёты, затем путь "
     "результата. Нажмите <b>Сравнить файлы</b> и проверьте, какие "
     "компоненты добавлены, удалены или изменены.</p>"),
    ("Перетаскивание файлов", "drag drop сортировка проводник",
     "<p>Файлы можно перетащить сразу: BOM в левый список, ТРУ/РКМ "
     "в правый. Подробности: <b>Помощь → Как использовать Drag &amp; Drop</b>.</p>"),
    ("Режимы и масштаб", "простой расширенный экспертный тема клавиши",
     "<p>В меню <b>Вид → Режим работы</b> выберите простой интерфейс, "
     "расширенный режим для дополнительных инструментов или экспертный "
     "для настроек журнала и открытия папки результата.</p>"
     "<p>Масштаб выбирается в меню <b>Вид → Масштабирование интерфейса</b>. "
     "На Windows: Ctrl+= увеличивает, Ctrl+− уменьшает; Ctrl+T меняет тему.</p>"),
)

WIDGET_HELP = {
    "files_list": ("Входные BOM", "Добавьте спецификации в левый список. "
                   "Выберите файл, чтобы указать количество экземпляров."),
    "tru_rkm_files_list": ("ТРУ и РКМ", "Добавляйте эти перечни в правый список, отдельно от BOM."),
    "multiplier_spin": ("Количество экземпляров", "Меняет количество экземпляров "
                        "для выбранного BOM. Чтобы сохранить значение, нажмите «Применить»."),
    "output_entry": ("Выходной файл", "Проверьте, куда сохранить отчёт XLSX."),
    "log_text": ("Журнал обработки", "Здесь видны этапы обработки, предупреждения и ошибки."),
    "compare_entry1": ("Первый файл", "Укажите исходный отчёт для сравнения."),
    "compare_entry2": ("Второй файл", "Укажите новый отчёт для сравнения."),
    "compare_output_entry": ("Отчёт сравнения", "Укажите путь для результата сравнения."),
}
BUTTON_HELP = {
    "добавить bom файлы": ("Добавить BOM файлы", "Выберите XLSX, XLS, DOCX, DOC или TXT. "
                           "Можно добавить несколько файлов. Клавиша: Ctrl+O."),
    "добавить тру/ркм": ("Добавить ТРУ/РКМ", "Выберите перечни XLS или XLSX."),
    "запустить обработку": ("Запустить обработку", "Проверьте список, количество "
                            "экземпляров и путь результата. Клавиша: Ctrl+R."),
    "сравнить файлы": ("Сравнить файлы", "Укажите два отчёта и путь результата сравнения."),
}


def knowledge_html(query=""):
    """Return matching help topics; do not render the search text as HTML."""
    words = query.casefold().split()
    matches = []
    for title, keywords, content in TOPICS:
        searchable = f"{title} {keywords} {content}".casefold()
        if all(word in searchable for word in words):
            matches.append(f"<h3>{title}</h3>{content}")
    if not matches:
        return "<p>Ничего не найдено. Попробуйте «BOM», «ТРУ» или «масштаб».</p>"
    return "".join(matches)


def about_html(info):
    edition = escape(str(info.get("edition", "Modern Edition")))
    version = escape(str(info.get("version", "dev")))
    date = escape(str(info.get("release_date") or "не указана"))
    return (
        f"<h2>BOM Categorizer {edition}</h2>"
        f"<p>Версия <b>{version}</b> · выпуск {date}</p>"
        "<p>Обрабатывает спецификации (BOM), распределяет компоненты по категориям, "
        "сопоставляет их с ТРУ/РКМ и сохраняет отчёты в Excel.</p>"
        "<p>Разработчик: Куреин М. Н. · Интерфейс на Qt (PySide6).</p>"
        '<p><a href="https://github.com/kureinmaxim/BOMCategorizer">Проект на GitHub</a></p>'
    )


def _add_close_buttons(dialog, layout):
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=dialog)
    buttons.button(QDialogButtonBox.StandardButton.Close).setText("Закрыть")
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)


class HelpDialogsMixin:
    def _help_dialog(self, title, width=600, height=410):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(width, height)
        return dialog, QVBoxLayout(dialog)

    def show_about(self):
        dialog, layout = self._help_dialog("О программе", height=310)
        text = QTextBrowser(dialog)
        text.setOpenExternalLinks(True)
        text.setHtml(about_html(self.cfg.get("app_info", {})))
        layout.addWidget(text)
        _add_close_buttons(dialog, layout)
        dialog.exec()

    def show_context_help(self):
        widget = QApplication.widgetAt(QCursor.pos())
        help_text = self._get_context_help(widget)
        if not help_text:
            help_text = self._get_context_help(self.focusWidget())
        QMessageBox.information(self, "Контекстная помощь", help_text or GENERAL_HELP)

    def _get_context_help(self, widget):
        while widget is not None and widget is not self:
            for attr, (heading, content) in WIDGET_HELP.items():
                if widget is getattr(self, attr, None):
                    return f"<b>{heading}</b><br>{content}"
            if isinstance(widget, QAbstractButton):
                label = widget.text().casefold()
                for key, (heading, content) in BUTTON_HELP.items():
                    if key in label:
                        return f"<b>{heading}</b><br>{content}"
            widget = widget.parentWidget()
        return ""

    def show_knowledge_base(self):
        dialog, layout = self._help_dialog("База знаний", 730, 520)
        row = QHBoxLayout()
        label = QLabel("Поиск:", dialog)
        search = QLineEdit(dialog)
        label.setBuddy(search)
        search.setPlaceholderText("Например: ТРУ, Excel, масштаб")
        row.addWidget(label)
        row.addWidget(search)
        layout.addLayout(row)
        results = QTextBrowser(dialog)
        results.setHtml(knowledge_html())
        search.textChanged.connect(lambda query: results.setHtml(knowledge_html(query)))
        layout.addWidget(results)
        _add_close_buttons(dialog, layout)
        search.setFocus()
        dialog.exec()

    def show_dragdrop_help(self):
        dialog, layout = self._help_dialog("Как использовать Drag & Drop", 680, 490)
        text = QTextBrowser(dialog)
        try:
            text.setMarkdown(DRAG_DROP_GUIDE.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError):
            text.setHtml("<h2>Перетаскивание файлов</h2>"
                         "<p>Перетащите BOM в левый список, а ТРУ/РКМ в правый. "
                         "Исходные файлы останутся на месте.</p>")
        layout.addWidget(text)
        _add_close_buttons(dialog, layout)
        dialog.exec()

    def show_system_info(self):
        info = self.cfg.get("app_info", {})
        diagnostics = [
            f"Приложение: BOM Categorizer {info.get('edition', 'Modern Edition')}",
            f"Версия: {info.get('version', 'не указана')}",
            f"ОС: {platform.system()} {platform.release()} ({platform.machine()})",
            f"Python: {sys.version.split()[0]}",
            f"Тема: {self.current_theme}",
            f"Масштаб: {int(self.scale_factor * 100)}%",
        ]
        try:
            stats = get_database_stats()
        except (OSError, ValueError):
            diagnostics.append("База данных: сведения недоступны")
        else:
            version = stats.get("metadata", {}).get("version", "не указана")
            diagnostics.append(f"База данных: версия {version}, позиций {stats.get('total', 0)}")
        plain_text = "\n".join(diagnostics)
        dialog, layout = self._help_dialog("Системная информация", height=335)
        text = QTextBrowser(dialog)
        text.setPlainText(plain_text)
        layout.addWidget(text)
        copy_btn = QPushButton("Копировать сведения", dialog)
        copy_btn.clicked.connect(lambda: self._copy_to_clipboard(plain_text))
        layout.addWidget(copy_btn)
        _add_close_buttons(dialog, layout)
        dialog.exec()

    def _copy_to_clipboard(self, text):
        QApplication.clipboard().setText(text)
        self.statusBar().showMessage("Сведения скопированы", 3000)
